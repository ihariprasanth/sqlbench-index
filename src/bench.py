"""Reproducible SQLite EXPLAIN QUERY PLAN & B-tree/composite/covering index benchmark."""

from __future__ import annotations

import json
import random
import sqlite3
import time
from typing import Dict, List


def run_benchmark(n_rows: int = 50_000, trials: int = 25, seed: int = 42) -> List[Dict[str, object]]:
    rng = random.Random(seed)
    conn = sqlite3.connect(":memory:")
    conn.execute("CREATE TABLE events (id INTEGER PRIMARY KEY, tenant_id INTEGER, status TEXT, created_day INTEGER, payload_bytes INTEGER)")
    statuses = ["ok", "warn", "error", "retry"]
    rows = [(i, rng.randint(1, 200), rng.choice(statuses), rng.randint(1, 365), rng.randint(100, 4096)) for i in range(1, n_rows + 1)]
    conn.executemany("INSERT INTO events VALUES (?,?,?,?,?)", rows)
    conn.commit()

    query = "SELECT COUNT(*), SUM(payload_bytes) FROM events WHERE tenant_id = ? AND status = ? AND created_day >= ?"
    params = (42, "error", 200)

    def measure(label: str) -> Dict[str, object]:
        plan = " | ".join(r[3] for r in conn.execute(f"EXPLAIN QUERY PLAN {query}", params).fetchall())
        t0 = time.perf_counter()
        result = None
        for _ in range(trials):
            result = conn.execute(query, params).fetchone()
        avg_ms = ((time.perf_counter() - t0) * 1000.0) / trials
        return {"strategy": label, "avg_ms": round(avg_ms, 3), "plan": plan, "result": list(result)}

    out = [measure("full_table_scan")]

    conn.execute("CREATE INDEX idx_tenant ON events(tenant_id)")
    out.append(measure("single_col_index"))

    conn.execute("DROP INDEX idx_tenant")
    conn.execute("CREATE INDEX idx_comp ON events(tenant_id, status, created_day)")
    out.append(measure("composite_index"))

    conn.execute("DROP INDEX idx_comp")
    conn.execute("CREATE INDEX idx_covering ON events(tenant_id, status, created_day, payload_bytes)")
    out.append(measure("covering_index"))

    conn.close()
    return out


if __name__ == "__main__":
    print(json.dumps(run_benchmark(), indent=2))
