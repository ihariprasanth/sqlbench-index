"""Reproducible SQLite EXPLAIN QUERY PLAN benchmark (v2.0):
Compares 7 indexing strategies (including the wrong-order leftmost-prefix anti-pattern
and partial covering indexes) across read latency, scaling curves (10k -> 250k rows),
disk size overhead, index build time, and batch INSERT write amplification.
"""

from __future__ import annotations

import argparse
import csv
import json
import random
import sqlite3
import tempfile
import time
from pathlib import Path
from typing import Dict, List, Optional, Tuple

QUERY = (
    "SELECT COUNT(*), SUM(payload_bytes) FROM events "
    "WHERE tenant_id = ? AND status = ? AND created_day >= ?"
)
PARAMS = (42, "error", 200)

# (label, index_ddl_or_None, description)
STRATEGIES: List[Tuple[str, Optional[str], str]] = [
    ("full_table_scan", None, "Baseline heap scan (no index)"),
    (
        "wrong_order_composite",
        "CREATE INDEX idx_wrong ON events(created_day, status, tenant_id)",
        "Anti-pattern: range column first breaks leftmost-prefix pruning",
    ),
    (
        "single_col_index",
        "CREATE INDEX idx_tenant ON events(tenant_id)",
        "Single-column B-tree on tenant_id",
    ),
    (
        "composite_index",
        "CREATE INDEX idx_comp ON events(tenant_id, status, created_day)",
        "Correct leftmost-prefix (equality, equality, range)",
    ),
    (
        "partial_index",
        "CREATE INDEX idx_partial ON events(tenant_id, created_day) WHERE status = 'error'",
        "Partial B-tree covering only status='error' (~25% of rows)",
    ),
    (
        "covering_index",
        "CREATE INDEX idx_covering ON events(tenant_id, status, created_day, payload_bytes)",
        "Covering index eliminates table heap lookups",
    ),
    (
        "covering_partial_index",
        "CREATE INDEX idx_cov_part ON events(tenant_id, created_day, payload_bytes) WHERE status = 'error'",
        "Partial + Covering: smallest footprint with zero heap lookups",
    ),
]


def _make_rows(start_id: int, count: int, seed: int) -> List[Tuple[int, int, str, int, int]]:
    rng = random.Random(seed)
    statuses = ("ok", "warn", "error", "retry")
    return [
        (start_id + i, rng.randint(1, 200), rng.choice(statuses), rng.randint(1, 365), rng.randint(100, 4096))
        for i in range(count)
    ]


def _db_size_bytes(conn: sqlite3.Connection) -> int:
    pages = conn.execute("PRAGMA page_count").fetchone()[0]
    page_sz = conn.execute("PRAGMA page_size").fetchone()[0]
    return int(pages * page_sz)


