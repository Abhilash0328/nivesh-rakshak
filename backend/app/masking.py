"""Phone number masking engine preserving dialing codes and UPI payment VPAs."""

import re
from dataclasses import dataclass
from urllib.parse import parse_qs, urlparse

# Ordered longest-first so +971 / +91 / +44 / +1 match accurately without spaces.
E164_PREFIXES: tuple[str, ...] = tuple(
    sorted(
        [
            "971", "974", "973", "968", "966", "965", "962", "961", "960",
            "977", "975", "880", "852", "853", "855", "856", "886",
            "234", "254", "255", "256", "233", "212", "213", "216",
            "351", "353", "358", "380", "420", "421",
            "91", "92", "93", "94", "95", "98",
            "81", "82", "84", "86",
            "60", "61", "62", "63", "64", "65", "66",
            "44", "49", "48", "47", "46", "45", "43", "41", "40",
            "39", "34", "33", "32", "31", "30",
            "55", "54", "52", "51", "27", "20",
            "1", "7",
        ],
        key=len,
        reverse=True,
    )
)

_E164_ALT = "|".join(E164_PREFIXES)
_INTL_PHONE_RE = re.compile(
    rf"(?<![\w+])\+(?P<code>{_E164_ALT})(?:[\s.-]?\(?\d{{2,5}}\)?){{1,4}}(?:[\s.-]?\d{{2,6}})(?!\d)"
)
_INDIAN_LOCAL_MOBILE_RE = re.compile(r"(?<!\d)(?:0)?([6-9]\d{4}[\s-]?\d{5})(?!\d)")
_URL_RE = re.compile(r"\bhttps?://[^\s<>\]\"']+", re.IGNORECASE)
_UPI_URI_RE = re.compile(r"\bupi://pay\?[^\s<>\]\"']+", re.IGNORECASE)
_UPI_VPA_RE = re.compile(r"\b[a-zA-Z0-9][a-zA-Z0-9._-]{1,63}@[a-zA-Z][a-zA-Z0-9.-]{1,31}\b")
_ALREADY_MASKED_RE = re.compile(r"\[PHONE:(\+\d{1,3})-XXXX\]")


@dataclass(frozen=True)
class MaskingResult:
    """Result returned by phone number masking."""

    masked_text: str
    masked_count: int
    detected_country_codes: list[str]
    foreign_country_codes: list[str]
    preserved_upi_ids: list[str]


def mask_phone_numbers(text: str) -> MaskingResult:
    """Mask phone numbers while keeping only dialing codes and preserving UPI VPAs."""
    if not text:
        return MaskingResult(
            masked_text="",
            masked_count=0,
            detected_country_codes=[],
            foreign_country_codes=[],
            preserved_upi_ids=[],
        )

    protected_tokens: list[str] = []
    preserved_upi_ids: set[str] = set()
    detected_codes: set[str] = set()

    def _protect(value: str, is_upi: bool = False) -> str:
        if is_upi:
            preserved_upi_ids.add(value.lower())
        idx = len(protected_tokens)
        protected_tokens.append(value)
        return f"__NR_PROTECTED_{idx}__"

    def _protect_masked(match: re.Match[str]) -> str:
        detected_codes.add(match.group(1))
        return _protect(match.group(0))

    def _protect_upi_uri(match: re.Match[str]) -> str:
        raw_uri = match.group(0)
        parsed = urlparse(raw_uri)
        pa_values = parse_qs(parsed.query).get("pa", [])
        for pa in pa_values:
            if pa:
                preserved_upi_ids.add(pa.lower())
        return _protect(raw_uri)

    working = _ALREADY_MASKED_RE.sub(_protect_masked, text)
    working = _UPI_URI_RE.sub(_protect_upi_uri, working)
    working = _URL_RE.sub(lambda m: _protect(m.group(0)), working)
    working = _UPI_VPA_RE.sub(lambda m: _protect(m.group(0), is_upi=True), working)

    masked_count = 0

    def _replace_intl(match: re.Match[str]) -> str:
        nonlocal masked_count
        full = match.group(0)
        digits = re.sub(r"\D", "", full)
        if len(digits) < 8 or len(digits) > 15:
            return full
        code = f"+{match.group('code')}"
        detected_codes.add(code)
        masked_count += 1
        return f"[PHONE:{code}-XXXX]"

    def _replace_indian(match: re.Match[str]) -> str:
        nonlocal masked_count
        full = match.group(0)
        digits = re.sub(r"\D", "", full)
        if len(digits) not in (10, 11):
            return full
        detected_codes.add("+91")
        masked_count += 1
        return "[PHONE:+91-XXXX]"

    working = _INTL_PHONE_RE.sub(_replace_intl, working)
    working = _INDIAN_LOCAL_MOBILE_RE.sub(_replace_indian, working)

    def _restore(match: re.Match[str]) -> str:
        idx = int(match.group(1))
        return protected_tokens[idx] if 0 <= idx < len(protected_tokens) else ""

    masked_text = re.sub(r"__NR_PROTECTED_(\d+)__", _restore, working)
    detected_list = sorted(detected_codes)
    foreign_list = [code for code in detected_list if code != "+91"]

    return MaskingResult(
        masked_text=masked_text,
        masked_count=masked_count,
        detected_country_codes=detected_list,
        foreign_country_codes=foreign_list,
        preserved_upi_ids=sorted(preserved_upi_ids),
    )


def is_foreign_country_code(code: str) -> bool:
    """Return True when the dialing code is non-Indian (+91)."""
    normalized = code.strip()
    return normalized.startswith("+") and normalized != "+91"
