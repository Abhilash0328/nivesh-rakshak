"""Deterministic reference-data lookups for Nivesh Rakshak (Phase 1 Data Layer).

Every lookup returns explicit provenance (`source_url`, `snapshot_date`, `is_seeded_snapshot`)
so downstream rules and UI components never emit uncited claims.
"""

from __future__ import annotations

import json
import re
from dataclasses import asdict, dataclass, field
from datetime import UTC, datetime
from difflib import SequenceMatcher
from functools import lru_cache
from pathlib import Path
from typing import Any
from urllib.error import URLError
from urllib.parse import urlparse
from urllib.request import Request, urlopen

DATA_DIR = Path(__file__).resolve().parents[2] / "data"

_SEBI_REGNO_RE = re.compile(r"^IN[A-Z]\d{9}$", re.IGNORECASE)
_UPI_SYNTAX_RE = re.compile(r"^[a-z0-9][a-z0-9._-]{1,63}@[a-z][a-z0-9.-]{1,31}$", re.IGNORECASE)
_MOBILE_LOCAL_PART_RE = re.compile(r"^(?:91)?[6-9]\d{9}$")
_SUSPICIOUS_TLDS: frozenset[str] = frozenset(
    {".xyz", ".top", ".buzz", ".click", ".vip", ".loan", ".icu", ".shop", ".club", ".online"}
)

_HOMOGLYPH_TABLE = str.maketrans(
    {
        "0": "o",
        "1": "l",
        "3": "e",
        "4": "a",
        "5": "s",
        "7": "t",
        "8": "b",
    }
)


@dataclass(frozen=True)
class AdviserLookupResult:
    """Result of checking a claimed adviser/broker name or SEBI registration number."""

    query: str
    is_registered: bool
    match_type: str  # exact_regno | exact_name | fuzzy_name | not_found
    similarity_score: float
    matched_name: str | None
    matched_reg_no: str | None
    category: str | None
    official_domains: list[str] = field(default_factory=list)
    source_url: str = ""
    snapshot_date: str = ""
    is_seeded_snapshot: bool = True

    def to_dict(self) -> dict[str, Any]:
        """Serialize lookup result to a dictionary."""
        return asdict(self)


@dataclass(frozen=True)
class SurveillanceLookupResult:
    """Result of checking NSE/BSE ASM and GSM surveillance lists for a stock symbol."""

    symbol: str
    under_surveillance: bool
    company_name: str | None
    exchange: str | None
    measure: str | None
    reason: str | None
    source_url: str
    snapshot_date: str
    is_seeded_snapshot: bool = True

    def to_dict(self) -> dict[str, Any]:
        """Serialize surveillance result to a dictionary."""
        return asdict(self)


@dataclass(frozen=True)
class UpiLookupResult:
    """Result of validating a UPI VPA handle and checking personal-account risk."""

    upi_id: str
    is_valid_syntax: bool
    handle: str | None
    is_known_psp: bool
    psp_provider: str | None
    is_sebi_valid_handle: bool
    looks_personal_account: bool
    source_url: str
    snapshot_date: str
    is_seeded_snapshot: bool = True

    def to_dict(self) -> dict[str, Any]:
        """Serialize UPI lookup result to a dictionary."""
        return asdict(self)


@dataclass(frozen=True)
class DomainAgeResult:
    """Result of checking a domain's registration age via RDAP or seeded snapshot."""

    domain: str
    age_days: int | None
    is_very_new: bool  # True when age_days is known and < 90 days
    created_date: str | None
    lookup_mode: str  # seeded-scam-snapshot | seeded-official-broker | rdap-live | unavailable
    known_scam_category: str | None
    source_url: str
    snapshot_date: str
    is_seeded_snapshot: bool = True

    def to_dict(self) -> dict[str, Any]:
        """Serialize domain age result to a dictionary."""
        return asdict(self)


@dataclass(frozen=True)
class TyposquatResult:
    """Result of checking whether a domain impersonates or typosquats a known broker."""

    domain: str
    is_typosquat: bool
    matched_brand: str | None
    reason: str | None
    edit_distance: int | None
    source_url: str
    snapshot_date: str
    is_seeded_snapshot: bool = True

    def to_dict(self) -> dict[str, Any]:
        """Serialize typosquat result to a dictionary."""
        return asdict(self)


