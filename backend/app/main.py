"""Nivesh Rakshak FastAPI entry point, health check, and Phase 2 /analyze endpoint."""

import json
import time
from datetime import UTC, datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any

from backend.app.complaints import generate_complaints_and_recovery
from backend.app.config import get_settings
from backend.app.differentiators import (
    build_pump_and_dump_panel,
    get_learn_quiz,
    get_trend_aggregates,
    handle_telegram_webhook,
    handle_whatsapp_webhook,
    inspect_profit_screenshot,
    record_and_query_pattern_graph,
    scan_websites_and_apks,
)
from backend.app.explainer import explain_verdict
from backend.app.extractor import extract_findings
from backend.app.lookups import get_reference_metadata
from backend.app.security import (
    DEFAULT_RATE_LIMITER,
    SECURITY_HEADERS,
    log_safe_audit_event,
    validate_analyze_inputs,
)
from backend.app.verifier import verify_extraction

try:
    from fastapi import FastAPI, HTTPException
    from pydantic import BaseModel, Field

    class HealthResponse(BaseModel):
        """Response schema for the /health endpoint."""

        status: str
        service: str
        version: str
        phase: str
        environment: str
        timestamp: str

    class AnalyzeRequest(BaseModel):
        """Request schema for POST /analyze."""

        input_type: str = Field(default="text")
        text: str = Field(default="")
        url: str | None = None
        upi_id: str | None = None
        qr_payload: str | None = None
        app_name: str | None = None
        image_base64: str | None = None
        image_mime_type: str | None = None
        zip_base64: str | None = None
        language: str = Field(default="en")
        opt_in_pattern_graph: bool = False
        use_offline_fallback: bool = False

    FASTAPI_AVAILABLE = True
except ImportError:  # pragma: no cover - stdlib fallback when FastAPI is not installed
    FASTAPI_AVAILABLE = False
    FastAPI = None  # type: ignore[assignment,misc]
    HTTPException = None  # type: ignore[assignment,misc]
    HealthResponse = None  # type: ignore[assignment,misc]
    AnalyzeRequest = None  # type: ignore[assignment,misc]


def get_health_payload(now: datetime | None = None) -> dict[str, Any]:
    """Build the deterministic health check payload without logging user data."""
    settings = get_settings()
    current_time = now or datetime.now(UTC)
    return {
        "status": "ok",
        "service": settings.service_name,
        "version": settings.version,
        "phase": "phase-2",
        "environment": settings.environment,
        "timestamp": current_time.isoformat(),
    }


