window.SQLBENCH_DATA = {
  "benchmark": [
    {
      "strategy": "full_table_scan",
      "description": "Baseline heap scan (no index)",
      "rows": 250000,
      "avg_ms": 28.976,
      "p50_ms": 28.526,
      "p95_ms": 34.8215,
      "speedup_vs_scan": 1.0,
      "db_size_mb": 5.035,
      "index_size_mb": 0.0,
      "build_ms": 0.0,
      "insert_10k_ms": 22.45,
      "plan": "SCAN events",
      "result": [
        130,
        290278
      ]
    },
    {
      "strategy": "wrong_order_composite",
      "description": "Anti-pattern: range column first breaks leftmost-prefix pruning",
      "rows": 250000,
      "avg_ms": 18.078,
      "p50_ms": 17.7722,
      "p95_ms": 22.3334,
      "speedup_vs_scan": 1.6,
      "db_size_mb": 9.324,
      "index_size_mb": 4.289,
      "build_ms": 471.5,
      "insert_10k_ms": 290.39,
      "plan": "SEARCH events USING INDEX idx_wrong (created_day>?)",
      "result": [
        130,
        290278
      ]
    },
    {
      "strategy": "single_col_index",
      "description": "Single-column B-tree on tenant_id",
      "rows": 250000,
      "avg_ms": 6.3195,
      "p50_ms": 6.2063,
      "p95_ms": 7.6931,
      "speedup_vs_scan": 4.6,
      "db_size_mb": 7.492,
      "index_size_mb": 2.457,
      "build_ms": 207.9,
      "insert_10k_ms": 92.71,
      "plan": "SEARCH events USING INDEX idx_tenant (tenant_id=?)",
      "result": [
        130,
        290278
      ]
    },
    {
      "strategy": "composite_index",
      "description": "Correct leftmost-prefix (equality, equality, range)",
      "rows": 250000,
      "avg_ms": 0.3252,
      "p50_ms": 0.3277,
      "p95_ms": 0.474,
      "speedup_vs_scan": 89.1,
      "db_size_mb": 9.324,
      "index_size_mb": 4.289,
      "build_ms": 455.1,
      "insert_10k_ms": 280.15,
      "plan": "SEARCH events USING INDEX idx_comp (tenant_id=? AND status=? AND created_day>?)",
      "result": [
        130,
        290278
      ]
    },
    {
      "strategy": "partial_index",
      "description": "Partial B-tree covering only status='error' (~25% of rows)",
      "rows": 250000,
      "avg_ms": 0.3048,
      "p50_ms": 0.2947,
      "p95_ms": 0.4385,
      "speedup_vs_scan": 95.1,
      "db_size_mb": 5.816,
      "index_size_mb": 0.781,
      "build_ms": 102.3,
      "insert_10k_ms": 41.85,
      "plan": "SEARCH events USING INDEX idx_partial (tenant_id=? AND created_day>?)",
      "result": [
        130,
        290278
      ]
    },
    {
      "strategy": "covering_index",
      "description": "Covering index eliminates table heap lookups",
      "rows": 250000,
      "avg_ms": 0.148,
      "p50_ms": 0.1374,
      "p95_ms": 0.1682,
      "speedup_vs_scan": 195.7,
      "db_size_mb": 10.047,
      "index_size_mb": 5.012,
      "build_ms": 459.8,
      "insert_10k_ms": 291.17,
      "plan": "SEARCH events USING COVERING INDEX idx_covering (tenant_id=? AND status=? AND created_day>?)",
      "result": [
        130,
        290278
      ]
    },
    {
      "strategy": "covering_partial_index",
      "description": "Partial + Covering: smallest footprint with zero heap lookups",
      "rows": 250000,
      "avg_ms": 0.2101,
      "p50_ms": 0.2008,
      "p95_ms": 0.2637,
      "speedup_vs_scan": 137.9,
      "db_size_mb": 6.004,
      "index_size_mb": 0.969,
      "build_ms": 120.2,
      "insert_10k_ms": 49.19,
      "plan": "SEARCH events USING COVERING INDEX idx_cov_part (tenant_id=? AND created_day>?)",
      "result": [
        130,
        290278
      ]
    }
  ],
  "scaling": [
    {
      "rows": "10000",
      "strategy": "full_table_scan",
      "avg_ms": "0.9011",
      "speedup_vs_scan": "1.0",
      "index_size_mb": "0.0"
    },
    {
      "rows": "10000",
      "strategy": "wrong_order_composite",
      "avg_ms": "0.5689",
      "speedup_vs_scan": "1.6",
      "index_size_mb": "0.168"
    },
    {
      "rows": "10000",
      "strategy": "single_col_index",
      "avg_ms": "0.1734",
      "speedup_vs_scan": "5.2",
      "index_size_mb": "0.094"
    },
    {
      "rows": "10000",
      "strategy": "composite_index",
      "avg_ms": "0.1277",
      "speedup_vs_scan": "7.1",
      "index_size_mb": "0.168"
    },
    {
      "rows": "10000",
      "strategy": "partial_index",
      "avg_ms": "0.1958",
      "speedup_vs_scan": "4.6",
      "index_size_mb": "0.035"
    },
    {
      "rows": "10000",
      "strategy": "covering_partial_index",
      "avg_ms": "0.2724",
      "speedup_vs_scan": "3.3",
      "index_size_mb": "0.043"
    },
    {
      "rows": "50000",
      "strategy": "full_table_scan",
      "avg_ms": "4.1118",
      "speedup_vs_scan": "1.0",
      "index_size_mb": "0.0"
    },
    {
      "rows": "50000",
      "strategy": "wrong_order_composite",
      "avg_ms": "2.5704",
      "speedup_vs_scan": "1.6",
      "index_size_mb": "0.84"
    },
    {
      "rows": "50000",
      "strategy": "single_col_index",
      "avg_ms": "0.2334",
      "speedup_vs_scan": "17.6",
      "index_size_mb": "0.469"
    },
    {
      "rows": "50000",
      "strategy": "composite_index",
      "avg_ms": "0.1445",
      "speedup_vs_scan": "28.5",
      "index_size_mb": "0.84"
    },
    {
      "rows": "50000",
      "strategy": "partial_index",
      "avg_ms": "0.1972",
      "speedup_vs_scan": "20.9",
      "index_size_mb": "0.152"
    },
    {
      "rows": "50000",
      "strategy": "covering_partial_index",
      "avg_ms": "0.2215",
      "speedup_vs_scan": "18.6",
      "index_size_mb": "0.188"
    },
    {
      "rows": "100000",
      "strategy": "full_table_scan",
      "avg_ms": "13.8819",
      "speedup_vs_scan": "1.0",
      "index_size_mb": "0.0"
    },
    {
      "rows": "100000",
      "strategy": "wrong_order_composite",
      "avg_ms": "5.1207",
      "speedup_vs_scan": "2.7",
      "index_size_mb": "1.703"
    },
    {
      "rows": "100000",
      "strategy": "single_col_index",
      "avg_ms": "0.421",
      "speedup_vs_scan": "33.0",
      "index_size_mb": "0.965"
    },
    {
      "rows": "100000",
      "strategy": "composite_index",
      "avg_ms": "0.1663",
      "speedup_vs_scan": "83.5",
      "index_size_mb": "1.703"
    },
    {
      "rows": "100000",
      "strategy": "partial_index",
      "avg_ms": "0.2194",
      "speedup_vs_scan": "63.3",
      "index_size_mb": "0.309"
    },
    {
      "rows": "100000",
      "strategy": "covering_partial_index",
      "avg_ms": "0.1845",
      "speedup_vs_scan": "75.2",
      "index_size_mb": "0.379"
    },
    {
      "rows": "250000",
      "strategy": "full_table_scan",
      "avg_ms": "29.2609",
      "speedup_vs_scan": "1.0",
      "index_size_mb": "0.0"
    },
    {
      "rows": "250000",
      "strategy": "wrong_order_composite",
      "avg_ms": "16.0086",
      "speedup_vs_scan": "1.8",
      "index_size_mb": "4.289"
    },
    {
      "rows": "250000",
      "strategy": "single_col_index",
      "avg_ms": "6.1484",
      "speedup_vs_scan": "4.8",
      "index_size_mb": "2.457"
    },
    {
      "rows": "250000",
      "strategy": "composite_index",
      "avg_ms": "0.2195",
      "speedup_vs_scan": "133.3",
      "index_size_mb": "4.289"
    },
    {
      "rows": "250000",
      "strategy": "partial_index",
      "avg_ms": "0.2628",
      "speedup_vs_scan": "111.3",
      "index_size_mb": "0.781"
    },
    {
      "rows": "250000",
      "strategy": "covering_partial_index",
      "avg_ms": "0.2591",
      "speedup_vs_scan": "112.9",
      "index_size_mb": "0.969"
    }
  ]
};