@dataclass(frozen=True)
class StockProfileResult:
    """Market-cap and recent volatility/volume profile for pump-and-dump detection."""

    symbol: str
    found: bool
    company_name: str | None
    market_cap_cr: float | None
    cap_category: str | None  # micro | small | mid | large | etf
    recent_price_change_30d_pct: float | None
    recent_volume_spike_ratio: float | None
    under_surveillance: bool
    surveillance_measure: str | None
    is_low_cap: bool
    has_volume_or_price_spike: bool
    source_url: str
    snapshot_date: str
    is_seeded_snapshot: bool = True

    def to_dict(self) -> dict[str, Any]:
        """Serialize stock profile result to a dictionary."""
        return asdict(self)


@lru_cache(maxsize=16)
def _load_json_dataset(filename: str) -> dict[str, Any]:
    """Load and cache a JSON dataset from the repository data/ directory."""
    path = DATA_DIR / filename
    return json.loads(path.read_text(encoding="utf-8"))


def clear_dataset_cache() -> None:
    """Clear the in-memory JSON dataset cache (used after refresh jobs or in tests)."""
    _load_json_dataset.cache_clear()


def _normalize_text(value: str) -> str:
    """Normalize names by removing punctuation and collapsing whitespace."""
    cleaned = re.sub(r"[^a-z0-9\s]", " ", value.lower())
    cleaned = re.sub(r"\b(?:limited|ltd|private|pvt|india|financial|services)\b", " ", cleaned)
    return re.sub(r"\s+", " ", cleaned).strip()


def _normalize_domain(domain_or_url: str) -> str:
    """Extract and lowercase the bare hostname without leading www."""
    raw = domain_or_url.strip().lower()
    if "://" in raw:
        host = urlparse(raw).hostname or ""
    else:
        host = raw.split("/", 1)[0].split(":", 1)[0]
    if host.startswith("www."):
        host = host[4:]
    return host


def _levenshtein(a: str, b: str) -> int:
    """Compute Levenshtein edit distance between two short strings."""
    if a == b:
        return 0
    if not a:
        return len(b)
    if not b:
        return len(a)
    prev = list(range(len(b) + 1))
    for i, ch_a in enumerate(a, start=1):
        curr = [i]
        for j, ch_b in enumerate(b, start=1):
            cost = 0 if ch_a == ch_b else 1
            curr.append(min(curr[j - 1] + 1, prev[j] + 1, prev[j - 1] + cost))
        prev = curr
    return prev[-1]


def _extract_sld(domain: str) -> str:
    """Return the second-level domain label (e.g. 'zerodha' from 'kite.zerodha.com')."""
    parts = [p for p in domain.split(".") if p]
    if len(parts) >= 3 and parts[-1] == "in" and parts[-2] in {"co", "org", "gov", "ac", "net"}:
        return parts[-3]
    if len(parts) >= 2:
        return parts[-2]
    return domain


