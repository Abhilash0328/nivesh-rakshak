"""Deterministic weighted rules engine for Nivesh Rakshak (Phase 3).

Non-negotiable invariants:
1. Verdicts are strictly HIGH_RISK, CAUTION, or NO_RED_FLAGS_FOUND. Never output "safe".
2. Verdict is computed purely by deterministic Python rules from structured findings + lookup facts.
3. Every emitted flag MUST carry a source URL and snapshot_date; uncited claims are dropped.
"""

from __future__ import annotations

import re
from collections import Counter
from dataclasses import asdict, dataclass, field
from typing import Any, Literal

from backend.app.extractor import ExtractionResult
from backend.app.lookups import get_sebi_warning

VerdictLabel = Literal["HIGH_RISK", "CAUTION", "NO_RED_FLAGS_FOUND"]
SeverityLabel = Literal["high", "medium", "low"]

ALLOWED_VERDICTS: frozenset[str] = frozenset({"HIGH_RISK", "CAUTION", "NO_RED_FLAGS_FOUND"})

DEFAULT_CYBERCRIME_SOURCE = "https://cybercrime.gov.in/"
DEFAULT_SEBI_REGULATIONS_SOURCE = "https://www.sebi.gov.in/legal/regulations.html"
DEFAULT_SEBI_PRESS_SOURCE = "https://www.sebi.gov.in/media/press-releases.html"
DEFAULT_SNAPSHOT_DATE = "2026-11-27"


@dataclass(frozen=True)
class RuleFlag:
    """Single deterministic red-flag finding with mandatory source attribution."""

    rule_id: str
    title: str
    severity: SeverityLabel
    weight: int
    reason: str
    source_name: str
    source_url: str
    snapshot_date: str
    message_indices: list[int] = field(default_factory=list)
    evidence: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        """Serialize flag to a dictionary."""
        return asdict(self)


@dataclass(frozen=True)
class VerdictResult:
    """Deterministic risk verdict computed strictly from cited RuleFlags."""

    verdict: VerdictLabel
    risk_score: int
    flags: list[RuleFlag]
    dropped_uncited_count: int
    scam_stage: str  # none | hook | fake_wins | vip_group | app_download | withdrawal_block
    prompt_injection_detected: bool
    sources: list[dict[str, str]]

    def to_dict(self) -> dict[str, Any]:
        """Serialize verdict result to a plain dictionary."""
        return {
            "verdict": self.verdict,
            "risk_score": self.risk_score,
            "flags": [flag.to_dict() for flag in self.flags],
            "dropped_uncited_count": self.dropped_uncited_count,
            "scam_stage": self.scam_stage,
            "prompt_injection_detected": self.prompt_injection_detected,
            "sources": self.sources,
        }


def _normalize_claim_text(text: str) -> str:
    """Normalize profit-claim text to detect repeated identical/template shill messages."""
    return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9%\s]", " ", text.lower())).strip()


def _infer_scam_stage(extraction: ExtractionResult, flag_ids: set[str]) -> str:
    """Infer the WhatsApp investment-scam playbook stage from structured signals."""
    lower_text = extraction.masked_text.lower()
    if any(
        kw in lower_text
        for kw in ("withdrawal fee", "pay tax to withdraw", "account frozen", "unlock withdrawal")
    ):
        return "withdrawal_block"
    if "apk_sideload_request" in flag_ids or "lookalike_or_new_domain" in flag_ids:
        return "app_download"
    if (
        "group_migration_evasion" in flag_ids
        or "suspicious_investment_upi" in flag_ids
        or bool(extraction.group_name and "vip" in extraction.group_name.lower())
    ):
        return "vip_group"
    if (
        "repeated_identical_profit_claims" in flag_ids
        or "fake_profit_screenshot_signals" in flag_ids
        or len(extraction.profit_claims) >= 1
    ):
        return "fake_wins"
    if flag_ids:
        return "hook"
    return "none"


def enforce_source_citations(flags: list[RuleFlag]) -> tuple[list[RuleFlag], int]:
    """Drop any RuleFlag that lacks a valid source URL or snapshot date (Non-Negotiable #3)."""
    cited: list[RuleFlag] = []
    dropped = 0
    for flag in flags:
        if (
            flag.source_url
            and flag.source_url.startswith(("http://", "https://"))
            and flag.snapshot_date.strip()
        ):
            cited.append(flag)
        else:
            dropped += 1
    return cited, dropped


