"""Verification orchestrator connecting Phase 1 lookups, Gemini 4 Argon Search Grounding, and Phase 3 rules."""

from __future__ import annotations

import os
from dataclasses import asdict, dataclass, field
from datetime import UTC, datetime
from typing import Any

from backend.app.extractor import ExtractionResult
from backend.app.lookups import (
    domain_age,
    get_stock_profile,
    is_registered_adviser,
    is_typosquat,
    is_under_surveillance,
    is_valid_upi_handle,
)
from backend.app.rules import VerdictResult, evaluate_rules


@dataclass(frozen=True)
class WebEvidenceItem:
    """A single cited web-grounding evidence item from Gemini 4 Argon + Google Search."""

    title: str
    url: str
    snippet: str
    retrieved_date: str

    def to_dict(self) -> dict[str, Any]:
        """Serialize web evidence item."""
        return asdict(self)


@dataclass
class VerificationBundle:
    """Complete Phase 3 verification output (lookups + cited web evidence + deterministic verdict)."""

    lookups: dict[str, Any] = field(default_factory=dict)
    web_evidence: list[dict[str, Any]] = field(default_factory=list)
    verdict_result: VerdictResult | None = None

    def to_dict(self) -> dict[str, Any]:
        """Serialize verification bundle to a dictionary."""
        return {
            "lookups": self.lookups,
            "web_evidence": self.web_evidence,
            **(self.verdict_result.to_dict() if self.verdict_result else {}),
        }


def run_lookups_for_extraction(
    extraction: ExtractionResult,
    allow_live_rdap: bool = False,
) -> dict[str, Any]:
    """Run all Phase 1 deterministic lookups on every entity found during extraction."""
    advisers_out: list[dict[str, Any]] = []
    for adv in extraction.claimed_advisers:
        query = str(adv.get("reg_no") or adv.get("name") or "").strip()
        if not query:
            continue
        res = is_registered_adviser(query).to_dict()
        res["message_index"] = int(adv.get("message_index", 0))
        res["claimed_name"] = adv.get("name")
        res["claimed_reg_no"] = adv.get("reg_no")
        advisers_out.append(res)

    stocks_out: list[dict[str, Any]] = []
    seen_syms: set[str] = set()
    for stk in extraction.stock_symbols:
        sym = str(stk.get("symbol") or "").upper()
        if not sym or sym in seen_syms:
            continue
        seen_syms.add(sym)
        prof = get_stock_profile(sym).to_dict()
        surv = is_under_surveillance(sym)
        prof["surveillance_source_url"] = surv.source_url
        prof["surveillance_reason"] = surv.reason
        prof["message_index"] = int(stk.get("message_index", 0))
        stocks_out.append(prof)

    upis_out: list[dict[str, Any]] = []
    seen_upis: set[str] = set()
    for upi in extraction.upi_ids:
        vpa = str(upi.get("vpa") or "").lower()
        if not vpa or vpa in seen_upis:
            continue
        seen_upis.add(vpa)
        res = is_valid_upi_handle(vpa).to_dict()
        res["payee_name"] = upi.get("payee_name")
        res["message_index"] = int(upi.get("message_index", 0))
        upis_out.append(res)

    domains_out: list[dict[str, Any]] = []
    seen_domains: set[str] = set()
    for link in extraction.links_and_domains:
        dom = str(link.get("domain") or "").lower()
        if not dom or dom in seen_domains:
            continue
        seen_domains.add(dom)
        # Skip whatsapp/telegram invite links from broker typosquatting (handled by migration rule)
        if dom in {"chat.whatsapp.com", "t.me", "wa.me"}:
            continue
        age_res = domain_age(dom, allow_live_rdap=allow_live_rdap)
        typo_res = is_typosquat(dom)
        domains_out.append(
            {
                "domain": dom,
                "url": link.get("url"),
                "age_days": age_res.age_days,
                "is_very_new": age_res.is_very_new,
                "lookup_mode": age_res.lookup_mode,
                "known_scam_category": age_res.known_scam_category,
                "is_typosquat": typo_res.is_typosquat,
                "matched_brand": typo_res.matched_brand,
                "typosquat_reason": typo_res.reason,
                "source_url": typo_res.source_url if typo_res.is_typosquat else age_res.source_url,
                "snapshot_date": age_res.snapshot_date,
                "message_index": int(link.get("message_index", 0)),
            }
        )

    return {
        "advisers": advisers_out,
        "stocks": stocks_out,
        "upis": upis_out,
        "domains": domains_out,
    }


