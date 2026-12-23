from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from bench import run_benchmark


class TestSqlBench(unittest.TestCase):
    def test_all_strategies_agree_and_use_covering_index(self) -> None:
        res = run_benchmark(n_rows=10_000, trials=5, seed=42)
        results = [r["result"] for r in res]
        self.assertTrue(all(x == results[0] for x in results))
        self.assertIn("COVERING INDEX", res[-1]["plan"])


if __name__ == "__main__":
    unittest.main()
