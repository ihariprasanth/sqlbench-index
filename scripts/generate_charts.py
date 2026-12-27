"""Zero-dependency SVG chart generator + docs/data.js exporter for sqlbench-index v2.0."""

from __future__ import annotations

import csv
import json
import math
from html import escape
from pathlib import Path
from typing import Dict, List

ROOT = Path(__file__).resolve().parents[1]
RES_DIR = ROOT / "results"
OUT_CHARTS = ROOT / "docs" / "charts"
OUT_DATA_JS = ROOT / "docs" / "data.js"

STRAT_COLORS = {
    "full_table_scan": "#71717a",
    "wrong_order_composite": "#fb7185",
    "single_col_index": "#f59e0b",
    "composite_index": "#38bdf8",
    "partial_index": "#a78bfa",
    "covering_index": "#2dd4bf",
    "covering_partial_index": "#10b981",
}
STRAT_LABELS = {
    "full_table_scan": "Full Scan",
    "wrong_order_composite": "Wrong Order (day,status,tenant)",
    "single_col_index": "Single Col (tenant)",
    "composite_index": "Composite (tenant,status,day)",
    "partial_index": "Partial (WHERE error)",
    "covering_index": "Covering (+payload)",
    "covering_partial_index": "Partial + Covering",
}


def shell(w: int, h: int, title: str, subtitle: str, body: str) -> str:
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" '
        f'style="background:#08100d;font-family:Inter,system-ui,-apple-system,Segoe UI,sans-serif;border-radius:12px">\n'
        f'  <rect x="0.5" y="0.5" width="{w-1}" height="{h-1}" rx="12" fill="#08100d" stroke="#1b3027"/>\n'
        f'  <text x="30" y="34" fill="#ecfdf5" font-size="16" font-weight="700">{escape(title)}</text>\n'
        f'  <text x="30" y="53" fill="#94a398" font-size="11.5">{escape(subtitle)}</text>\n'
        f'{body}\n'
        f'</svg>\n'
    )


def render_latency_bars(rows: List[Dict[str, object]]) -> str:
    w, h = 840, 390
    pad_l, pad_r, pad_t, pad_b = 225, 92, 74, 38
    pw, ph = w - pad_l - pad_r, h - pad_t - pad_b
    lo_log, hi_log = -2.5, math.log10(max(float(r["avg_ms"]) for r in rows) * 1.4)

    def xp(val: float) -> float:
        lv = max(lo_log, math.log10(max(0.003, val)))
        return ((lv - lo_log) / (hi_log - lo_log)) * pw

    parts: List[str] = []
    for tick in [0.01, 0.1, 1.0, 10.0, 100.0]:
        if math.log10(tick) <= hi_log:
            xx = pad_l + xp(tick)
            parts.append(f'  <line x1="{xx:.1f}" y1="{pad_t}" x2="{xx:.1f}" y2="{pad_t+ph}" stroke="#172821" stroke-dasharray="3,4"/>')
            parts.append(f'  <text x="{xx:.1f}" y="{pad_t+ph+18}" fill="#94a398" font-size="10" text-anchor="middle">{tick:g} ms</text>')

    row_h = ph / len(rows)
    for i, r in enumerate(rows):
        st = str(r["strategy"])
        ms = float(r["avg_ms"])
        spd = float(r["speedup_vs_scan"])
        bw = max(6.0, xp(ms))
        yy = pad_t + i * row_h + 7
        bh = row_h - 14
        col = STRAT_COLORS[st]
        parts.append(f'  <text x="{pad_l-12}" y="{yy+bh/2+4:.1f}" fill="#e2f1eb" font-size="11.2" font-weight="{"700" if "covering_partial" in st else "500"}" text-anchor="end">{escape(STRAT_LABELS[st])}</text>')
        parts.append(f'  <rect x="{pad_l}" y="{yy:.1f}" width="{bw:.1f}" height="{bh:.1f}" fill="{col}" rx="5"/>')
        parts.append(f'  <text x="{pad_l+bw+8:.1f}" y="{yy+bh/2+4:.1f}" fill="#d1fae5" font-size="10.5" font-weight="600">{ms:.4f} ms ({spd:.0f}×)</text>')

    return shell(w, h, "Query Latency by Index Strategy (Log Scale)", f"{int(rows[0]['rows']):,} SQLite rows · 40 trials · WHERE tenant_id=42 AND status='error' AND created_day>=200", "\n".join(parts))


