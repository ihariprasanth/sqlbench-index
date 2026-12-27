from __future__ import annotations

import sqlite3
import tempfile
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Sequence


@dataclass(frozen=True)
class WriteSweepResult:
    strategy: str
    rows: int
    batch_size: int
    update_ms: float
    delete_ms: float
    final_count: int


def _build_db(db_path: Path, rows: int, index_ddls: Sequence[str]) -> sqlite3.Connection:
    conn = sqlite3.connect(db_path)
    conn.execute(
        """
        CREATE TABLE events (
            id INTEGER PRIMARY KEY,
            tenant_id INTEGER NOT NULL,
            status TEXT NOT NULL,
            created_day INTEGER NOT NULL,
            payload TEXT NOT NULL
        )
        """
    )
    seed_rows = [
        (i, (i % 200) + 1, "open" if i % 5 == 0 else "closed", (i % 365) + 1, "x" * 32)
        for i in range(1, rows + 1)
    ]
    with conn:
        conn.executemany(
            "INSERT INTO events (id, tenant_id, status, created_day, payload) VALUES (?, ?, ?, ?, ?)",
            seed_rows,
        )
        for ddl in index_ddls:
            conn.execute(ddl)
    return conn


def run_write_sweep(
    strategy: str,
    index_ddls: Sequence[str] = (),
    rows: int = 10_000,
    batch_size: int = 1_000,
) -> WriteSweepResult:
    if rows <= 0 or batch_size <= 0:
        raise ValueError("rows and batch_size must be positive")

    target_ids = [(i,) for i in range(1, min(batch_size, rows) + 1)]

    with tempfile.TemporaryDirectory(prefix="sqlbench_sweep_") as tmp:
        conn = _build_db(Path(tmp) / "sweep.sqlite", rows, index_ddls)
        try:
            t0 = time.perf_counter()
            with conn:
                conn.executemany(
                    "UPDATE events SET status = 'archived', created_day = created_day + 1 WHERE id = ?",
                    target_ids,
                )
            update_ms = (time.perf_counter() - t0) * 1000.0

            t1 = time.perf_counter()
            with conn:
                conn.executemany("DELETE FROM events WHERE id = ?", target_ids)
            delete_ms = (time.perf_counter() - t1) * 1000.0

            final_count = conn.execute("SELECT COUNT(*) FROM events").fetchone()[0]
        finally:
            conn.close()

    return WriteSweepResult(
        strategy=strategy,
        rows=rows,
        batch_size=len(target_ids),
        update_ms=round(update_ms, 4),
        delete_ms=round(delete_ms, 4),
        final_count=int(final_count),
    )


def run_write_sweep_suite(
    rows: int = 10_000,
    batch_size: int = 1_000,
) -> List[Dict[str, object]]:
    configs = [
        ("no_index", ()),
        ("composite_index", ("CREATE INDEX idx_sweep_comp ON events(tenant_id, status, created_day)",)),
        (
            "partial_index",
            ("CREATE INDEX idx_sweep_part ON events(tenant_id, created_day) WHERE status = 'open'",),
        ),
    ]
    results = [
        run_write_sweep(name, ddls, rows=rows, batch_size=batch_size)
        for name, ddls in configs
    ]
    return [
        {
            "strategy": r.strategy,
            "rows": r.rows,
            "batch_size": r.batch_size,
            "update_ms": r.update_ms,
            "delete_ms": r.delete_ms,
            "final_count": r.final_count,
        }
        for r in results
    ]