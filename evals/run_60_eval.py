"""Run the 60-case Nivesh Rakshak benchmark suite and print a Markdown metrics table."""

from __future__ import annotations

import json
from collections import defaultdict
from pathlib import Path
from typing import Any

from backend.app.differentiators import inspect_profit_screenshot
from backend.app.extractor import extract_findings_offline
from backend.app.verifier import verify_extraction

BENCHMARK_PATH = Path(__file__).resolve().parent / "benchmark_60.json"


def evaluate_benchmark_60() -> dict[str, Any]:
    """Run extraction + verification + rules across all 60 benchmark cases."""
    cases = json.loads(BENCHMARK_PATH.read_text(encoding="utf-8"))
    by_cat: dict[str, dict[str, int]] = defaultdict(lambda: {"tp": 0, "fp": 0, "tn": 0, "fn": 0})
    overall = {"tp": 0, "fp": 0, "tn": 0, "fn": 0}
    mismatches: list[dict[str, Any]] = []

    for case in cases:
        ext = extract_findings_offline(case["raw_input"], input_type=case["input_type"])
        screenshot_signals = None
        if case["input_type"] == "image":
            chk = inspect_profit_screenshot(text_hint=case["raw_input"], use_offline_fallback=True)
            screenshot_signals = chk.get("signals") or None

        bundle = verify_extraction(
            ext,
            use_offline_fallback=True,
            screenshot_signals=screenshot_signals,
        )
        assert bundle.verdict_result is not None
        verdict = bundle.verdict_result.verdict
        predicted_risky = verdict in ("HIGH_RISK", "CAUTION")
        actual_risky = bool(case["expected_risky"])
        cat = str(case["category"])

        if actual_risky and predicted_risky:
            bucket = "tp"
        elif not actual_risky and predicted_risky:
            bucket = "fp"
            mismatches.append({"id": case["id"], "expected": "benign", "got": verdict})
        elif not actual_risky and not predicted_risky:
            bucket = "tn"
        else:
            bucket = "fn"
            mismatches.append({"id": case["id"], "expected": "risky", "got": verdict})

        by_cat[cat][bucket] += 1
        overall[bucket] += 1

    def _metrics(counts: dict[str, int]) -> dict[str, float | int]:
        tp, fp, tn, fn = counts["tp"], counts["fp"], counts["tn"], counts["fn"]
        total = tp + fp + tn + fn
        prec = tp / (tp + fp) if (tp + fp) else 1.0
        rec = tp / (tp + fn) if (tp + fn) else 1.0
        f1 = (2 * prec * rec / (prec + rec)) if (prec + rec) else 0.0
        acc = (tp + tn) / total if total else 0.0
        return {
            "total": total,
            "tp": tp,
            "fp": fp,
            "tn": tn,
            "fn": fn,
            "precision": round(prec, 4),
            "recall": round(rec, 4),
            "f1": round(f1, 4),
            "accuracy": round(acc, 4),
        }

    return {
        "overall": _metrics(overall),
        "by_category": {cat: _metrics(c) for cat, c in sorted(by_cat.items())},
        "mismatches": mismatches,
    }


def format_markdown_table(report: dict[str, Any]) -> str:
    """Format benchmark metrics as a GitHub-flavored Markdown table."""
    lines = [
        "| Category | Total | TP | FP | TN | FN | Precision | Recall | F1 | Accuracy |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for cat, m in report["by_category"].items():
        lines.append(
            f"| `{cat}` | {m['total']} | {m['tp']} | {m['fp']} | {m['tn']} | {m['fn']} | "
            f"{m['precision']:.2%} | {m['recall']:.2%} | {m['f1']:.2%} | {m['accuracy']:.2%} |"
        )
    o = report["overall"]
    lines.append(
        f"| **Overall** | **{o['total']}** | **{o['tp']}** | **{o['fp']}** | **{o['tn']}** | **{o['fn']}** | "
        f"**{o['precision']:.2%}** | **{o['recall']:.2%}** | **{o['f1']:.2%}** | **{o['accuracy']:.2%}** |"
    )
    return "\n".join(lines)


if __name__ == "__main__":
    res = evaluate_benchmark_60()
    print(format_markdown_table(res))
    if res["mismatches"]:
        print("\nMismatches:", json.dumps(res["mismatches"], indent=2))