def is_registered_adviser(name_or_regno: str) -> AdviserLookupResult:
    """Check whether a name or SEBI registration number matches a registered intermediary.

    Supports exact registration-number lookup (e.g. ``INZ000031633``) as well as exact
    and fuzzy name/alias matching (threshold >= 0.78).
    """
    dataset = _load_json_dataset("sebi_intermediaries.json")
    meta = dataset["metadata"]
    records: list[dict[str, Any]] = dataset["records"]

    query = name_or_regno.strip()
    if not query:
        return AdviserLookupResult(
            query=query,
            is_registered=False,
            match_type="not_found",
            similarity_score=0.0,
            matched_name=None,
            matched_reg_no=None,
            category=None,
            source_url=meta["source_url"],
            snapshot_date=meta["snapshot_date"],
            is_seeded_snapshot=bool(meta.get("is_seeded_snapshot", True)),
        )

    upper_q = query.upper()
    if _SEBI_REGNO_RE.match(upper_q):
        for rec in records:
            if str(rec["reg_no"]).upper() == upper_q:
                return AdviserLookupResult(
                    query=query,
                    is_registered=True,
                    match_type="exact_regno",
                    similarity_score=1.0,
                    matched_name=rec["name"],
                    matched_reg_no=rec["reg_no"],
                    category=rec["category"],
                    official_domains=list(rec.get("official_domains", [])),
                    source_url=rec.get("source_url", meta["source_url"]),
                    snapshot_date=meta["snapshot_date"],
                    is_seeded_snapshot=bool(meta.get("is_seeded_snapshot", True)),
                )
        return AdviserLookupResult(
            query=query,
            is_registered=False,
            match_type="not_found",
            similarity_score=0.0,
            matched_name=None,
            matched_reg_no=None,
            category=None,
            source_url=meta["source_url"],
            snapshot_date=meta["snapshot_date"],
            is_seeded_snapshot=bool(meta.get("is_seeded_snapshot", True)),
        )

    norm_q = _normalize_text(query)
    best_score = 0.0
    best_rec: dict[str, Any] | None = None
    exact_hit = False

    for rec in records:
        candidates = [rec["name"], *rec.get("aliases", [])]
        for cand in candidates:
            norm_c = _normalize_text(cand)
            if not norm_c:
                continue
            if norm_q == norm_c:
                best_score = 1.0
                best_rec = rec
                exact_hit = True
                break
            seq_ratio = SequenceMatcher(None, norm_q, norm_c).ratio()
            q_tokens = set(norm_q.split())
            c_tokens = set(norm_c.split())
            token_overlap = (
                len(q_tokens & c_tokens) / max(len(q_tokens), len(c_tokens))
                if q_tokens and c_tokens
                else 0.0
            )
            score = max(seq_ratio, 0.5 * seq_ratio + 0.5 * token_overlap)
            if score > best_score:
                best_score = score
                best_rec = rec
        if exact_hit:
            break

    if best_rec is not None and best_score >= 0.78:
        return AdviserLookupResult(
            query=query,
            is_registered=True,
            match_type="exact_name" if exact_hit else "fuzzy_name",
            similarity_score=round(best_score, 3),
            matched_name=best_rec["name"],
            matched_reg_no=best_rec["reg_no"],
            category=best_rec["category"],
            official_domains=list(best_rec.get("official_domains", [])),
            source_url=best_rec.get("source_url", meta["source_url"]),
            snapshot_date=meta["snapshot_date"],
            is_seeded_snapshot=bool(meta.get("is_seeded_snapshot", True)),
        )

    return AdviserLookupResult(
        query=query,
        is_registered=False,
        match_type="not_found",
        similarity_score=round(best_score, 3),
        matched_name=None,
        matched_reg_no=None,
        category=None,
        source_url=meta["source_url"],
        snapshot_date=meta["snapshot_date"],
        is_seeded_snapshot=bool(meta.get("is_seeded_snapshot", True)),
    )


def is_under_surveillance(symbol: str) -> SurveillanceLookupResult:
    """Check whether an NSE/BSE ticker appears in the ASM/GSM surveillance snapshot."""
    dataset = _load_json_dataset("nse_bse_surveillance.json")
    meta = dataset["metadata"]
    sym = symbol.strip().upper()

    for rec in dataset["records"]:
        if str(rec["symbol"]).upper() == sym:
            return SurveillanceLookupResult(
                symbol=sym,
                under_surveillance=True,
                company_name=rec["company_name"],
                exchange=rec["exchange"],
                measure=rec["measure"],
                reason=rec["reason"],
                source_url=rec.get("source_url", meta["source_url"]),
                snapshot_date=meta["snapshot_date"],
                is_seeded_snapshot=bool(meta.get("is_seeded_snapshot", True)),
            )

    return SurveillanceLookupResult(
        symbol=sym,
        under_surveillance=False,
        company_name=None,
        exchange=None,
        measure=None,
        reason=None,
        source_url=meta["source_url"],
        snapshot_date=meta["snapshot_date"],
        is_seeded_snapshot=bool(meta.get("is_seeded_snapshot", True)),
    )


