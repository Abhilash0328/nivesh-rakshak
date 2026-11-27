"""Phase 7 security, rate-limiting, malware-safe upload validation, and zero-PII logging."""

from __future__ import annotations

import logging
import time
from collections import defaultdict, deque
from threading import Lock
from typing import Any

MAX_TEXT_CHARS = 100_000
MAX_IMAGE_BASE64_CHARS = 8_000_000  # ~6 MB decoded
MAX_ZIP_BASE64_CHARS = 7_000_000  # ~5 MB decoded

ALLOWED_IMAGE_MIMES: frozenset[str] = frozenset(
    {"image/png", "image/jpeg", "image/jpg", "image/webp"}
)

SECURITY_HEADERS: dict[str, str] = {
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "DENY",
    "Referrer-Policy": "no-referrer",
    "Cache-Control": "no-store",
    "Permissions-Policy": "camera=(), microphone=(), geolocation=()",
}

audit_logger = logging.getLogger("nivesh_rakshak.audit")


class SlidingWindowRateLimiter:
    """Thread-safe in-memory per-IP sliding-window rate limiter."""

    def __init__(self, max_requests: int = 60, window_seconds: float = 60.0) -> None:
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self._hits: dict[str, deque[float]] = defaultdict(deque)
        self._lock = Lock()

    def allow(self, client_key: str, now: float | None = None) -> bool:
        """Return True if request is within quota, False if rate-limited (HTTP 429)."""
        ts = now if now is not None else time.monotonic()
        cutoff = ts - self.window_seconds
        with self._lock:
            bucket = self._hits[client_key]
            while bucket and bucket[0] <= cutoff:
                bucket.popleft()
            if len(bucket) >= self.max_requests:
                return False
            bucket.append(ts)
            return True

    def reset(self) -> None:
        """Clear all rate-limit counters (used in tests)."""
        with self._lock:
            self._hits.clear()


DEFAULT_RATE_LIMITER = SlidingWindowRateLimiter(max_requests=60, window_seconds=60.0)


def validate_analyze_inputs(body: dict[str, Any]) -> tuple[int, str] | None:
    """Enforce input size limits and malware-safe MIME checks before any processing.

    Returns ``None`` if valid, or ``(http_status, error_message)`` if rejected.
    """
    raw_text = str(
        body.get("text")
        or body.get("url")
        or body.get("upi_id")
        or body.get("qr_payload")
        or body.get("app_name")
        or ""
    )
    image_b64 = body.get("image_base64")
    image_mime = str(body.get("image_mime_type") or "").strip().lower()
    zip_b64 = body.get("zip_base64")

    if not raw_text.strip() and not image_b64 and not zip_b64:
        return (
            400,
            "Provide chat text, .zip export, screenshot image, URL, UPI ID, QR payload, or app name.",
        )

    if len(raw_text) > MAX_TEXT_CHARS:
        return 413, f"Input exceeds {MAX_TEXT_CHARS:,} character limit."

    if image_b64:
        if not isinstance(image_b64, str) or len(image_b64) > MAX_IMAGE_BASE64_CHARS:
            return 413, "Image upload exceeds 6 MB safety limit."
        if image_mime and image_mime not in ALLOWED_IMAGE_MIMES:
            return 415, f"Unsupported image MIME type '{image_mime}'. Allowed: PNG, JPEG, WEBP."

    if zip_b64 and (not isinstance(zip_b64, str) or len(zip_b64) > MAX_ZIP_BASE64_CHARS):
        return 413, "ZIP upload exceeds 5 MB safety limit."

    return None


def log_safe_audit_event(
    input_type: str,
    verdict: str,
    flag_count: int,
    masked_count: int,
    latency_ms: float,
) -> None:
    """Emit a strictly PII-free structured audit log (NEVER logs chat text, UPIs, or phone numbers)."""
    audit_logger.info(
        "analyze_completed input_type=%s verdict=%s flags=%d masked_numbers=%d latency_ms=%.1f",
        input_type,
        verdict,
        flag_count,
        masked_count,
        latency_ms,
    )
