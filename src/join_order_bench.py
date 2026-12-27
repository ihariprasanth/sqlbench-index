from __future__ import annotations

import random
import sqlite3
import time
from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple


@dataclass(frozen=True)
class JoinOrderResult:
    name: str
    sql: str
    plan: str
    uses_temp_btree: bool
    avg_ms: float
    p95_ms: float
    row_count: int


JOIN_ORDER_QUERY = """
    SELECT e.id, t.tier, e.created_day, e.payload_bytes
    FROM events e
    JOIN tenants t ON t.id = e.tenant_id
    WHERE e.status = ?
    ORDER BY e.created_day DESC, e.id DESC
    LIMIT 50
"""


def seed_join_schema(
    conn: sqlite3.Connection,
    n_rows: int = 10_000,
    n_tenants: int = 200,
    seed: int = 42,
) -> None:
    if n_rows <= 0 or n_tenants <= 0:
        raise ValueError("n_rows and n_tenants must be positive")

    rng = random.Random(seed)
    statuses = ("ok", "warn", "error", "retry")
    tiers = ("free", "pro", "enterprise")

    tenants = [(tid, tiers[tid % len(tiers)]) for tid in range(1, n_tenants + 1)]
    events = [
        (
            i,
            rng.randint(1, n_tenants),
            rng.choice(statuses),
            rng.randint(1, 365),
            rng.randint(100, 4096),
        )
        for i in range(1, n_rows + 1)
    ]

    with conn:
        conn.execute("CREATE TABLE IF NOT EXISTS tenants (id INTEGER PRIMARY KEY, tier TEXT NOT NULL)")
        conn.execute(
            "CREATE TABLE IF NOT EXISTS events ("
            "id INTEGER PRIMARY KEY, tenant_id INTEGER, status TEXT, "
            "created_day INTEGER, payload_bytes INTEGER, "
            "FOREIGN KEY (tenant_id) REFERENCES tenants(id))"
        )
        conn.executemany("INSERT OR REPLACE INTO tenants VALUES (?, ?)", tenants)
        conn.executemany("INSERT OR REPLACE INTO events VALUES (?, ?, ?, ?, ?)", events)


def _measure_query(
    conn: sqlite3.Connection,
    name: str,
    sql: str,
    params: Tuple[object, ...],
    trials: int,
) -> JoinOrderResult:
    if trials <= 0:
        raise ValueError("trials must be positive")

    plan_rows = conn.execute(f"EXPLAIN QUERY PLAN {sql}", params).fetchall()
    plan = " | ".join(str(r[-1]) for r in plan_rows)
    uses_temp_btree = "TEMP B-TREE" in plan.upper()

    # Warmup
    sample = conn.execute(sql, params).fetchall()

    latencies: List[float] = []
    for _ in range(trials):
        t0 = time.perf_counter()
        sample = conn.execute(sql, params).fetchall()
        latencies.append((time.perf_counter() - t0) * 1000.0)

    latencies.sort()
    avg_ms = sum(latencies) / len(latencies)
    p95_ms = latencies[int(0.95 * (len(latencies) - 1))]

    return JoinOrderResult(
        name=name,
        sql=" ".join(sql.split()),
        plan=plan,
        uses_temp_btree=uses_temp_btree,
        avg_ms=round(avg_ms, 4),
        p95_ms=round(p95_ms, 4),
        row_count=len(sample),
    )


def run_join_order_benchmark(
    n_rows: int = 10_000,
    trials: int = 10,
    seed: int = 42,
    index_ddl: Optional[str] = (
        "CREATE INDEX idx_events_status_day_id ON events(status, created_day DESC, id DESC)"
    ),
) -> List[Dict[str, object]]:
    conn = sqlite3.connect(":memory:")
    try:
        seed_join_schema(conn, n_rows=n_rows, seed=seed)
        params: Tuple[object, ...] = ("error",)

        baseline = _measure_query(conn, "unindexed_join_order_limit", JOIN_ORDER_QUERY, params, trials)
        results = [baseline]

        if index_ddl is not None:
            with conn:
                conn.execute(index_ddl)
            indexed = _measure_query(conn, "indexed_join_order_limit", JOIN_ORDER_QUERY, params, trials)
            results.append(indexed)

        return [
            {
                "name": r.name,
                "sql": r.sql,
                "plan": r.plan,
                "uses_temp_btree": r.uses_temp_btree,
                "avg_ms": r.avg_ms,
                "p95_ms": r.p95_ms,
                "row_count": r.row_count,
            }
            for r in results
        ]
    finally:
        conn.close()