def is_valid_upi_handle(upi: str) -> UpiLookupResult:
    """Validate UPI VPA syntax, NPCI PSP handle, SEBI @valid status, and personal-account heuristics."""
    dataset = _load_json_dataset("upi_psp_handles.json")
    meta = dataset["metadata"]
    handles: dict[str, str] = dataset["handles"]

    cleaned = upi.strip().lower()
    if not _UPI_SYNTAX_RE.match(cleaned):
        return UpiLookupResult(
            upi_id=cleaned,
            is_valid_syntax=False,
            handle=None,
            is_known_psp=False,
            psp_provider=None,
            is_sebi_valid_handle=False,
            looks_personal_account=False,
            source_url=meta["source_url"],
            snapshot_date=meta["snapshot_date"],
            is_seeded_snapshot=bool(meta.get("is_seeded_snapshot", True)),
        )

    local_part, handle = cleaned.split("@", 1)
    psp_provider = handles.get(handle)
    is_known_psp = psp_provider is not None
    is_sebi_valid = handle == "valid" or ".valid" in handle

    # Personal-account heuristic: mobile-number VPA or consumer PSP without SEBI @valid handle
    looks_personal = (
        not is_sebi_valid
        and (
            bool(_MOBILE_LOCAL_PART_RE.match(local_part))
            or handle in {"ybl", "ibl", "axl", "okicici", "oksbi", "okaxis", "okhdfcbank", "paytm"}
        )
    )

    return UpiLookupResult(
        upi_id=cleaned,
        is_valid_syntax=True,
        handle=handle,
        is_known_psp=is_known_psp,
        psp_provider=psp_provider,
        is_sebi_valid_handle=is_sebi_valid,
        looks_personal_account=looks_personal,
        source_url=meta["source_url"],
        snapshot_date=meta["snapshot_date"],
        is_seeded_snapshot=bool(meta.get("is_seeded_snapshot", True)),
    )


def domain_age(domain: str, allow_live_rdap: bool = False, timeout_seconds: float = 3.0) -> DomainAgeResult:
    """Estimate domain registration age in days using seeded snapshots and optional live RDAP.

    A domain younger than 90 days is flagged as ``is_very_new=True``.
    """
    host = _normalize_domain(domain)
    scam_data = _load_json_dataset("scam_domains.json")
    scam_meta = scam_data["metadata"]

    for rec in scam_data["records"]:
        if _normalize_domain(rec["domain"]) == host:
            age = int(rec["estimated_age_days"])
            return DomainAgeResult(
                domain=host,
                age_days=age,
                is_very_new=age < 90,
                created_date=None,
                lookup_mode="seeded-scam-snapshot",
                known_scam_category=rec["category"],
                source_url=rec.get("source_url", scam_meta["source_url"]),
                snapshot_date=scam_meta["snapshot_date"],
                is_seeded_snapshot=True,
            )

    # Check if this is a known official SEBI-registered broker domain
    sebi_data = _load_json_dataset("sebi_intermediaries.json")
    sebi_meta = sebi_data["metadata"]
    for rec in sebi_data["records"]:
        for official in rec.get("official_domains", []):
            off_host = _normalize_domain(official)
            if host == off_host or host.endswith(f".{off_host}"):
                return DomainAgeResult(
                    domain=host,
                    age_days=3650,
                    is_very_new=False,
                    created_date=None,
                    lookup_mode="seeded-official-broker",
                    known_scam_category=None,
                    source_url=rec.get("source_url", sebi_meta["source_url"]),
                    snapshot_date=sebi_meta["snapshot_date"],
                    is_seeded_snapshot=True,
                )

    if allow_live_rdap and host:
        rdap_url = f"https://rdap.org/domain/{host}"
        try:
            req = Request(rdap_url, headers={"User-Agent": "NiveshRakshak/1.0"})
            with urlopen(req, timeout=timeout_seconds) as resp:  # noqa: S310
                payload = json.loads(resp.read().decode("utf-8"))
            for event in payload.get("events", []):
                if event.get("eventAction") == "registration" and event.get("eventDate"):
                    raw_date = str(event["eventDate"]).replace("Z", "+00:00")
                    created_dt = datetime.fromisoformat(raw_date)
                    if created_dt.tzinfo is None:
                        created_dt = created_dt.replace(tzinfo=UTC)
                    age_days = max(0, (datetime.now(UTC) - created_dt).days)
                    return DomainAgeResult(
                        domain=host,
                        age_days=age_days,
                        is_very_new=age_days < 90,
                        created_date=created_dt.date().isoformat(),
                        lookup_mode="rdap-live",
                        known_scam_category=None,
                        source_url=rdap_url,
                        snapshot_date=datetime.now(UTC).date().isoformat(),
                        is_seeded_snapshot=False,
                    )
        except (URLError, TimeoutError, ValueError, OSError, json.JSONDecodeError):
            pass

    return DomainAgeResult(
        domain=host,
        age_days=None,
        is_very_new=any(host.endswith(tld) for tld in _SUSPICIOUS_TLDS),
        created_date=None,
        lookup_mode="unavailable",
        known_scam_category=None,
        source_url=scam_meta["source_url"],
        snapshot_date=scam_meta["snapshot_date"],
        is_seeded_snapshot=True,
    )