def render_scaling_svg(scale_rows: List[Dict[str, str]]) -> str:
    w, h = 840, 390
    pad_l, pad_r, pad_t, pad_b = 68, 200, 82, 54
    pw, ph = w - pad_l - pad_r, h - pad_t - pad_b
    sizes = sorted({int(r["rows"]) for r in scale_rows})
    by_s: Dict[str, List[Dict[str, str]]] = {}
    for r in scale_rows:
        by_s.setdefault(r["strategy"], []).append(r)

    lo_log, hi_log = -2.3, math.log10(max(float(r["avg_ms"]) for r in scale_rows) * 1.4)

    def xp(n: int) -> float:
        idx = sizes.index(n)
        return pad_l + (idx / max(1, len(sizes) - 1)) * pw

    def yp(val: float) -> float:
        lv = max(lo_log, math.log10(max(0.004, val)))
        return pad_t + ph - ((lv - lo_log) / (hi_log - lo_log)) * ph

    parts: List[str] = []
    for tick in [0.01, 0.1, 1.0, 10.0, 100.0]:
        if math.log10(tick) <= hi_log:
            yy = yp(tick)
            parts.append(f'  <line x1="{pad_l}" y1="{yy:.1f}" x2="{pad_l+pw}" y2="{yy:.1f}" stroke="#172821" stroke-dasharray="3,4"/>')
            parts.append(f'  <text x="{pad_l-10}" y="{yy+4:.1f}" fill="#94a398" font-size="10.5" text-anchor="end">{tick:g} ms</text>')
    for n in sizes:
        xx = xp(n)
        parts.append(f'  <text x="{xx:.1f}" y="{pad_t+ph+20}" fill="#d1fae5" font-size="11" text-anchor="middle">{n//1000}k</text>')

    lx, ly = pad_l + pw + 18, pad_t + 16
    order = ["full_table_scan", "wrong_order_composite", "single_col_index", "composite_index", "partial_index", "covering_partial_index"]
    for idx, st in enumerate(order):
        pts = sorted(by_s.get(st, []), key=lambda r: int(r["rows"]))
        if not pts:
            continue
        col = STRAT_COLORS[st]
        coords = " ".join(f"{xp(int(p['rows'])):.1f},{yp(float(p['avg_ms'])):.1f}" for p in pts)
        parts.append(f'  <polyline fill="none" stroke="{col}" stroke-width="{"2.8" if "partial" in st or "wrong" in st else "2.0"}" points="{coords}"/>')
        for p in pts:
            parts.append(f'  <circle cx="{xp(int(p["rows"])):.1f}" cy="{yp(float(p["avg_ms"])):.1f}" r="3.4" fill="{col}"/>')
        yr = ly + idx * 26
        parts.append(f'  <line x1="{lx}" y1="{yr}" x2="{lx+16}" y2="{yr}" stroke="{col}" stroke-width="2.5"/>')
        parts.append(f'  <text x="{lx+22}" y="{yr+4}" fill="#e2f1eb" font-size="10.4">{escape(STRAT_LABELS[st])}</text>')

    parts.append(f'  <text x="{pad_l+pw/2:.1f}" y="{h-16}" fill="#94a398" font-size="11.5" text-anchor="middle">Table Size (rows)</text>')
    parts.append(f'  <text x="18" y="{pad_t+ph/2:.1f}" fill="#94a398" font-size="11.5" text-anchor="middle" transform="rotate(-90 18 {pad_t+ph/2:.1f})">Avg Query Latency (ms, log scale)</text>')
    return shell(w, h, "Scaling Curve: 10k → 250k Rows (Log Latency)", "Wrong-order composite indexes scale almost as poorly as full scans", "\n".join(parts))


