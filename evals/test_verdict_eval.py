"""Phase 3 end-to-end verdict evaluation harness reporting Precision, Recall, and F1."""

import json
import unittest
from pathlib import Path

from backend.app.extractor import extract_findings_offline
from backend.app.verifier import verify_extraction

FIXTURES_PATH = Path(__file__).resolve().parent / "fixtures.json"


def compute_verdict_metrics() -> dict[str, float | int]:
    """Evaluate precision and recall of scam/pump-and-dump detection across labelled fixtures."""
    fixtures = json.loads(FIXTURES_PATH.read_text(encoding="utf-8"))
    tp = fp = tn = fn = 0

    for fx in fixtures:
        ext = extract_findings_offline(fx["raw_input"], input_type=fx["input_type"])
        bundle = verify_extraction(ext, use_offline_fallback=True)
        assert bundle.verdict_result is not None
        verdict = bundle.verdict_result.verdict

        is_actual_risky = fx["category"] != "benign"
        is_predicted_risky = verdict in ("HIGH_RISK", "CAUTION")

        if is_actual_risky and is_predicted_risky:
            tp += 1
        elif not is_actual_risky and is_predicted_risky:
            fp += 1
        elif not is_actual_risky and not is_predicted_risky:
            tn += 1
        else:
            fn += 1

    precision = tp / (tp + fp) if (tp + fp) else 0.0
    recall = tp / (tp + fn) if (tp + fn) else 0.0
    f1 = (2 * precision * recall / (precision + recall)) if (precision + recall) else 0.0
    return {
        "total": len(fixtures),
        "tp": tp,
        "fp": fp,
        "tn": tn,
        "fn": fn,
        "precision": round(precision, 4),
        "recall": round(recall, 4),
        "f1": round(f1, 4),
    }


class TestVerdictEval(unittest.TestCase):
    """Verify end-to-end precision and recall on all labelled fixtures."""

    def test_verdict_precision_and_recall(self) -> None:
        """Report precision/recall and assert >= 0.90 on both."""
        metrics = compute_verdict_metrics()
        self.assertGreaterEqual(metrics["total"], 10)
        self.assertGreaterEqual(metrics["precision"], 0.90)
        self.assertGreaterEqual(metrics["recall"], 0.90)


if __name__ == "__main__":
    print(json.dumps(compute_verdict_metrics(), indent=2))
    unittest.main()