def is_typosquat(domain: str, known_brokers: list[str] | None = None) -> TyposquatResult:
    """Detect look-alike, homoglyph, or brand-impersonation domains targeting known Indian brokers."""
    host = _normalize_domain(domain)
    sebi_data = _load_json_dataset("sebi_intermediaries.json")
    sebi_meta = sebi_data["metadata"]
    scam_data = _load_json_dataset("scam_domains.json")
    scam_meta = scam_data["metadata"]

    if not host:
        return TyposquatResult(
            domain=host,
            is_typosquat=False,
            matched_brand=None,
            reason=None,
            edit_distance=None,
            source_url=sebi_meta["source_url"],
            snapshot_date=sebi_meta["snapshot_date"],
        )

    # 1. Build official domain allow-list and brand tokens
    official_domains: set[str] = set()
    brand_tokens: dict[str, str] = {}
    for rec in sebi_data["records"]:
        for off in rec.get("official_domains", []):
            off_norm = _normalize_domain(off)
            official_domains.add(off_norm)
            sld = _extract_sld(off_norm)
            if len(sld) >= 4:
                brand_tokens[sld] = rec["name"]
        for alias in rec.get("aliases", []):
            compact = re.sub(r"[^a-z0-9]", "", alias.lower())
            if len(compact) >= 5:
                brand_tokens[compact] = rec["name"]

    if known_brokers:
        for broker in known_brokers:
            if "." in broker:
                off_norm = _normalize_domain(broker)
                official_domains.add(off_norm)
                sld = _extract_sld(off_norm)
                if len(sld) >= 4:
                    brand_tokens[sld] = broker
            else:
                compact = re.sub(r"[^a-z0-9]", "", broker.lower())
                if len(compact) >= 4:
                    brand_tokens[compact] = broker

    # Never flag an exact official broker domain or its subdomain
    for off in official_domains:
        if host == off or host.endswith(f".{off}"):
            return TyposquatResult(
                domain=host,
                is_typosquat=False,
                matched_brand=None,
                reason="Matches official broker domain",
                edit_distance=0,
                source_url=sebi_meta["source_url"],
                snapshot_date=sebi_meta["snapshot_date"],
            )

    # 2. Check known scam-domain snapshot directly
    for rec in scam_data["records"]:
        if _normalize_domain(rec["domain"]) == host:
            return TyposquatResult(
                domain=host,
                is_typosquat=True,
                matched_brand=rec.get("impersonated_brand"),
                reason=f"Listed in known scam/typosquat domain snapshot ({rec['category']})",
                edit_distance=None,
                source_url=rec.get("source_url", scam_meta["source_url"]),
                snapshot_date=scam_meta["snapshot_date"],
            )

    # 3. Check SLD edit distance, homoglyphs, and brand-keyword spoofing
    sld = _extract_sld(host)
    sld_compact = re.sub(r"[^a-z0-9]", "", sld)
    sld_homoglyph = sld_compact.translate(_HOMOGLYPH_TABLE).replace("rn", "m")

    for token, brand_name in brand_tokens.items():
        if token in sld_compact or token in sld_homoglyph:
            return TyposquatResult(
                domain=host,
                is_typosquat=True,
                matched_brand=brand_name,
                reason=f"Domain label '{sld}' embeds broker brand '{token}' on an unofficial domain",
                edit_distance=_levenshtein(sld_homoglyph, token),
                source_url=sebi_meta["source_url"],
                snapshot_date=sebi_meta["snapshot_date"],
            )
        dist = _levenshtein(sld_homoglyph, token)
        max_allowed = 1 if len(token) <= 6 else 2
        if 0 < dist <= max_allowed:
            return TyposquatResult(
                domain=host,
                is_typosquat=True,
                matched_brand=brand_name,
                reason=f"Domain label '{sld}' is within edit distance {dist} of '{token}'",
                edit_distance=dist,
                source_url=sebi_meta["source_url"],
                snapshot_date=sebi_meta["snapshot_date"],
            )

    return TyposquatResult(
        domain=host,
        is_typosquat=False,
        matched_brand=None,
        reason=None,
        edit_distance=None,
        source_url=sebi_meta["source_url"],
        snapshot_date=sebi_meta["snapshot_date"],
    )


