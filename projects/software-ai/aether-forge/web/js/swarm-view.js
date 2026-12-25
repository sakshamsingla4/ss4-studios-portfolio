/**
 * swarm-view.js — Swarm Orchestrator Module (Panel 1)
 *
 * Renders:
 *  - Goal input + "Launch Swarm" button
 *  - Live clone-card grid that updates as Python pushes agent:update events
 *  - Per-card: name, task, status badge, fitness score bar, iteration count
 */

'use strict';

class SwarmView {
  constructor() {
    /** Map<agentId, { data, cardEl }> */
    this._agents = new Map();

    this._root   = null;
    this._grid   = null;
    this._input  = null;
    this._launchBtn = null;
    this._stopBtn   = null;
    this._clearBtn  = null;
    this._configBtn = null;
    this._configPanel = null;
    this._maxAgentsInput = null;
    this._fitnessThreshInput = null;
    this._maxMutationsInput = null;

    this._running = false;
  }

  /* ── Mount ─────────────────────────────────────────── */
  mount(rootEl) {
    this._root = rootEl;
    this._render();
    this._bindEvents();
    this._loadConfig();
    this._loadActiveAgents();
  }

  /* ── Build initial DOM ─────────────────────────────── */
  _render() {
    this._root.innerHTML = `
      <div class="panel glass" style="margin-bottom:16px">
        <div class="flex-row" style="margin-bottom:12px">
          <h2 class="panel-title" style="margin-bottom:0;border:none;padding:0;flex:1">🧠 Swarm Orchestrator</h2>
          <button id="swarm-config-btn" class="btn btn-secondary" style="font-size:0.75rem">⚙ Settings</button>
        </div>

        <!-- Config settings sub-panel (collapsible) -->
        <div id="swarm-config-panel" class="panel glass mt-8" style="display:none;padding:12px;margin-bottom:12px;background:rgba(22,33,62,0.8)">
          <div class="flex-row" style="gap:16px;flex-wrap:wrap">
            <label class="text-sm">Max Agents: <input type="number" id="cfg-max-agents" min="1" max="16" style="width:60px;background:#0a0a0f;color:#fff;border:1px solid var(--border-glass);border-radius:4px;padding:2px 6px"></label>
            <label class="text-sm">Fitness Threshold: <input type="number" id="cfg-fitness-thresh" step="0.05" min="0.1" max="1.0" style="width:60px;background:#0a0a0f;color:#fff;border:1px solid var(--border-glass);border-radius:4px;padding:2px 6px"></label>
            <label class="text-sm">Max Mutations: <input type="number" id="cfg-max-mutations" min="1" max="20" style="width:60px;background:#0a0a0f;color:#fff;border:1px solid var(--border-glass);border-radius:4px;padding:2px 6px"></label>
            <button id="cfg-save-btn" class="btn btn-primary" style="padding:2px 10px;font-size:0.75rem">Save Config</button>
          </div>
        </div>

        <!-- Goal input row -->
        <div class="swarm-controls">
          <input
            id="swarm-goal-input"
            class="goal-input"
            type="text"
            placeholder="Enter a high-level goal for the swarm (e.g. 'Write a battle scene for Chapter 7')…"
            autocomplete="off"
          />
          <button id="swarm-launch-btn" class="btn btn-primary">
            ⚡ Launch Swarm
          </button>
          <button id="swarm-stop-btn" class="btn btn-secondary" style="border-color:var(--status-failed);color:var(--status-failed)">
            ⏹ Stop
          </button>
          <button id="swarm-clear-btn" class="btn btn-secondary">
            🗑 Clear
          </button>
        </div>

        <!-- Live status bar -->
        <div class="flex-row mt-8" id="swarm-status-row" style="display:none!important">
          <div class="fitness-bar" style="flex:1; height:6px">
            <div class="fitness-bar-fill" id="swarm-overall-bar" style="width:0%"></div>
          </div>
          <span class="text-sm text-muted" id="swarm-overall-label">0 / 0 agents complete</span>
        </div>
      </div>

      <!-- Clone grid -->
      <div id="swarm-clone-grid" class="clone-grid">
        <div class="empty-state" id="swarm-empty">
          No active clones. Launch a swarm to begin.
        </div>
      </div>
    `;

    this._input       = this._root.querySelector('#swarm-goal-input');
    this._launchBtn   = this._root.querySelector('#swarm-launch-btn');
    this._stopBtn     = this._root.querySelector('#swarm-stop-btn');
    this._clearBtn    = this._root.querySelector('#swarm-clear-btn');
    this._configBtn   = this._root.querySelector('#swarm-config-btn');
    this._configPanel = this._root.querySelector('#swarm-config-panel');
    this._grid        = this._root.querySelector('#swarm-clone-grid');
    this._statusRow   = this._root.querySelector('#swarm-status-row');
    this._overallBar   = this._root.querySelector('#swarm-overall-bar');
    this._overallLabel = this._root.querySelector('#swarm-overall-label');

    this._maxAgentsInput     = this._root.querySelector('#cfg-max-agents');
    this._fitnessThreshInput = this._root.querySelector('#cfg-fitness-thresh');
    this._maxMutationsInput  = this._root.querySelector('#cfg-max-mutations');
    this._saveConfigBtn      = this._root.querySelector('#cfg-save-btn');
  }

