from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from rowid_compare import run_rowid_comparison


class TestRowidCompare(unittest.TestCase):
    def test_variants_agree_on_range_count_and_have_positive_size(self) -> None:
        rows = run_rowid_comparison(n_rows=2_000, trials=2, seed=42)
        self.assertEqual(len(rows), 2)
        by_variant = {r["variant"]: r for r in rows}

        rowid_res = by_variant["rowid_btree"]
        without_res = by_variant["without_rowid"]

        self.assertGreater(rowid_res["db_bytes"], 0)
        self.assertGreater(without_res["db_bytes"], 0)
        self.assertEqual(rowid_res["range_scan_count"], without_res["range_scan_count"])

    def test_invalid_inputs_raise(self) -> None:
        with self.assertRaises(ValueError):
            run_rowid_comparison(n_rows=0, trials=2)
        with self.assertRaises(ValueError):
            run_rowid_comparison(n_rows=100, trials=0)


if __name__ == "__main__":
    unittest.main()