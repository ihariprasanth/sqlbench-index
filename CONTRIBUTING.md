# Contributing to sqlbench-index

Thank you for your interest in contributing! This project is **open to collaborators and contributors** — whether you want to fix a bug, add a benchmark or algorithm, sharpen documentation, or improve the interactive visualizer.

## How to Join

1. Browse open issues or pick an idea from the list below.
2. Comment on an issue (or open a new one with the **Feature or Research Idea** template) so we can coordinate and avoid duplicate work.
3. Fork the repository, create a focused branch (`feat/short-name` or `fix/short-name`), and open a Pull Request.

## Local Setup

```bash
python3 --version  # Python 3.10+ stdlib sqlite3 only (no pip dependencies required)
```

## Verify Before Opening a PR

```bash
python3 -m unittest discover -s tests -v
python3 src/bench.py --rows 50000 --trials 10 --out-dir /tmp/sqlbench_test
python3 scripts/generate_charts.py
```

## Open Ideas & Good First Issues

- Add `JOIN` and `ORDER BY ... LIMIT` query suites comparing index-backed vs. temp B-tree sorting.
- Add PostgreSQL or DuckDB optional benchmark backends alongside SQLite.
- Add an `UPDATE` / `DELETE` write-overhead sweep in addition to batch `INSERT`.
- Add a custom index-column-order drag/select builder inside the `docs/` Query Plan Lab.
- Compare `WITHOUT ROWID` tables against standard rowid B-tree tables on composite primary keys.

## PR Guidelines

- Keep changes focused and small; one feature or fix per PR.
- Include deterministic tests and verify CI passes.
- Never fabricate metrics or benchmark results — include the exact command and environment used for any reported numbers.
- Do not commit secrets, API keys, `.env` files, or build artifacts.
- By contributing, you agree that your contributions will be licensed under the repository's MIT License.
