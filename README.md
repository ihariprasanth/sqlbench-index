# sqlbench-index

Reproducible **Database / SQL Engineering** benchmark comparing **full table scans**, **single-column**, **composite**, and **covering B-tree indexes** in SQLite using `EXPLAIN QUERY PLAN` and wall-clock latency measurements.

## Run & Test

```bash
python -m unittest discover -s tests -v
python src/bench.py
```

## License

MIT License — see [LICENSE](LICENSE).