def _resolve_analyze_payload(body: dict[str, Any]) -> tuple[int, dict[str, Any]]:
    """Validate and execute /analyze extraction without storing or logging raw chat text."""
    t0 = time.perf_counter()
    validation_error = validate_analyze_inputs(body)
    if validation_error is not None:
        return validation_error[0], {"error": validation_error[1]}

    input_type = str(body.get("input_type") or "text")
    raw_input = str(
        body.get("text")
        or body.get("url")
        or body.get("upi_id")
        or body.get("qr_payload")
        or body.get("app_name")
        or ""
    )
    image_base64 = body.get("image_base64")
    image_mime_type = body.get("image_mime_type")
    zip_base64 = body.get("zip_base64")

    use_offline = bool(body.get("use_offline_fallback", False))
    try:
        result = extract_findings(
            raw_input=raw_input,
            input_type=input_type,
            use_offline_fallback=use_offline,
            image_base64=str(image_base64) if image_base64 else None,
            image_mime_type=str(image_mime_type) if image_mime_type else None,
            zip_base64=str(zip_base64) if zip_base64 else None,
        )
    except ValueError as exc:
        return 400, {"error": str(exc)}

    settings = get_settings()
    screenshot_check: dict[str, Any] = {"checked": False, "is_suspicious": False, "signals": []}
    if settings.enable_screenshot_check and (image_base64 or input_type == "image"):
        try:
            screenshot_check = inspect_profit_screenshot(
                image_base64=str(image_base64) if image_base64 else None,
                image_mime_type=str(image_mime_type) if image_mime_type else None,
                text_hint=result.ocr_text or result.masked_text,
                use_offline_fallback=use_offline,
            )
        except Exception:  # noqa: BLE001
            screenshot_check = {"checked": False, "is_suspicious": False, "signals": []}

    verification = verify_extraction(
        result,
        use_offline_fallback=use_offline,
        allow_live_rdap=bool(body.get("allow_live_rdap", False)),
        screenshot_signals=screenshot_check.get("signals") or None,
    )
    language = str(body.get("language") or "en")
    payload = result.to_dict()
    payload.update(verification.to_dict())
    if verification.verdict_result is not None:
        payload["explanation"] = explain_verdict(
            verification.verdict_result,
            result,
            language=language,
            use_offline_fallback=use_offline,
        )
        complaints_pkg = generate_complaints_and_recovery(
            verification.verdict_result,
            result,
            language=language,
        )
        payload["complaints"] = complaints_pkg["complaints"]
        payload["recovery_checklist"] = complaints_pkg["recovery_checklist"]

    # Phase 6 differentiators isolated behind feature flags (never fail core /analyze)
    diff_out: dict[str, Any] = {}
    if settings.enable_pump_and_dump_panel:
        try:
            diff_out["pump_and_dump"] = build_pump_and_dump_panel(result, verification.lookups)
        except Exception:  # noqa: BLE001
            diff_out["pump_and_dump"] = {"has_pump_and_dump_risk": False, "stocks": []}
    if settings.enable_screenshot_check:
        diff_out["screenshot_check"] = screenshot_check
    if settings.enable_website_apk_scanner:
        try:
            diff_out["website_apk_scan"] = scan_websites_and_apks(result, verification.lookups)
        except Exception:  # noqa: BLE001
            diff_out["website_apk_scan"] = {"domains": [], "apps": [], "has_high_risk_asset": False}
    try:
        diff_out["pattern_graph"] = record_and_query_pattern_graph(
            result,
            opt_in=bool(body.get("opt_in_pattern_graph", False)),
            enabled=settings.enable_opt_in_pattern_graph,
        )
    except Exception:  # noqa: BLE001
        diff_out["pattern_graph"] = {"opt_in": False, "stored": False, "matches": []}
    payload["differentiators"] = diff_out
    log_safe_audit_event(
        input_type=input_type,
        verdict=str(payload.get("verdict", "NO_RED_FLAGS_FOUND")),
        flag_count=len(payload.get("flags", [])),
        masked_count=int(payload.get("masked_count", 0)),
        latency_ms=(time.perf_counter() - t0) * 1000.0,
    )
    return 200, payload