def render_tradeoff_svg(rows: List[Dict[str, object]]) -> str:
    w, h = 840, 380
    pad_l, pad_r, pad_t, pad_b = 70, 34, 86, 56
    pw, ph = w - pad_l - pad_r, h - pad_t - pad_b
    max_ins = max(float(r["insert_10k_ms"]) for r in rows) * 1.18

    parts: List[str] = []
    for i in range(6):
        yv = max_ins * (i / 5.0)
        yy = pad_t + ph - (yv / max_ins) * ph
        parts.append(f'  <line x1="{pad_l}" y1="{yy:.1f}" x2="{pad_l+pw}" y2="{yy:.1f}" stroke="#172821" stroke-dasharray="3,4"/>')
        parts.append(f'  <text x="{pad_l-10}" y="{yy+4:.1f}" fill="#94a398" font-size="10.5" text-anchor="end">{yv:.0f} ms</text>')

    gw = pw / len(rows)
    for i, r in enumerate(rows):
        st = str(r["strategy"])
        ins = float(r["insert_10k_ms"])
        imb = float(r["index_size_mb"])
        bh = (ins / max_ins) * ph
        bx = pad_l + i * gw + 14
        bw = gw - 28
        col = STRAT_COLORS[st]
        parts.append(f'  <rect x="{bx:.1f}" y="{pad_t+ph-bh:.1f}" width="{bw:.1f}" height="{bh:.1f}" fill="{col}" rx="5"/>')
        parts.append(f'  <text x="{bx+bw/2:.1f}" y="{pad_t+ph-bh-6:.1f}" fill="#ecfdf5" font-size="9.8" font-weight="600" text-anchor="middle">{ins:.1f} ms</text>')
        short = STRAT_LABELS[st].split(" (")[0]
        parts.append(f'  <text x="{bx+bw/2:.1f}" y="{pad_t+ph+18}" fill="#d1fae5" font-size="9.8" text-anchor="middle">{escape(short)}</text>')
        parts.append(f'  <text x="{bx+bw/2:.1f}" y="{pad_t+ph+33}" fill="#6ee7b7" font-size="9" text-anchor="middle">+{imb:.2f} MB</text>')

    parts.append(f'  <text x="{pad_l+pw/2:.1f}" y="{h-12}" fill="#94a398" font-size="11" text-anchor="middle">Index Strategy (annotated with extra disk footprint on {int(rows[0]["rows"]):,} rows)</text>')
    parts.append(f'  <text x="18" y="{pad_t+ph/2:.1f}" fill="#94a398" font-size="11.5" text-anchor="middle" transform="rotate(-90 18 {pad_t+ph/2:.1f})">10k Batch INSERT Time (ms)</text>')
    return shell(w, h, "Write Overhead & Disk Footprint Trade-off", "Batch inserting 10,000 rows while index is maintained (file-backed SQLite)", "\n".join(parts))


def main() -> None:
    OUT_CHARTS.mkdir(parents=True, exist_ok=True)
    main_res = json.loads((RES_DIR / "benchmark_results.json").read_text(encoding="utf-8"))
    with (RES_DIR / "scaling_sweep.csv").open(encoding="utf-8", newline="") as f:
        scale_rows = list(csv.DictReader(f))

    (OUT_CHARTS / "latency_speedup.svg").write_text(render_latency_bars(main_res), encoding="utf-8")
    (OUT_CHARTS / "scaling_curve.svg").write_text(render_scaling_svg(scale_rows), encoding="utf-8")
    (OUT_CHARTS / "read_vs_write_tradeoff.svg").write_text(render_tradeoff_svg(main_res), encoding="utf-8")

    payload = {"benchmark": main_res, "scaling": scale_rows}
    OUT_DATA_JS.write_text("window.SQLBENCH_DATA = " + json.dumps(payload, indent=2) + ";\n", encoding="utf-8")
    print("Generated 3 SVG charts + docs/data.js successfully.")


if __name__ == "__main__":
    main()