def fetch_grounded_web_evidence(
    extraction: ExtractionResult,
    use_offline_fallback: bool = False,
) -> list[WebEvidenceItem]:
    """Use Gemini 4 Argon with Grounding with Google Search to fetch cited web evidence.

    Only returns items backed by real grounding URLs; drops any uncited claim.
    """
    api_key = os.getenv("GEMINI_API_KEY", "")
    if use_offline_fallback or not api_key or api_key == "MY_GEMINI_API_KEY":
        return []

    entities: list[str] = []
    for adv in extraction.claimed_advisers[:2]:
        entities.append(str(adv.get("reg_no") or adv.get("name")))
    for dom in extraction.links_and_domains[:2]:
        if dom.get("domain") not in {"chat.whatsapp.com", "t.me"}:
            entities.append(str(dom.get("domain")))
    for app in extraction.app_download_requests[:2]:
        if app.get("app_name"):
            entities.append(str(app.get("app_name")))
    if not entities:
        return []

    try:
        from google import genai  # type: ignore[import-not-found]
        from google.genai import types  # type: ignore[import-not-found]

        client = genai.Client(api_key=api_key)
        query_prompt = (
            "Search for SEBI warnings, scam reports, or official registration status regarding "
            f"these entities in India: {', '.join(entities)}. "
            "Summarize only factual, verifiable findings."
        )
        response = client.models.generate_content(
            model="gemini-4-argon",
            contents=query_prompt,
            config=types.GenerateContentConfig(
                tools=[types.Tool(google_search=types.GoogleSearch())],
            ),
        )

        today = datetime.now(UTC).date().isoformat()
        items: list[WebEvidenceItem] = []
        candidates = getattr(response, "candidates", None) or []
        if candidates:
            gm = getattr(candidates[0], "grounding_metadata", None)
            chunks = getattr(gm, "grounding_chunks", None) or []
            for chunk in chunks[:5]:
                web = getattr(chunk, "web", None)
                url = str(getattr(web, "uri", "") or "")
                title = str(getattr(web, "title", "") or "Google Search Grounding Result")
                if url.startswith(("http://", "https://")):
                    items.append(
                        WebEvidenceItem(
                            title=title,
                            url=url,
                            snippet=(response.text or "")[:240].strip(),
                            retrieved_date=today,
                        )
                    )
        return items
    except Exception:  # noqa: BLE001
        return []


def verify_extraction(
    extraction: ExtractionResult,
    use_offline_fallback: bool = False,
    allow_live_rdap: bool = False,
    screenshot_signals: list[dict[str, Any]] | None = None,
) -> VerificationBundle:
    """Execute full Phase 3 verification: Phase 1 lookups -> Argon grounding -> deterministic rules."""
    lookups = run_lookups_for_extraction(extraction, allow_live_rdap=allow_live_rdap)
    web_items = fetch_grounded_web_evidence(
        extraction, use_offline_fallback=use_offline_fallback
    )
    verdict = evaluate_rules(
        extraction=extraction,
        lookups=lookups,
        screenshot_signals=screenshot_signals,
    )
    return VerificationBundle(
        lookups=lookups,
        web_evidence=[item.to_dict() for item in web_items],
        verdict_result=verdict,
    )
