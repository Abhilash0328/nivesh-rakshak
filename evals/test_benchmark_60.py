"""Automated pytest gate for the 60-chat Phase 8 benchmark suite."""

import unittest

from evals.run_60_eval import evaluate_benchmark_60


class TestBenchmark60(unittest.TestCase):
    """Ensure 60-chat benchmark meets >= 90% precision, recall, and accuracy."""

    def test_60_chat_benchmark_metrics(self) -> None:
        report = evaluate_benchmark_60()
        overall = report["overall"]
        self.assertGreaterEqual(overall["total"], 60)
        self.assertGreaterEqual(overall["precision"], 0.90)
        self.assertGreaterEqual(overall["recall"], 0.90)
        self.assertGreaterEqual(overall["accuracy"], 0.90)


if __name__ == "__main__":
    unittest.main()
