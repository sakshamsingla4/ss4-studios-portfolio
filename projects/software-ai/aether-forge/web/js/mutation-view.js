/**
 * mutation-view.js — Mutation Lab Module (Panel 3)
 *
 * Renders:
 *  - Per-agent evolution timelines (iteration 1 → 2 → 3 …)
 *  - Each iteration: original prompt, failure reason, mutated prompt diff
 *  - Color coded: failed = red, passed = green
 *  - Collapsible per-agent sections
 */

'use strict';

class MutationView {
  constructor() {
    /** Map<agentId, { name, iterations: MutationIteration[] }> */
    this._agents = new Map();

    this._root      = null;
    this._container = null;
    this._filterEl  = null;
    this._filter    = 'all'; // all | passed | failed
  }

  /* ── Mount ─────────────────────────────────────────── */
  mount(rootEl) {
    this._root = rootEl;
    this._renderShell();
    this._bindEvents();
    this._loadInitialLog();
  }

  /* ── Initial Log Fetch ──────────────────────────────── */
  async _loadInitialLog() {
    try {
      const logs = await eel.get_mutation_log()();
      if (Array.isArray(logs) && logs.length > 0) {
        logs.forEach(evt => this._onMutationLog(evt));
      }
    } catch (err) {
      console.warn('MutationView: get_mutation_log error', err);
    }
  }

  /* ── Shell DOM ─────────────────────────────────────── */
  _renderShell() {
    this._root.innerHTML = `
      <div class="panel glass" style="margin-bottom:16px">
        <div class="flex-row">
          <h2 class="panel-title" style="margin-bottom:0;border:none;padding:0;flex:1">
            🔬 Mutation Lab
          </h2>
          <div class="flex-row">
            <span class="text-sm text-muted">Filter:</span>
            <select id="mutation-filter" class="project-select">
              <option value="all">All Iterations</option>
              <option value="passed">Passed Only</option>
              <option value="failed">Failed Only</option>
            </select>
          </div>
        </div>
        <div class="flex-row mt-8" style="font-size:0.75rem;color:var(--text-muted)">
          <span id="mutation-count-total">0 total iterations</span>
          <span>·</span>
          <span id="mutation-count-pass" style="color:var(--status-evolved)">0 passed</span>
          <span>·</span>
          <span id="mutation-count-fail" style="color:var(--status-failed)">0 failed</span>
        </div>
      </div>

      <div id="mutation-timeline-container">
        <div class="empty-state" id="mutation-empty">
          No mutation data yet. Run a swarm to see evolution logs.
        </div>
      </div>
    `;

    this._container = this._root.querySelector('#mutation-timeline-container');
    this._filterEl  = this._root.querySelector('#mutation-filter');

    this._totalEl = this._root.querySelector('#mutation-count-total');
    this._passEl  = this._root.querySelector('#mutation-count-pass');
    this._failEl  = this._root.querySelector('#mutation-count-fail');
  }

  /* ── Events ─────────────────────────────────────────── */
  _bindEvents() {
    window.AetherForge.EventBus.on('mutation:log', e => this._onMutationLog(e));

    this._filterEl.addEventListener('change', e => {
      this._filter = e.target.value;
      this._rerender();
    });
  }

  /* ── Mutation log handler ───────────────────────────── */
  _onMutationLog(event) {
    /*
      Expected event shape:
      {
        agent_id, agent_name,
        iteration,
        original_prompt,
        mutated_prompt,
        failure_reason,
        passed,
        timestamp
      }
    */
    const { agent_id, agent_name, iteration, original_prompt,
            mutated_prompt, failure_reason, passed, timestamp } = event;

    if (!this._agents.has(agent_id)) {
      this._agents.set(agent_id, { name: agent_name || agent_id, iterations: [] });
    }

    const entry = this._agents.get(agent_id);
    entry.name = agent_name || entry.name;
    entry.iterations.push({ iteration, original_prompt, mutated_prompt,
                            failure_reason, passed, timestamp });

    // Remove empty state
    const empty = document.getElementById('mutation-empty');
    if (empty) empty.remove();

    this._refreshCounts();
    this._renderOrUpdateAgent(agent_id);
  }

  /* ── Counts ─────────────────────────────────────────── */
  _refreshCounts() {
    let total = 0, pass = 0, fail = 0;
    for (const { iterations } of this._agents.values()) {
      for (const it of iterations) {
        total++;
        it.passed ? pass++ : fail++;
      }
    }
    this._totalEl.textContent = `${total} total iteration${total !== 1 ? 's' : ''}`;
    this._passEl.textContent  = `${pass} passed`;
    this._failEl.textContent  = `${fail} failed`;
  }

