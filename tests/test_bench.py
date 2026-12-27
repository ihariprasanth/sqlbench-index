from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from bench import run_benchmark


class TestSqlBenchV2(unittest.TestCase):
    def test_all_7_strategies_agree_and_use_expected_plans(self) -> None:
        res = run_benchmark(n_rows=10_000, trials=5, insert_batch=500, seed=42)
        self.assertEqual(len(res), 7)
        results = [r["result"] for r in res]
        self.assertTrue(all(x == results[0] for x in results))

        by_name = {r["strategy"]: r for r in res}
        self.assertIn("SCAN events", by_name["full_table_scan"]["plan"])
        self.assertIn("COVERING INDEX", by_name["covering_index"]["plan"])
        self.assertIn("COVERING INDEX", by_name["covering_partial_index"]["plan"])
        # Partial covering index should be smaller than full covering index
        self.assertLess(
            by_name["covering_partial_index"]["index_size_mb"],
            by_name["covering_index"]["index_size_mb"],
        )


if __name__ == "__main__":
    unittest.main()
