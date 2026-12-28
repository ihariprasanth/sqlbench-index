from __future__ import annotations

import random
import sqlite3
import tempfile
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Tuple


@dataclass(frozen=True)
class RowidComparisonResult:
    variant: str
    rows: int
    db_bytes: int
    point_lookup_avg_ms: float
    point_lookup_p95_ms: float
    range_scan_count: int
    range_scan_ms: float


def _seed_rows(n_rows: int, seed: int) -> List[Tuple[int, int, str, int, str]]:
    rng = random.Random(seed)
    statuses = ("ok", "warn", "error", "retry")
    return [
        (
            (i % 200) + 1,
            i,
            rng.choice(statuses),
            rng.randint(1, 365),
            "x" * 32,
        )
        for i in range(1, n_rows + 1)
    ]


def _run_variant(
    variant: str,
    ddl: str,
    n_rows: int,
    trials: int,
    seed: int,
) -> RowidComparisonResult:
    if n_rows <= 0 or trials <= 0:
        raise ValueError("n_rows and trials must be positive")

    rows = _seed_rows(n_rows, seed)
    lookup_keys = [((k % 200) + 1, k) for k in range(1, min(200, n_rows) + 1)]

    with tempfile.TemporaryDirectory(prefix="sqlbench_rowid_") as tmp:
        db_path = Path(tmp) / f"{variant}.sqlite"
        conn = sqlite3.connect(db_path)
        try:
            with conn:
                conn.execute(ddl)
                conn.executemany(
                    "INSERT INTO events_pk (tenant_id, event_id, status, created_day, payload) "
                    "VALUES (?, ?, ?, ?, ?)",
                    rows,
                )

            # Warmup point lookup
            for tenant_id, event_id in lookup_keys[:10]:
                conn.execute(
                    "SELECT status, created_day, payload FROM events_pk "
                    "WHERE tenant_id = ? AND event_id = ?",
                    (tenant_id, event_id),
                ).fetchone()

            latencies: List[float] = []
            for _ in range(trials):
                t0 = time.perf_counter()
                for tenant_id, event_id in lookup_keys:
                    conn.execute(
                        "SELECT status, created_day, payload FROM events_pk "
                        "WHERE tenant_id = ? AND event_id = ?",
                        (tenant_id, event_id),
                    ).fetchone()
                latencies.append((time.perf_counter() - t0) * 1000.0)

            latencies.sort()
            avg_ms = sum(latencies) / len(latencies)
            p95_ms = latencies[int(0.95 * (len(latencies) - 1))]

            t_range = time.perf_counter()
            range_count = conn.execute(
                "SELECT COUNT(*) FROM events_pk WHERE tenant_id = ? AND event_id BETWEEN ? AND ?",
                (1, 1, min(10_000, n_rows)),
            ).fetchone()[0]
            range_ms = (time.perf_counter() - t_range) * 1000.0

            pages = conn.execute("PRAGMA page_count").fetchone()[0]
            page_sz = conn.execute("PRAGMA page_size").fetchone()[0]
            db_bytes = int(pages * page_sz)
        finally:
            conn.close()

    return RowidComparisonResult(
        variant=variant,
        rows=n_rows,
        db_bytes=db_bytes,
        point_lookup_avg_ms=round(avg_ms, 4),
        point_lookup_p95_ms=round(p95_ms, 4),
        range_scan_count=int(range_count),
        range_scan_ms=round(range_ms, 4),
    )


def run_rowid_comparison(
    n_rows: int = 10_000,
    trials: int = 5,
    seed: int = 42,
) -> List[Dict[str, object]]:
    base_ddl = (
        "CREATE TABLE events_pk ("
        "tenant_id INTEGER NOT NULL, "
        "event_id INTEGER NOT NULL, "
        "status TEXT NOT NULL, "
        "created_day INTEGER NOT NULL, "
        "payload TEXT NOT NULL, "
        "PRIMARY KEY (tenant_id, event_id)"
        ")"
    )
    variants = [
        ("rowid_btree", base_ddl),
        ("without_rowid", f"{base_ddl} WITHOUT ROWID"),
    ]
    results = [_run_variant(name, ddl, n_rows=n_rows, trials=trials, seed=seed) for name, ddl in variants]
    return [
        {
            "variant": r.variant,
            "rows": r.rows,
            "db_bytes": r.db_bytes,
            "point_lookup_avg_ms": r.point_lookup_avg_ms,
            "point_lookup_p95_ms": r.point_lookup_p95_ms,
            "range_scan_count": r.range_scan_count,
            "range_scan_ms": r.range_scan_ms,
        }
        for r in results
    ]