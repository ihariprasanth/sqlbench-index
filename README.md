# sqlbench-index

Reproducible **Database / SQL Engineering** benchmark comparing **full table scans**, **single-column**, **composite**, and **covering B-tree indexes** in SQLite using `EXPLAIN QUERY PLAN` and wall-clock latency measurements.

## Measured Results (`50,000` rows, `25` trials, `seed=42`, Python 3.12 SQLite)

| Strategy | Avg Latency (ms) | Speedup vs. Scan | `EXPLAIN QUERY PLAN` |
| --- | ---: | ---: | --- |
| `full_table_scan` | 4.025 | 1.0× | `SCAN events` |
| `single_col_index` | 0.128 | 31.4× | `SEARCH events USING INDEX idx_tenant` |
| `composite_index` | 0.015 | 268.3× | `SEARCH events USING INDEX idx_comp` |
| `covering_index` | **0.009** | **447.2×** | `SEARCH events USING COVERING INDEX idx_covering` |

## Run & Test

```bash
python -m unittest discover -s tests -v
python src/bench.py
```

## License

MIT License — see [LICENSE](LICENSE).
