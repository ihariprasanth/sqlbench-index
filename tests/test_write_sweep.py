from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from write_sweep import run_write_sweep, run_write_sweep_suite


class TestWriteSweep(unittest.TestCase):
    def test_final_count_and_indexed_variants(self) -> None:
        rows = run_write_sweep_suite(rows=2_000, batch_size=250)
        self.assertEqual(len(rows), 3)
        for r in rows:
            self.assertEqual(r["final_count"], 1_750)
            self.assertGreaterEqual(r["update_ms"], 0.0)
            self.assertGreaterEqual(r["delete_ms"], 0.0)

    def test_invalid_inputs_raise(self) -> None:
        with self.assertRaises(ValueError):
            run_write_sweep("no_index", (), rows=0, batch_size=10)
        with self.assertRaises(ValueError):
            run_write_sweep("no_index", (), rows=100, batch_size=0)


if __name__ == "__main__":
    unittest.main()