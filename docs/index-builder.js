/* Zero-dependency custom index-order builder for sqlbench-index docs/ */
(function () {
  const mount = document.getElementById('indexBuilderMount');
  if (!mount) return;

  const DEFAULT_COLUMNS = [
    { name: 'tenant_id', role: 'equality', direction: 'ASC', enabled: true },
    { name: 'status', role: 'equality', direction: 'ASC', enabled: true },
    { name: 'created_day', role: 'range', direction: 'DESC', enabled: true },
    { name: 'id', role: 'tiebreaker', direction: 'DESC', enabled: false },
    { name: 'payload_bytes', role: 'payload', direction: 'ASC', enabled: false },
  ];

  let columns = DEFAULT_COLUMNS.map((c) => ({ ...c }));
  let partialError = false;

  function analyzeOrder(activeCols) {
    if (activeCols.length === 0) {
      return { level: 'warn', text: 'Select at least one column to generate a CREATE INDEX statement.' };
    }
    const firstRangeIdx = activeCols.findIndex((c) => c.role === 'range');
    if (firstRangeIdx !== -1) {
      const laterEq = activeCols.slice(firstRangeIdx + 1).some((c) => c.role === 'equality');
      if (laterEq) {
        return {
          level: 'bad',
          text: `Leftmost-prefix trap: "${activeCols[firstRangeIdx].name}" (range) appears before an equality column, limiting index pruning.`,
        };
      }
    }
    if (activeCols[0].role === 'payload' && !partialError) {
      return {
        level: 'warn',
        text: 'Leading with payload_bytes rarely helps equality/range filtering unless intentionally testing covering scans.',
      };
    }
    return {
      level: 'good',
      text: 'Order looks healthy: equality predicates precede range/sort columns.',
    };
  }

  function buildSql(activeCols) {
    if (activeCols.length === 0) return '-- Enable at least one column above';
    const keySql = activeCols
      .map((c) => (c.role === 'payload' ? c.name : `${c.name} ${c.direction}`))
      .join(', ');
    const whereSql = partialError ? " WHERE status = 'error'" : '';
    return `CREATE INDEX idx_custom_events ON events(${keySql})${whereSql};`;
  }

  function render() {
    const activeCols = columns.filter((c) => c.enabled);
    const sql = buildSql(activeCols);
    const diag = analyzeOrder(activeCols);

    mount.innerHTML = `
      <div class="builder-grid" style="display:grid;gap:12px">
        <div style="display:flex;flex-wrap:wrap;gap:8px;align-items:center;justify-content:space-between">
          <label style="display:inline-flex;align-items:center;gap:8px;font-family:var(--font-mono);font-size:.8rem;color:var(--soft);cursor:pointer">
            <input id="builderPartialToggle" type="checkbox" ${partialError ? 'checked' : ''} />
            Partial predicate: <code>WHERE status = 'error'</code>
          </label>
          <div style="display:flex;gap:8px">
            <button type="button" id="builderResetBtn" class="s-pill">Reset Default</button>
            <button type="button" id="builderCopyBtn" class="s-pill active">Copy SQL</button>
          </div>
        </div>

        <div style="display:grid;gap:8px">
          ${columns
            .map(
              (col, i) => `
            <div style="display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:8px;padding:9px 12px;border:1px solid var(--border);border-radius:10px;background:var(--surface-2)">
              <label style="display:inline-flex;align-items:center;gap:8px;font-family:var(--font-mono);font-size:.82rem;cursor:pointer">
                <input type="checkbox" data-idx="${i}" class="b-enable" ${col.enabled ? 'checked' : ''} />
                <strong>${col.name}</strong>
                <span style="color:var(--muted);font-size:.72rem">(${col.role})</span>
              </label>
              <div style="display:flex;gap:6px;align-items:center">
                ${
                  col.role !== 'payload'
                    ? `<button type="button" data-idx="${i}" class="s-pill b-dir">${col.direction}</button>`
                    : ''
                }
                <button type="button" data-idx="${i}" class="s-pill b-up" ${i === 0 ? 'disabled' : ''}>↑</button>
                <button type="button" data-idx="${i}" class="s-pill b-down" ${i === columns.length - 1 ? 'disabled' : ''}>↓</button>
              </div>
            </div>`
            )
            .join('')}
        </div>

        <div class="flow-row">
          <span class="flow-step ${diag.level === 'good' ? 'good' : diag.level === 'bad' ? 'bad' : ''}">${diag.text}</span>
        </div>

        <pre id="builderSqlOut" class="plan-pre">${sql}</pre>
      </div>
    `;

    mount.querySelector('#builderPartialToggle')?.addEventListener('change', (e) => {
      partialError = Boolean(e.target.checked);
      render();
    });

    mount.querySelector('#builderResetBtn')?.addEventListener('click', () => {
      columns = DEFAULT_COLUMNS.map((c) => ({ ...c }));
      partialError = false;
      render();
    });

    mount.querySelector('#builderCopyBtn')?.addEventListener('click', async (btnEv) => {
      const btn = btnEv.currentTarget;
      try {
        await navigator.clipboard.writeText(sql);
        btn.textContent = 'Copied!';
        setTimeout(() => {
          btn.textContent = 'Copy SQL';
        }, 1200);
      } catch {
        btn.textContent = 'Copy failed';
      }
    });

    mount.querySelectorAll('.b-enable').forEach((el) => {
      el.addEventListener('change', (e) => {
        const idx = Number(e.currentTarget.getAttribute('data-idx'));
        columns[idx].enabled = Boolean(e.target.checked);
        render();
      });
    });

    mount.querySelectorAll('.b-dir').forEach((el) => {
      el.addEventListener('click', (e) => {
        const idx = Number(e.currentTarget.getAttribute('data-idx'));
        columns[idx].direction = columns[idx].direction === 'ASC' ? 'DESC' : 'ASC';
        render();
      });
    });

    mount.querySelectorAll('.b-up').forEach((el) => {
      el.addEventListener('click', (e) => {
        const idx = Number(e.currentTarget.getAttribute('data-idx'));
        if (idx > 0) {
          [columns[idx - 1], columns[idx]] = [columns[idx], columns[idx - 1]];
          render();
        }
      });
    });

    mount.querySelectorAll('.b-down').forEach((el) => {
      el.addEventListener('click', (e) => {
        const idx = Number(e.currentTarget.getAttribute('data-idx'));
        if (idx < columns.length - 1) {
          [columns[idx + 1], columns[idx]] = [columns[idx], columns[idx + 1]];
          render();
        }
      });
    });
  }

  render();
})();