  /* ── Event wiring ───────────────────────────────────── */
  _bindEvents() {
    this._launchBtn.addEventListener('click', () => this._onLaunch());
    this._stopBtn.addEventListener('click',   () => this._onStop());
    this._clearBtn.addEventListener('click',  () => this._onClear());
    this._configBtn.addEventListener('click', () => {
      const cur = this._configPanel.style.display;
      this._configPanel.style.display = cur === 'none' ? 'block' : 'none';
    });
    this._saveConfigBtn.addEventListener('click', () => this._onSaveConfig());

    // Allow Enter to launch
    this._input.addEventListener('keydown', e => {
      if (e.key === 'Enter' && !e.shiftKey) this._onLaunch();
    });

    // Listen for agent updates pushed via EelBridge → EventBus
    window.AetherForge.EventBus.on('agent:update', data => this._onAgentUpdate(data));
    window.AetherForge.EventBus.on('swarm:complete', () => this._onSwarmComplete());
  }

  _onSwarmComplete() {
    this._setLaunching(false);
    this._running = false;
    window.AetherForge.SystemStatus.set('online');
    this._refreshOverallBar();
  }

  /* ── Launch handler ─────────────────────────────────── */
  async _onLaunch() {
    const goal = this._input.value.trim();
    if (!goal) {
      this._input.focus();
      this._input.style.borderColor = 'var(--status-failed)';
      setTimeout(() => { this._input.style.borderColor = ''; }, 1500);
      return;
    }

    this._running = true;
    this._setLaunching(true);
    window.AetherForge.SystemStatus.set('busy');

    try {
      await eel.launch_swarm(goal)();
    } catch (err) {
      console.error('SwarmView: launch_swarm error', err);
      this._appendSystemMsg(`Failed to launch swarm: ${err}`, 'error');
      this._setLaunching(false);
    }
  }

  /* ── Stop handler ───────────────────────────────────── */
  async _onStop() {
    try {
      await eel.stop_swarm()();
      this._appendSystemMsg('Swarm stop command issued.', 'warn');
      this._setLaunching(false);
      this._running = false;
      window.AetherForge.SystemStatus.set('online');
    } catch (err) {
      console.error('SwarmView: stop_swarm error', err);
    }
  }

  /* ── Load active agents from backend ───────────────── */
  async _loadActiveAgents() {
    try {
      const agents = await eel.get_active_agents()();
      if (Array.isArray(agents) && agents.length > 0) {
        agents.forEach(a => this._onAgentUpdate(a));
      }
    } catch (err) {
      console.warn('SwarmView: get_active_agents fallback/error', err);
    }
  }

  /* ── Swarm configuration ────────────────────────────── */
  async _loadConfig() {
    try {
      const cfg = await eel.get_swarm_config()();
      if (cfg) {
        if (this._maxAgentsInput && cfg.max_agents) this._maxAgentsInput.value = cfg.max_agents;
        if (this._fitnessThreshInput && cfg.fitness_threshold) this._fitnessThreshInput.value = cfg.fitness_threshold;
        if (this._maxMutationsInput && cfg.max_mutations) this._maxMutationsInput.value = cfg.max_mutations;
      }
    } catch (err) {
      console.warn('SwarmView: get_swarm_config error', err);
    }
  }