def run_benchmark(
    n_rows: int = 250_000,
    trials: int = 40,
    insert_batch: int = 10_000,
    seed: int = 42,
) -> List[Dict[str, object]]:
    base_rows = _make_rows(1, n_rows, seed)
    extra_rows = _make_rows(n_rows + 1, insert_batch, seed + 999)
    results: List[Dict[str, object]] = []
    baseline_ms: Optional[float] = None

    with tempfile.TemporaryDirectory(prefix="sqlbench_") as tmpdir:
        base_db = Path(tmpdir) / "base.sqlite"
        bc = sqlite3.connect(base_db)
        bc.execute(
            "CREATE TABLE events (id INTEGER PRIMARY KEY, tenant_id INTEGER, status TEXT, "
            "created_day INTEGER, payload_bytes INTEGER)"
        )
        bc.executemany("INSERT INTO events VALUES (?,?,?,?,?)", base_rows)
        bc.commit()
        base_bytes = _db_size_bytes(bc)
        bc.close()
        raw_base = base_db.read_bytes()

        for label, ddl, desc in STRATEGIES:
            db_path = Path(tmpdir) / f"{label}.sqlite"
            db_path.write_bytes(raw_base)
            conn = sqlite3.connect(db_path)

            build_ms = 0.0
            if ddl is not None:
                t0 = time.perf_counter()
                conn.execute(ddl)
                conn.commit()
                build_ms = (time.perf_counter() - t0) * 1000.0

            size_mb = _db_size_bytes(conn) / (1024.0 * 1024.0)
            idx_mb = max(0.0, (_db_size_bytes(conn) - base_bytes) / (1024.0 * 1024.0))
            plan = " | ".join(r[3] for r in conn.execute(f"EXPLAIN QUERY PLAN {QUERY}", PARAMS).fetchall())

            # Warmup + repeated read trials
            agg = conn.execute(QUERY, PARAMS).fetchone()
            latencies: List[float] = []
            for _ in range(trials):
                t0 = time.perf_counter()
                agg = conn.execute(QUERY, PARAMS).fetchone()
                latencies.append((time.perf_counter() - t0) * 1000.0)
            latencies.sort()
            avg_ms = sum(latencies) / len(latencies)
            p50_ms = latencies[len(latencies) // 2]
            p95_ms = latencies[int(0.95 * (len(latencies) - 1))]

            # Measure batch INSERT write overhead with index active
            t0 = time.perf_counter()
            conn.executemany("INSERT INTO events VALUES (?,?,?,?,?)", extra_rows)
            conn.commit()
            insert_ms = (time.perf_counter() - t0) * 1000.0
            conn.close()

            if baseline_ms is None:
                baseline_ms = avg_ms
            speedup = baseline_ms / max(0.0005, avg_ms)

            results.append({
                "strategy": label,
                "description": desc,
                "rows": n_rows,
                "avg_ms": round(avg_ms, 4),
                "p50_ms": round(p50_ms, 4),
                "p95_ms": round(p95_ms, 4),
                "speedup_vs_scan": round(speedup, 1),
                "db_size_mb": round(size_mb, 3),
                "index_size_mb": round(idx_mb, 3),
                "build_ms": round(build_ms, 1),
                "insert_10k_ms": round(insert_ms, 2),
                "plan": plan,
                "result": list(agg),
            })
    return results


def run_scaling_sweep(sizes: Tuple[int, ...] = (10_000, 50_000, 100_000, 250_000), seed: int = 42) -> List[Dict[str, object]]:
    picks = {
        "full_table_scan",
        "wrong_order_composite",
        "single_col_index",
        "composite_index",
        "partial_index",
        "covering_partial_index",
    }
    rows: List[Dict[str, object]] = []
    for n in sizes:
        res = run_benchmark(n_rows=n, trials=20, insert_batch=2_000, seed=seed)
        for r in res:
            if r["strategy"] in picks:
                rows.append({
                    "rows": n,
                    "strategy": r["strategy"],
                    "avg_ms": r["avg_ms"],
                    "speedup_vs_scan": r["speedup_vs_scan"],
                    "index_size_mb": r["index_size_mb"],
                })
    return rows


def main() -> None:
    parser = argparse.ArgumentParser(description="sqlbench-index v2.0 SQLite index benchmark")
    parser.add_argument("--rows", type=int, default=250_000)
    parser.add_argument("--trials", type=int, default=40)
    parser.add_argument("--out-dir", type=Path, default=Path(__file__).resolve().parents[1] / "results")
    args = parser.parse_args()

    args.out_dir.mkdir(parents=True, exist_ok=True)
    main_res = run_benchmark(n_rows=args.rows, trials=args.trials)
    scale_res = run_scaling_sweep(sizes=(10_000, 50_000, 100_000, args.rows))

    (args.out_dir / "benchmark_results.json").write_text(json.dumps(main_res, indent=2) + "\n", encoding="utf-8")
    with (args.out_dir / "benchmark_results.csv").open("w", newline="", encoding="utf-8") as f:
        keys = [k for k in main_res[0].keys() if k != "result"]
        w = csv.DictWriter(f, fieldnames=keys)
        w.writeheader()
        for r in main_res:
            w.writerow({k: r[k] for k in keys})

    with (args.out_dir / "scaling_sweep.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(scale_res[0].keys()))
        w.writeheader()
        w.writerows(scale_res)

    print(f"Completed {args.rows:,}-row benchmark ({len(main_res)} strategies) + scaling sweep ({len(scale_res)} points).")
    for r in main_res:
        print(
            f"  {r['strategy']:24} avg={r['avg_ms']:7.4f}ms ({r['speedup_vs_scan']:6.1f}x) "
            f"idx={r['index_size_mb']:5.2f}MB ins10k={r['insert_10k_ms']:6.1f}ms | {r['plan']}"
        )


if __name__ == "__main__":
    main()
