/* Interactive SQLite Query Plan & B-Tree Path Explorer */
(function () {
  const data = window.SQLBENCH_DATA;
  const stratButtons = document.getElementById('stratButtons');
  const inspectorCard = document.getElementById('inspectorCard');
  const tableWrap = document.getElementById('benchTableWrap');

  const META = {
    full_table_scan: {
      title: 'Full Table Scan',
      ddl: '-- No index created',
      warn: true,
      steps: [['Heap Table (250k rows)', 'bad'], ['Scan every row', 'bad'], ['Filter WHERE clause', 'bad'], ['Aggregate COUNT/SUM', '']],
    },
    wrong_order_composite: {
      title: 'Wrong-Order Composite (Anti-Pattern)',
      ddl: 'CREATE INDEX idx_wrong ON events(created_day, status, tenant_id);',
      warn: true,
      steps: [['B-Tree Seek: created_day >= 200', 'bad'], ['Scans ~45% of index!', 'bad'], ['Heap Lookup per match', 'bad'], ['Aggregate COUNT/SUM', '']],
    },
    single_col_index: {
      title: 'Single-Column B-Tree',
      ddl: 'CREATE INDEX idx_tenant ON events(tenant_id);',
      warn: false,
      steps: [['B-Tree Seek: tenant_id = 42', 'good'], ['~1,250 matching rowids', ''], ['Heap Lookup for status/day/bytes', 'bad'], ['Aggregate COUNT/SUM', '']],
    },
    composite_index: {
      title: 'Composite Leftmost-Prefix',
      ddl: 'CREATE INDEX idx_comp ON events(tenant_id, status, created_day);',
      warn: false,
      steps: [['B-Tree Seek: (42, "error", >=200)', 'good'], ['~140 exact rowids', 'good'], ['Heap Lookup for payload_bytes', ''], ['Aggregate COUNT/SUM', '']],
    },
    partial_index: {
      title: 'Partial Index (Filtered)',
      ddl: "CREATE INDEX idx_partial ON events(tenant_id, created_day) WHERE status = 'error';",
      warn: false,
      steps: [['Tiny Index (~25% of rows)', 'good'], ['B-Tree Seek: (42, >=200)', 'good'], ['Heap Lookup for payload_bytes', ''], ['Low INSERT overhead!', 'good']],
    },
    covering_index: {
      title: 'Covering Index (Index-Only Scan)',
      ddl: 'CREATE INDEX idx_covering ON events(tenant_id, status, created_day, payload_bytes);',
      warn: false,
      steps: [['B-Tree Seek: (42, "error", >=200)', 'good'], ['payload_bytes inside leaf!', 'good'], ['0 Heap Table Lookups', 'good'], ['Aggregate COUNT/SUM', 'good']],
    },
    covering_partial_index: {
      title: 'Partial + Covering Index (Best Overall)',
      ddl: "CREATE INDEX idx_cov_part ON events(tenant_id, created_day, payload_bytes) WHERE status = 'error';",
      warn: false,
      steps: [['Tiny Index (~25% rows)', 'good'], ['B-Tree Seek: (42, >=200)', 'good'], ['0 Heap Table Lookups', 'good'], ['5× Smaller + Fast Writes!', 'good']],
    },
  };

  if (data && data.benchmark && stratButtons && inspectorCard) {
    let activeKey = 'covering_partial_index';

    const renderInspector = () => {
      const row = data.benchmark.find((r) => r.strategy === activeKey) || data.benchmark[0];
      const m = META[row.strategy] || { title: row.strategy, ddl: '', warn: false, steps: [] };
      const flowHtml = m.steps
        .map(([lbl, cls], idx) => `${idx > 0 ? '<span class="flow-arrow">→</span>' : ''}<span class="flow-step ${cls}">${lbl}</span>`)
        .join('');

      inspectorCard.innerHTML = `
        <div class="ins-top">
          <h3>${m.title}</h3>
          <span class="ins-badge${m.warn ? ' warn' : ''}">${row.speedup_vs_scan}× vs Full Scan</span>
        </div>
        <p style="margin:0;color:var(--soft);font-size:.9rem">${row.description}</p>
        <div class="ins-kpis">
          <div class="ikpi"><span>Avg Latency</span><strong>${Number(row.avg_ms).toFixed(4)} ms</strong></div>
          <div class="ikpi"><span>p95 Latency</span><strong>${Number(row.p95_ms).toFixed(4)} ms</strong></div>
          <div class="ikpi"><span>Index Size</span><strong>+${Number(row.index_size_mb).toFixed(2)} MB</strong></div>
          <div class="ikpi"><span>10k INSERT</span><strong>${Number(row.insert_10k_ms).toFixed(1)} ms</strong></div>
          <div class="ikpi"><span>Build Time</span><strong>${Number(row.build_ms).toFixed(1)} ms</strong></div>
        </div>
        <div class="flow-row">${flowHtml}</div>
        <pre class="plan-pre">DDL : ${m.ddl}\nPLAN: ${row.plan}</pre>
      `;
    };

    const renderPills = () => {
      stratButtons.innerHTML = data.benchmark
        .map((r) => `<button type="button" class="s-pill${r.strategy === activeKey ? ' active' : ''}" data-key="${r.strategy}">${r.strategy}</button>`)
        .join('');
      stratButtons.querySelectorAll('button').forEach((b) => {
        b.addEventListener('click', () => {
          activeKey = b.getAttribute('data-key');
          renderPills();
          renderInspector();
        });
      });
    };

    renderPills();
    renderInspector();

    tableWrap.innerHTML = `<table>
      <thead><tr><th>Strategy</th><th>Avg (ms)</th><th>p95 (ms)</th><th>Speedup</th><th>Index MB</th><th>10k INSERT (ms)</th><th>EXPLAIN QUERY PLAN</th></tr></thead>
      <tbody>${data.benchmark.map((r) => `
        <tr class="${r.strategy === 'covering_partial_index' ? 'highlight' : ''}">
          <td>${r.strategy}</td>
          <td>${Number(r.avg_ms).toFixed(4)}</td>
          <td>${Number(r.p95_ms).toFixed(4)}</td>
          <td>${r.speedup_vs_scan}×</td>
          <td>+${Number(r.index_size_mb).toFixed(2)}</td>
          <td>${Number(r.insert_10k_ms).toFixed(1)}</td>
          <td>${r.plan}</td>
        </tr>`).join('')}</tbody>
    </table>`;
  }

  // Chart tabs
  const img = document.getElementById('activeChartImg');
  const capEl = document.getElementById('activeChartCaption');
  document.querySelectorAll('.tab[data-chart]').forEach((btn) => {
    btn.addEventListener('click', () => {
      document.querySelectorAll('.tab[data-chart]').forEach((b) => b.classList.remove('active'));
      btn.classList.add('active');
      img.src = `./charts/${btn.getAttribute('data-chart')}`;
      capEl.textContent = btn.getAttribute('data-caption');
    });
  });
})();