  async _onSaveConfig() {
    const config = {
      max_agents: parseInt(this._maxAgentsInput.value, 10) || 5,
      fitness_threshold: parseFloat(this._fitnessThreshInput.value) || 0.85,
      max_mutations: parseInt(this._maxMutationsInput.value, 10) || 5,
    };
    try {
      await eel.set_swarm_config(config)();
      this._appendSystemMsg('Swarm configuration updated.', 'info');
      this._configPanel.style.display = 'none';
    } catch (err) {
      console.error('SwarmView: set_swarm_config error', err);
    }
  }

  /* ── Clear handler ─────────────────────────────────── */
  _onClear() {
    this._agents.clear();
    this._grid.innerHTML = `<div class="empty-state" id="swarm-empty">No active clones. Launch a swarm to begin.</div>`;
    this._running = false;
    this._setLaunching(false);
    this._statusRow.style.setProperty('display', 'none', 'important');
    window.AetherForge.SystemStatus.set('online');
  }

  /* ── Agent update callback (from Python via EelBridge) ── */
  _onAgentUpdate(data) {
    if (!data) return;
    if (Array.isArray(data)) {
      data.forEach(item => this._onAgentUpdate(item));
      return;
    }

    const id = data.id || data.agent_id;
    if (!id) return;

    const name = data.name || data.agent_name || 'AetherClone';
    const task = data.task || data.task_description || 'Active task pipeline';
    const status = data.status || 'running';
    const fitness_score = typeof data.fitness_score === 'number' ? data.fitness_score : 0;
    const iteration_count = typeof data.iteration_count === 'number' ? data.iteration_count : 0;
    const output = data.output || '';

    if (this._agents.has(id)) {
      this._updateCard(id, { name, task, status, fitness_score, iteration_count, output });
    } else {
      this._createCard({ id, name, task, status, fitness_score, iteration_count, output });
    }

    this._refreshOverallBar();

    // If all agents done, re-enable launch button
    if (this._agents.size > 0 && [...this._agents.values()].every(a => ['evolved','failed','passed','done'].includes(a.data.status))) {
      this._setLaunching(false);
      this._running = false;
      window.AetherForge.SystemStatus.set('online');
    }
  }

  /* ── Card creation ─────────────────────────────────── */
  _createCard({ id, name, task, status, fitness_score, iteration_count, output }) {
    // Remove empty state if present
    const empty = document.getElementById('swarm-empty');
    if (empty) empty.remove();

    this._statusRow.style.removeProperty('display');

    const card = document.createElement('div');
    card.className = 'clone-card';
    card.id = `clone-card-${id}`;
    card.innerHTML = this._cardHTML({ id, name, task, status, fitness_score, iteration_count, output });
    card.style.animation = 'fadeSlideIn 0.3s ease forwards';

    this._wireCardEvents(card);
    this._grid.appendChild(card);
    this._agents.set(id, { data: { id, name, task, status, fitness_score, iteration_count, output }, cardEl: card });
  }

  /* ── Card update ─────────────────────────────────────── */
  _updateCard(id, data) {
    const entry = this._agents.get(id);
    if (!entry) return;
    Object.assign(entry.data, data);
    entry.cardEl.innerHTML = this._cardHTML(entry.data);
    this._wireCardEvents(entry.cardEl);
  }

  _wireCardEvents(cardEl) {
    const toggleBtn = cardEl.querySelector('.toggle-output-btn');
    if (toggleBtn) {
      toggleBtn.addEventListener('click', (e) => {
        e.stopPropagation();
        const content = cardEl.querySelector('.agent-output-content');
        if (content) {
          const isHidden = content.style.display === 'none';
          content.style.display = isHidden ? 'block' : 'none';
          toggleBtn.textContent = isHidden ? '▲ Hide Output' : '📄 Inspect Output / Code';
        }
      });
    }
  }