  /* ── Full re-render (on filter change) ───────────────── */
  _rerender() {
    this._container.innerHTML = '';
    for (const agentId of this._agents.keys()) {
      this._renderOrUpdateAgent(agentId);
    }
    if (this._agents.size === 0) {
      this._container.innerHTML = `<div class="empty-state" id="mutation-empty">No mutation data yet.</div>`;
    }
  }

  /* ── Render / update one agent section ──────────────── */
  _renderOrUpdateAgent(agentId) {
    const entry = this._agents.get(agentId);
    if (!entry) return;

    const sectionId = `mut-agent-${agentId}`;
    let section = document.getElementById(sectionId);

    if (!section) {
      section = document.createElement('div');
      section.id = sectionId;
      section.className = 'panel glass mt-16';
      section.style.marginBottom = '16px';
      this._container.appendChild(section);
    }

    const filtered = this._filter === 'all'
      ? entry.iterations
      : entry.iterations.filter(it => this._filter === 'passed' ? it.passed : !it.passed);

    section.innerHTML = `
      <div class="panel-title" style="cursor:pointer" data-agent-id="${agentId}">
        <span style="font-family:monospace;color:var(--accent-cyan)">${this._esc(entry.name)}</span>
        <span class="iter-badge" style="margin-left:auto">${entry.iterations.length}</span>
        <span class="text-muted text-sm" style="margin-left:8px">iterations</span>
      </div>
      <div class="mutation-timeline" id="mut-timeline-${agentId}">
        ${filtered.length === 0
          ? `<div class="empty-state">No iterations match the current filter.</div>`
          : filtered.map(it => this._iterHTML(it)).join('')
        }
      </div>
    `;
  }

  /* ── Single iteration HTML ──────────────────────────── */
  _iterHTML({ iteration, original_prompt, mutated_prompt, failure_reason, passed, timestamp }) {
    const cls    = passed ? 'passed' : 'failed';
    const badge  = passed
      ? `<span class="status-badge evolved">✓ Passed</span>`
      : `<span class="status-badge failed">✗ Failed</span>`;
    const ts     = timestamp ? new Date(timestamp).toLocaleTimeString() : '';

    // Compute a simple line-level diff
    const diffHtml = this._buildDiff(original_prompt || '', mutated_prompt || '');

    return `
      <div class="mutation-iteration ${cls}">
        <div class="mutation-iter-header">
          <span class="iter-badge">${iteration}</span>
          ${badge}
          <span class="text-muted text-sm" style="margin-left:auto">${ts}</span>
        </div>
        <div class="mutation-iter-body">
          ${!passed && failure_reason ? `
            <div>
              <div class="text-sm text-muted mb-8">Failure reason:</div>
              <div class="failure-reason">${this._esc(failure_reason)}</div>
            </div>
          ` : ''}
          <div>
            <div class="text-sm text-muted mb-8">Prompt diff (iteration ${iteration}):</div>
            <div class="diff-block">${diffHtml}</div>
          </div>
        </div>
      </div>
    `;
  }

  /* ── Simple line-level diff ────────────────────────── */
  _buildDiff(original, mutated) {
    const origLines = original.split('\n');
    const mutLines  = mutated.split('\n');

    const removed = origLines.filter(l => !mutLines.includes(l));
    const added   = mutLines.filter(l => !origLines.includes(l));

    let html = '';

    if (removed.length === 0 && added.length === 0) {
      // No visible change
      html += `<span class="diff-added">${this._esc(mutated.slice(0, 300))}${mutated.length > 300 ? '…' : ''}</span>`;
    } else {
      removed.slice(0, 6).forEach(l => {
        html += `<span class="diff-removed">${this._esc(l)}</span>`;
      });
      added.slice(0, 6).forEach(l => {
        html += `<span class="diff-added">${this._esc(l)}</span>`;
      });
      if (removed.length > 6 || added.length > 6) {
        html += `<span class="text-muted" style="font-size:0.7rem;padding:4px 8px;display:block">… ${removed.length + added.length - 12} more lines</span>`;
      }
    }

    return html;
  }

  /* ── Utility ─────────────────────────────────────── */
  _esc(str = '') {
    return String(str)
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;');
  }
}

/* ── Bootstrap ─────────────────────────────────────── */
document.addEventListener('DOMContentLoaded', () => {
  const root = document.getElementById('mutation-root');
  if (!root) return;

  const mutationView = new MutationView();
  mutationView.mount(root);
});
