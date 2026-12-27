# sqlbench-index v2.0

A reproducible **Database / SQL Internals Lab** comparing **7 SQLite B-tree indexing strategies** across **`250,000` file-backed rows** — measuring query latency (`p50`/`p95`), scaling curves (`10k → 250k`), index disk footprint (`MB`), index build time, and **`10,000`-row batch `INSERT` write amplification**.

**Interactive SQL Query Plan Lab:** https://ihariprasanth.github.io/sqlbench-index/

## Measured Charts (`250,000` File-Backed SQLite Rows, `40` Trials)

![Query Latency Log Scale](docs/charts/latency_speedup.svg)

![Scaling Curve 10k to 250k Rows](docs/charts/scaling_curve.svg)

![Write Overhead and Disk Footprint Trade-off](docs/charts/read_vs_write_tradeoff.svg)

## Measured Summary Table

| Strategy | Avg Latency (ms) | Speedup vs Scan | Index Size (MB) | 10k INSERT (ms) | `EXPLAIN QUERY PLAN` |
| --- | ---: | ---: | ---: | ---: | --- |
| `full_table_scan` | `28.9760` | `1.0×` | `0.00` | **`22.4`** | `SCAN events` |
| `wrong_order_composite` | `18.0780` | `1.6×` | `4.29` | `290.4` | `SEARCH events USING INDEX idx_wrong (created_day>?)` |
| `single_col_index` | `6.3195` | `4.6×` | `2.46` | `92.7` | `SEARCH events USING INDEX idx_tenant (tenant_id=?)` |
| `composite_index` | `0.3252` | `89.1×` | `4.29` | `280.1` | `SEARCH events USING INDEX idx_comp (tenant_id=? AND status=? AND created_day>?)` |
| `partial_index` | `0.3048` | `95.1×` | **`0.78`** | **`41.9`** | `SEARCH events USING INDEX idx_partial (tenant_id=? AND created_day>?)` |
| **`covering_index`** | **`0.1480`** | **`195.7×`** | `5.01` | `291.2` | `SEARCH events USING COVERING INDEX idx_covering (...)` |
| **`covering_partial_index`** | `0.2101` | `137.9×` | **`0.97`** | **`49.2`** | `SEARCH events USING COVERING INDEX idx_cov_part (...)` |

## Key Findings (Including Honest Trade-Offs)

1. **The leftmost-prefix trap is expensive:** Putting range column `created_day` first (`wrong_order_composite`) burned **`4.29 MB`** of disk and slowed batch inserts **`13.0×`** (`22.4 → 290.4 ms`), while yielding only **`1.6×`** read speedup.
2. **Full covering index maximizes raw reads:** `covering_index` reached **`0.148 ms` (`195.7×`)** with zero heap lookups, at the cost of **`5.01 MB`** disk and **`291.2 ms`** per 10k inserts.
3. **Partial covering index wins the production trade-off:** `covering_partial_index` delivered **`137.9×`** read speedup (`0.210 ms`) while shrinking index size **`5.2×`** (`0.97 MB` vs `5.01 MB`) and speeding writes **`5.9×`** (`49.2 ms` vs `291.2 ms`).

## Reproduce

```bash
python -m unittest discover -s tests -v
python src/bench.py --rows 250000 --trials 40
python scripts/generate_charts.py
```

## Open to Contributors

[![PRs Welcome](https://img.shields.io/badge/PRs-welcome-brightgreen.svg)](https://github.com/ihariprasanth/sqlbench-index/pulls) [![Good First Issues](https://img.shields.io/github/issues/ihariprasanth/sqlbench-index/good%20first%20issue)](https://github.com/ihariprasanth/sqlbench-index/issues) [![Open Issues](https://img.shields.io/github/issues/ihariprasanth/sqlbench-index)](https://github.com/ihariprasanth/sqlbench-index/issues)

Collaborators and open-source contributors are welcome! Check [CONTRIBUTING.md](CONTRIBUTING.md) for local setup, test commands, and open ideas — or [open a feature idea issue](https://github.com/ihariprasanth/sqlbench-index/issues/new/choose) to claim a task or request collaborator access.

## License

MIT License — see [LICENSE](LICENSE).