  /* ── Card HTML template ─────────────────────────────── */
  _cardHTML({ id, name, task, status, fitness_score, iteration_count, output }) {
    const pct   = Math.round((fitness_score || 0) * 100);
    const iters = iteration_count || 0;
    const hasOutput = output && String(output).trim().length > 0;

    return `
      <div class="clone-card-header">
        <span class="clone-name">${this._esc(name)}</span>
        <span class="status-badge ${status}">${status}</span>
      </div>
      <div class="clone-task">${this._esc(task)}</div>
      <div class="clone-stats">
        <div class="clone-stat">
          <span class="clone-stat-label">Fitness</span>
          <span class="clone-stat-value">${pct}%</span>
        </div>
        <div class="clone-stat">
          <span class="clone-stat-label">Iterations</span>
          <span class="clone-stat-value">${iters}</span>
        </div>
      </div>
      <div class="fitness-bar-wrap">
        <div class="fitness-bar-label">
          <span>Fitness Score</span><span>${pct}%</span>
        </div>
        <div class="fitness-bar">
          <div class="fitness-bar-fill" style="width:${pct}%"></div>
        </div>
      </div>

      ${hasOutput ? `
        <div class="agent-output-toggle" style="margin-top:10px">
          <button class="btn btn-secondary toggle-output-btn" style="width:100%;font-size:0.75rem;padding:4px 8px;border-color:var(--accent-purple);color:#a78bfa">
            📄 Inspect Output / Code
          </button>
          <div class="agent-output-content" style="display:none;margin-top:8px;max-height:220px;overflow-y:auto;background:rgba(10,10,15,0.95);padding:10px;border-radius:6px;border:1px solid rgba(255,255,255,0.15);font-family:Consolas,monospace;font-size:0.78rem;white-space:pre-wrap;color:#e2e8f0;line-height:1.4">
            ${this._esc(output)}
          </div>
        </div>
      ` : ''}
    `;
  }

  /* ── Overall progress bar ───────────────────────────── */
  _refreshOverallBar() {
    const total    = this._agents.size;
    const complete = [...this._agents.values()]
      .filter(a => ['evolved','failed','passed','done'].includes(a.data.status)).length;
    const pct = total ? Math.round((complete / total) * 100) : 0;

    this._overallBar.style.width   = `${pct}%`;
    this._overallLabel.textContent = `${complete} / ${total} agents complete (${pct}%)`;
  }

  /* ── UI state helpers ─────────────────────────────── */
  _setLaunching(launching) {
    this._launchBtn.disabled = launching;
    this._launchBtn.textContent = launching ? '⚙ Running…' : '⚡ Launch Swarm';
  }

  _appendSystemMsg(msg, type = 'info') {
    const div = document.createElement('div');
    div.className = `empty-state log-line ${type}`;
    div.textContent = msg;
    this._grid.appendChild(div);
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
  const root = document.getElementById('swarm-root');
  if (!root) return;

  const swarmView = new SwarmView();
  swarmView.mount(root);

  // Also populate fitness dashboard on agent updates
  window.AetherForge.EventBus.on('agent:update', data => {
    _updateFitnessDashboard(data);
  });
});

/* ── Fitness Dashboard population (Module 2 lives here for now) ── */
const _fitnessCards = new Map();

function _updateFitnessDashboard(data) {
  const grid = document.getElementById('fitness-grid');
  if (!grid) return;

  const { id, name, task, fitness_score = 0, status, iteration_count = 0 } = data;
  const pct = Math.round(fitness_score * 100);
  const esc = s => String(s).replace(/</g, '&lt;').replace(/>/g, '&gt;');

  if (!_fitnessCards.has(id)) {
    const empty = grid.querySelector('.empty-state');
    if (empty) empty.remove();

    const card = document.createElement('div');
    card.className = 'clone-card';
    card.id = `fit-card-${id}`;
    grid.appendChild(card);
    _fitnessCards.set(id, card);
  }

  const card = _fitnessCards.get(id);
  card.innerHTML = `
    <div class="clone-card-header">
      <span class="clone-name">${esc(name)}</span>
      <span class="status-badge ${status}">${status}</span>
    </div>
    <div class="clone-task text-sm text-muted">${esc(task)}</div>
    <div class="fitness-bar-wrap mt-8">
      <div class="fitness-bar-label">
        <span>Fitness</span><span>${pct}%</span>
      </div>
      <div class="fitness-bar" style="height:8px">
        <div class="fitness-bar-fill" style="width:${pct}%"></div>
      </div>
    </div>
    <div class="clone-stats mt-8">
      <div class="clone-stat">
        <span class="clone-stat-label">Iterations</span>
        <span class="clone-stat-value">${iteration_count}</span>
      </div>
      <div class="clone-stat">
        <span class="clone-stat-label">Score</span>
        <span class="clone-stat-value">${fitness_score.toFixed(3)}</span>
      </div>
    </div>
  `;
}