def evaluate_rules(
    extraction: ExtractionResult,
    lookups: dict[str, Any],
    screenshot_signals: list[dict[str, Any]] | None = None,
    extra_candidate_flags: list[RuleFlag] | None = None,
) -> VerdictResult:
    """Compute a deterministic verdict from extracted signals and Phase 1 lookup facts.

    All 12 required SEBI/cybercrime scam rules are evaluated independently of any LLM
    text or prompt-injection attempts inside the chat.
    """
    candidates: list[RuleFlag] = list(extra_candidate_flags or [])

    # 1. Foreign admin number
    foreign_codes = [c for c in extraction.admin_country_codes if c.get("is_foreign")]
    if foreign_codes:
        codes_str = ", ".join(sorted({str(c["value"]) for c in foreign_codes}))
        indices = sorted({int(c.get("message_index", 0)) for c in foreign_codes})
        warn = get_sebi_warning("fake_fii_qib_trading_app") or {}
        candidates.append(
            RuleFlag(
                rule_id="foreign_admin_number",
                title="Foreign Phone Number Promoting Indian Investments",
                severity="medium",
                weight=25,
                reason=(
                    f"Non-Indian dialing code(s) ({codes_str}) are promoting Indian stock tips "
                    "or investment groups, a common pattern in cross-border WhatsApp scam rings."
                ),
                source_name="SEBI Investor Caution Notices",
                source_url=str(warn.get("source_url") or DEFAULT_SEBI_PRESS_SOURCE),
                snapshot_date=str(warn.get("snapshot_date") or DEFAULT_SNAPSHOT_DATE),
                message_indices=indices,
                evidence={"foreign_country_codes": sorted({str(c["value"]) for c in foreign_codes})},
            )
        )

    # 2. Unregistered adviser giving advice
    adviser_checks: list[dict[str, Any]] = list(lookups.get("advisers", []))
    unregistered = [a for a in adviser_checks if not a.get("is_registered")]
    if unregistered:
        names = ", ".join(str(a.get("query") or "Unknown") for a in unregistered)
        indices = sorted({int(a.get("message_index", 0)) for a in unregistered})
        first = unregistered[0]
        candidates.append(
            RuleFlag(
                rule_id="unregistered_adviser",
                title="Unregistered Investment Adviser or Unverified SEBI Reg No",
                severity="high",
                weight=35,
                reason=(
                    f"Claimed adviser/registration ({names}) was not found in the SEBI registered "
                    "intermediaries reference list."
                ),
                source_name="SEBI Registered Intermediaries Portal",
                source_url=str(first.get("source_url") or DEFAULT_SEBI_PRESS_SOURCE),
                snapshot_date=str(first.get("snapshot_date") or DEFAULT_SNAPSHOT_DATE),
                message_indices=indices,
                evidence={"unregistered_claims": [a.get("query") for a in unregistered]},
            )
        )

    # 3. Impersonation of a registered adviser / broker / celebrity
    if extraction.impersonation_signals:
        entities = sorted({str(s.get("entity")) for s in extraction.impersonation_signals})
        indices = sorted({int(s.get("message_index", 0)) for s in extraction.impersonation_signals})
        warn = get_sebi_warning("fake_fii_qib_trading_app") or {}
        candidates.append(
            RuleFlag(
                rule_id="registered_adviser_impersonation",
                title="Suspected Impersonation of Registered Broker, Regulator, or Public Figure",
                severity="high",
                weight=40,
                reason=(
                    f"Messages invoke trusted brand/person ({', '.join(entities)}) alongside "
                    "unofficial VIP/FII/QIB desk, discount, or APK lures."
                ),
                source_name="SEBI Caution Against Fraudulent FII/QIB Impersonation",
                source_url=str(warn.get("source_url") or DEFAULT_SEBI_PRESS_SOURCE),
                snapshot_date=str(warn.get("snapshot_date") or DEFAULT_SNAPSHOT_DATE),
                message_indices=indices,
                evidence={"impersonated_entities": entities},
            )
        )

    # 4. Guaranteed returns
    if extraction.guaranteed_return_phrases:
        phrases = [str(p.get("text")) for p in extraction.guaranteed_return_phrases[:3]]
        indices = sorted({int(p.get("message_index", 0)) for p in extraction.guaranteed_return_phrases})
        warn = get_sebi_warning("guaranteed_returns") or {}
        candidates.append(
            RuleFlag(
                rule_id="guaranteed_returns",
                title="Guaranteed or Risk-Free Equity Return Claims",
                severity="high",
                weight=35,
                reason=(
                    f"Promised assured/guaranteed returns ({', '.join(phrases)}). "
                    "SEBI regulations prohibit promising guaranteed returns in equity markets."
                ),
                source_name="SEBI (Investment Advisers / Research Analysts) Regulations",
                source_url=str(warn.get("source_url") or DEFAULT_SEBI_REGULATIONS_SOURCE),
                snapshot_date=str(warn.get("snapshot_date") or DEFAULT_SNAPSHOT_DATE),
                message_indices=indices,
                evidence={"phrases": phrases},
            )
        )

    # 5. Repeated identical profit claims (shill/bot coordination)
    claim_texts = [_normalize_claim_text(str(p.get("text", ""))) for p in extraction.profit_claims]
    msg_texts = [
        _normalize_claim_text(str(m.get("text", "")))
        for m in extraction.messages
        if any(int(p.get("message_index", -1)) == int(m.get("index", -2)) for p in extraction.profit_claims)
    ]
    claim_counts = Counter(t for t in claim_texts if t)
    msg_counts = Counter(t for t in msg_texts if t)
    repeated = [t for t, c in claim_counts.items() if c >= 2] or [
        t for t, c in msg_counts.items() if c >= 2
    ]
    if repeated:
        indices = sorted({int(p.get("message_index", 0)) for p in extraction.profit_claims})
        warn = get_sebi_warning("pump_and_dump") or {}
        candidates.append(
            RuleFlag(
                rule_id="repeated_identical_profit_claims",
                title="Repeated Identical Profit Testimonials (Shill/Bot Pattern)",
                severity="medium",
                weight=20,
                reason=(
                    "Multiple messages repeat identical profit claims, a common tactic used by "
                    "coordinated scam groups to manufacture social proof."
                ),
                source_name="SEBI Enforcement & Investor Caution Guidance",
                source_url=str(warn.get("source_url") or DEFAULT_SEBI_PRESS_SOURCE),
                snapshot_date=str(warn.get("snapshot_date") or DEFAULT_SNAPSHOT_DATE),
                message_indices=indices,
                evidence={"repeated_phrases": repeated[:3]},
            )
        )

    # 6. "Old group banned" / group migration invite
    if extraction.group_migration_invites:
        indices = sorted({int(g.get("message_index", 0)) for g in extraction.group_migration_invites})
        candidates.append(
            RuleFlag(
                rule_id="group_migration_evasion",
                title="Group Ban Evasion / Migration to Backup VIP Group",
                severity="medium",
                weight=25,
                reason=(
                    "Admins urge members to migrate to a backup/VIP group after an earlier group "
                    "was banned or blocked—a classic enforcement-evasion pattern."
                ),
                source_name="National Cybercrime Reporting Portal Advisory",
                source_url=DEFAULT_CYBERCRIME_SOURCE,
                snapshot_date=DEFAULT_SNAPSHOT_DATE,
                message_indices=indices,
                evidence={
                    "invites": [g.get("text") for g in extraction.group_migration_invites[:3]]
                },
            )
        )

    # 7. APK / sideload request
    apk_reqs = [a for a in extraction.app_download_requests if a.get("is_apk") or a.get("app_name")]
    if apk_reqs:
        indices = sorted({int(a.get("message_index", 0)) for a in apk_reqs})
        warn = get_sebi_warning("fake_fii_qib_trading_app") or {}
        candidates.append(
            RuleFlag(
                rule_id="apk_sideload_request",
                title="Unofficial APK Download / Sideloading Request",
                severity="high",
                weight=45,
                reason=(
                    "Requests downloading an APK or unofficial trading app outside Play Store / "
                    "App Store. Legitimate SEBI-registered brokers never distribute APKs over WhatsApp."
                ),
                source_name="SEBI Caution Against Fraudulent Trading Apps",
                source_url=str(warn.get("source_url") or DEFAULT_SEBI_PRESS_SOURCE),
                snapshot_date=str(warn.get("snapshot_date") or DEFAULT_SNAPSHOT_DATE),
                message_indices=indices,
                evidence={"apps": [a.get("app_name") or a.get("text") for a in apk_reqs[:3]]},
            )
        )

    # 8. Look-alike (typosquat) or very new domain
    domain_checks: list[dict[str, Any]] = list(lookups.get("domains", []))
    flagged_domains = [
        d for d in domain_checks if d.get("is_typosquat") or d.get("is_very_new")
    ]
    if flagged_domains:
        indices = sorted({int(d.get("message_index", 0)) for d in flagged_domains})
        first = flagged_domains[0]
        reasons = []
        for d in flagged_domains:
            if d.get("is_typosquat"):
                reasons.append(f"{d['domain']} mimics {d.get('matched_brand') or 'a known broker'}")
            elif d.get("is_very_new"):
                age = d.get("age_days")
                reasons.append(
                    f"{d['domain']} is newly registered ({age} days old)"
                    if age is not None
                    else f"{d['domain']} uses a high-risk/new TLD"
                )
        candidates.append(
            RuleFlag(
                rule_id="lookalike_or_new_domain",
                title="Look-Alike or Newly Registered Domain",
                severity="high",
                weight=35,
                reason="; ".join(reasons) + ".",
                source_name="Known Scam Domains & SEBI Broker Allow-List",
                source_url=str(first.get("source_url") or DEFAULT_CYBERCRIME_SOURCE),
                snapshot_date=str(first.get("snapshot_date") or DEFAULT_SNAPSHOT_DATE),
                message_indices=indices,
                evidence={"flagged_domains": [d["domain"] for d in flagged_domains]},
            )
        )

    # 9. Invalid or personal-account UPI for investment
    upi_checks: list[dict[str, Any]] = list(lookups.get("upis", []))
    flagged_upis = [
        u
        for u in upi_checks
        if (not u.get("is_valid_syntax"))
        or (not u.get("is_known_psp"))
        or (u.get("looks_personal_account") and not u.get("is_sebi_valid_handle"))
    ]
    if flagged_upis:
        indices = sorted({int(u.get("message_index", 0)) for u in flagged_upis})
        first = flagged_upis[0]
        vpas = ", ".join(str(u.get("upi_id")) for u in flagged_upis)
        warn = get_sebi_warning("personal_upi_collection") or {}
        candidates.append(
            RuleFlag(
                rule_id="suspicious_investment_upi",
                title="Personal or Unverified UPI ID Used for Investment Payment",
                severity="high",
                weight=35,
                reason=(
                    f"UPI ID(s) ({vpas}) appear to be personal/unverified handles rather than a "
                    "SEBI-validated (@valid) intermediary payment handle."
                ),
                source_name="SEBI @valid UPI & NPCI Handle Verification",
                source_url=str(
                    warn.get("source_url") or first.get("source_url") or DEFAULT_SEBI_PRESS_SOURCE
                ),
                snapshot_date=str(first.get("snapshot_date") or DEFAULT_SNAPSHOT_DATE),
                message_indices=indices,
                evidence={"upi_ids": [u.get("upi_id") for u in flagged_upis]},
            )
        )

    # 10. Stock under NSE/BSE surveillance (ASM / GSM)
    stock_checks: list[dict[str, Any]] = list(lookups.get("stocks", []))
    surveilled = [s for s in stock_checks if s.get("under_surveillance")]
    if surveilled:
        indices = sorted({int(s.get("message_index", 0)) for s in surveilled})
        first = surveilled[0]
        desc = ", ".join(
            f"{s['symbol']} ({s.get('surveillance_measure') or 'ASM/GSM'})" for s in surveilled
        )
        candidates.append(
            RuleFlag(
                rule_id="stock_under_surveillance",
                title="Promoted Stock Is Under NSE/BSE Surveillance (ASM/GSM)",
                severity="medium",
                weight=25,
                reason=(
                    f"Stock(s) promoted in this chat are under exchange surveillance: {desc}."
                ),
                source_name="NSE/BSE ASM & GSM Surveillance List",
                source_url=str(first.get("surveillance_source_url") or first.get("source_url") or ""),
                snapshot_date=str(first.get("snapshot_date") or DEFAULT_SNAPSHOT_DATE),
                message_indices=indices,
                evidence={"surveilled_symbols": [s["symbol"] for s in surveilled]},
            )
        )

    # 11. Low-cap stock + urgency + coordinated promotion (pump-and-dump)
    low_cap_stocks = [s for s in stock_checks if s.get("is_low_cap")]
    has_coordinated_buying = bool(
        extraction.urgency_phrases
        or len(extraction.profit_claims) >= 1
        or any(s.get("has_volume_or_price_spike") for s in low_cap_stocks)
    )
    if low_cap_stocks and has_coordinated_buying and (
        bool(extraction.urgency_phrases) or any(s.get("has_volume_or_price_spike") for s in low_cap_stocks)
    ):
        indices = sorted(
            {int(s.get("message_index", 0)) for s in low_cap_stocks}
            | {int(u.get("message_index", 0)) for u in extraction.urgency_phrases}
        )
        first = low_cap_stocks[0]
        syms = ", ".join(sorted({str(s["symbol"]) for s in low_cap_stocks}))
        warn = get_sebi_warning("pump_and_dump") or {}
        candidates.append(
            RuleFlag(
                rule_id="pump_and_dump_pattern",
                title="Coordinated Pump-and-Dump Pattern on Low-Cap Stock",
                severity="high",
                weight=40,
                reason=(
                    f"Low-cap stock(s) ({syms}) with elevated recent price/volume spikes are being "
                    "pushed with urgency or coordinated entry windows—a classic pump-and-dump signature."
                ),
                source_name="SEBI PFUTP Enforcement & NSE/BSE Market Profile",
                source_url=str(warn.get("source_url") or first.get("source_url") or DEFAULT_SEBI_PRESS_SOURCE),
                snapshot_date=str(first.get("snapshot_date") or DEFAULT_SNAPSHOT_DATE),
                message_indices=indices,
                evidence={
                    "symbols": sorted({str(s["symbol"]) for s in low_cap_stocks}),
                    "urgency_count": len(extraction.urgency_phrases),
                },
            )
        )

    # 12. Fake-profit screenshot signals
    if screenshot_signals:
        signal_texts = [str(s.get("detail") or s.get("signal")) for s in screenshot_signals[:3]]
        candidates.append(
            RuleFlag(
                rule_id="fake_profit_screenshot_signals",
                title="Potential Fake or Manipulated Profit Screenshot Detected",
                severity="high",
                weight=30,
                reason=(
                    f"Visual inspection flagged screenshot anomalies: {'; '.join(signal_texts)}."
                ),
                source_name="SEBI & Cybercrime Advisory on Doctored Profit Screenshots",
                source_url=DEFAULT_CYBERCRIME_SOURCE,
                snapshot_date=DEFAULT_SNAPSHOT_DATE,
                message_indices=[0],
                evidence={"signals": signal_texts},
            )
        )

    cited_flags, dropped_count = enforce_source_citations(candidates)
    total_score = min(100, sum(f.weight for f in cited_flags))
    flag_ids = {f.rule_id for f in cited_flags}

    # Deterministic verdict computation — NEVER outputs "safe"
    critical_single_hit = bool(
        flag_ids & {"apk_sideload_request", "registered_adviser_impersonation"}
    )
    if total_score >= 45 or critical_single_hit:
        verdict: VerdictLabel = "HIGH_RISK"
    elif total_score >= 20 or len(cited_flags) >= 1:
        verdict = "CAUTION"
    else:
        verdict = "NO_RED_FLAGS_FOUND"

    assert verdict in ALLOWED_VERDICTS  # defensive invariant

    # Deduplicate sources for response citation footer
    seen_sources: dict[str, dict[str, str]] = {}
    for flag in cited_flags:
        key = f"{flag.source_name}|{flag.source_url}"
        if key not in seen_sources:
            seen_sources[key] = {
                "name": flag.source_name,
                "url": flag.source_url,
                "snapshot_date": flag.snapshot_date,
            }

    return VerdictResult(
        verdict=verdict,
        risk_score=total_score,
        flags=cited_flags,
        dropped_uncited_count=dropped_count,
        scam_stage=_infer_scam_stage(extraction, flag_ids),
        prompt_injection_detected=extraction.prompt_injection_detected,
        sources=list(seen_sources.values()),
    )
