from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from join_order_bench import run_join_order_benchmark


class TestJoinOrderBench(unittest.TestCase):
    def test_unindexed_vs_indexed_results_agree(self) -> None:
        rows = run_join_order_benchmark(n_rows=2_000, trials=3, seed=42)
        self.assertEqual(len(rows), 2)
        by_name = {r["name"]: r for r in rows}

        self.assertEqual(
            by_name["unindexed_join_order_limit"]["row_count"],
            by_name["indexed_join_order_limit"]["row_count"],
        )
        self.assertTrue(by_name["unindexed_join_order_limit"]["uses_temp_btree"])
        self.assertFalse(by_name["indexed_join_order_limit"]["uses_temp_btree"])

    def test_invalid_trials_raises(self) -> None:
        with self.assertRaises(ValueError):
            run_join_order_benchmark(n_rows=100, trials=0)


if __name__ == "__main__":
    unittest.main()