def create_app() -> Any:
    """Create and configure the FastAPI application if FastAPI is installed."""
    if not FASTAPI_AVAILABLE:
        raise RuntimeError("FastAPI is not installed in this environment.")

    app = FastAPI(
        title="Nivesh Rakshak API",
        version="0.7.0",
        description="WhatsApp investment-scam verification engine.",
    )

    @app.middleware("http")
    async def security_and_rate_limit_middleware(request: Any, call_next: Any) -> Any:
        client_ip = getattr(request.client, "host", "unknown") if request.client else "unknown"
        if request.url.path in ("/analyze", "/api/analyze") and not DEFAULT_RATE_LIMITER.allow(
            client_ip
        ):
            from fastapi.responses import JSONResponse

            return JSONResponse(
                status_code=429,
                content={"error": "Rate limit exceeded. Please wait a minute before retrying."},
                headers=SECURITY_HEADERS,
            )
        response = await call_next(request)
        for header, value in SECURITY_HEADERS.items():
            response.headers[header] = value
        return response

    @app.get("/health", response_model=HealthResponse, tags=["health"])
    def health_check() -> HealthResponse:
        """Return HTTP 200 service health metadata."""
        return HealthResponse(**get_health_payload())

    @app.get("/reference-status", tags=["reference-data"])
    @app.get("/api/reference-status", tags=["reference-data"])
    def reference_status() -> dict[str, Any]:
        """Return last-updated snapshot dates and source URLs for all reference datasets."""
        return {"datasets": get_reference_metadata()}

    @app.post("/analyze", tags=["analyze"])
    @app.post("/api/analyze", tags=["analyze"])
    def analyze_content(request: AnalyzeRequest) -> dict[str, Any]:
        """Extract masked entities and red-flag signals from untrusted user input."""
        status, payload = _resolve_analyze_payload(request.model_dump())
        if status != 200:
            raise HTTPException(status_code=status, detail=payload["error"])
        return payload

    @app.get("/trends", tags=["differentiators"])
    @app.get("/api/trends", tags=["differentiators"])
    def trend_dashboard() -> dict[str, Any]:
        """Return anonymous top pumped stocks and active scam script aggregates."""
        return get_trend_aggregates()

    @app.get("/learn/quiz", tags=["differentiators"])
    @app.get("/api/learn/quiz", tags=["differentiators"])
    def learn_quiz(language: str = "en") -> dict[str, Any]:
        """Return 3-language 'Spot the Red Flag' interactive quiz."""
        return get_learn_quiz(language)

    @app.post("/webhooks/telegram", tags=["bots"])
    def telegram_webhook(update: dict[str, Any]) -> dict[str, Any]:
        """Forward a WhatsApp/Telegram chat to get a cited verdict back."""
        return handle_telegram_webhook(update, enabled=get_settings().enable_bot_webhooks)

    @app.post("/webhooks/whatsapp", tags=["bots"])
    def whatsapp_webhook(payload: dict[str, Any]) -> dict[str, Any]:
        """WhatsApp Cloud API webhook for forwarded scam checks."""
        return handle_whatsapp_webhook(payload, enabled=get_settings().enable_bot_webhooks)

    return app


app = create_app() if FASTAPI_AVAILABLE else None


class _FallbackHttpHandler(BaseHTTPRequestHandler):
    """Minimal stdlib HTTP handler for environments without FastAPI/Uvicorn."""

    def do_GET(self) -> None:  # noqa: N802
        """Handle GET /health with HTTP 200 JSON."""
        if self.path in ("/health", "/api/health"):
            body = json.dumps(get_health_payload()).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return

        if self.path in ("/reference-status", "/api/reference-status"):
            body = json.dumps({"datasets": get_reference_metadata()}).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return

        self.send_response(404)
        self.end_headers()

    def do_POST(self) -> None:  # noqa: N802
        """Handle POST /analyze and POST /api/analyze."""
        if self.path not in ("/analyze", "/api/analyze"):
            self.send_response(404)
            self.end_headers()
            return

        content_len = int(self.headers.get("Content-Length", "0"))
        raw_bytes = self.rfile.read(min(content_len, 2_000_000))
        try:
            body_json = json.loads(raw_bytes.decode("utf-8")) if raw_bytes else {}
        except json.JSONDecodeError:
            body_json = {}

        status, payload = _resolve_analyze_payload(body_json)
        encoded = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(encoded)))
        self.end_headers()
        self.wfile.write(encoded)

    def log_message(self, format: str, *args: Any) -> None:
        """Suppress default HTTP access logs to ensure no PII or chat text is logged."""
        return


def run_fallback_server(host: str = "127.0.0.1", port: int = 8000) -> ThreadingHTTPServer:
    """Create a stdlib ThreadingHTTPServer exposing /health and /analyze."""
    return ThreadingHTTPServer((host, port), _FallbackHttpHandler)


if __name__ == "__main__":
    settings = get_settings()
    server = run_fallback_server(port=settings.backend_port)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        server.server_close()