def get_stock_profile(symbol: str) -> StockProfileResult:
    """Return market-cap tier, 30-day price/volume spike metrics, and surveillance status."""
    dataset = _load_json_dataset("stock_profiles.json")
    meta = dataset["metadata"]
    sym = symbol.strip().upper()
    surv = is_under_surveillance(sym)

    for rec in dataset["records"]:
        if str(rec["symbol"]).upper() == sym:
            mcap = float(rec["market_cap_cr"])
            cap_cat = str(rec["cap_category"])
            price_chg = float(rec["recent_price_change_30d_pct"])
            vol_ratio = float(rec["recent_volume_spike_ratio"])
            return StockProfileResult(
                symbol=sym,
                found=True,
                company_name=rec["company_name"],
                market_cap_cr=mcap,
                cap_category=cap_cat,
                recent_price_change_30d_pct=price_chg,
                recent_volume_spike_ratio=vol_ratio,
                under_surveillance=surv.under_surveillance,
                surveillance_measure=surv.measure,
                is_low_cap=cap_cat in {"micro", "small"} or mcap < 20_000,
                has_volume_or_price_spike=(price_chg >= 25.0 or vol_ratio >= 2.5),
                source_url=rec.get("source_url", meta["source_url"]),
                snapshot_date=meta["snapshot_date"],
                is_seeded_snapshot=bool(meta.get("is_seeded_snapshot", True)),
            )

    return StockProfileResult(
        symbol=sym,
        found=False,
        company_name=None,
        market_cap_cr=None,
        cap_category=None,
        recent_price_change_30d_pct=None,
        recent_volume_spike_ratio=None,
        under_surveillance=surv.under_surveillance,
        surveillance_measure=surv.measure,
        is_low_cap=False,
        has_volume_or_price_spike=False,
        source_url=meta["source_url"],
        snapshot_date=meta["snapshot_date"],
        is_seeded_snapshot=bool(meta.get("is_seeded_snapshot", True)),
    )


def get_sebi_warning(pattern: str) -> dict[str, Any] | None:
    """Retrieve a cited SEBI public caution notice matching a red-flag pattern."""
    dataset = _load_json_dataset("sebi_warnings.json")
    meta = dataset["metadata"]
    for rec in dataset["records"]:
        if rec["pattern"] == pattern:
            return {
                **rec,
                "snapshot_date": meta["snapshot_date"],
                "is_seeded_snapshot": bool(meta.get("is_seeded_snapshot", True)),
            }
    return None


def get_reference_metadata() -> list[dict[str, Any]]:
    """Return 'last updated' and honesty metadata for every reference dataset."""
    files = (
        "sebi_intermediaries.json",
        "nse_bse_surveillance.json",
        "sebi_warnings.json",
        "scam_domains.json",
        "upi_psp_handles.json",
        "stock_profiles.json",
    )
    summaries: list[dict[str, Any]] = []
    for filename in files:
        data = _load_json_dataset(filename)
        meta = data["metadata"]
        count = len(data["records"]) if "records" in data else len(data.get("handles", {}))
        summaries.append(
            {
                "dataset_name": meta["dataset_name"],
                "source_name": meta["source_name"],
                "source_url": meta["source_url"],
                "snapshot_date": meta["snapshot_date"],
                "is_seeded_snapshot": bool(meta.get("is_seeded_snapshot", True)),
                "record_count": count,
                "honesty_note": meta.get("honesty_note", ""),
            }
        )
    return summaries
