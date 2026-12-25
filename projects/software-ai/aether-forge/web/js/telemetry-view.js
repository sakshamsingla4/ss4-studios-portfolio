/**
 * telemetry-view.js — Telemetry Module (Panel 5)
 *
 * Renders:
 *  - Real-time Chart.js line charts: CPU %, RAM %, Active Agents
 *  - Mutation log stream (auto-scrolling monospace terminal)
 *  - Swarm stat counters: total clones spawned, total mutations, avg fitness
 */

'use strict';

class TelemetryView {
  constructor() {
    this._root   = null;
    this._charts = {};

    /** Sliding window of data points */
    this._maxPoints = 60;
    this._labels    = [];   // time strings
    this._cpuData   = [];
    this._ramData   = [];
    this._agentData = [];

    /** Running stats */
    this._totalClones    = 0;
    this._totalMutations = 0;
    this._fitnessScores  = [];

    this._logEl    = null;
    this._logLines = 0;
    this._maxLogLines = 500;
  }

  /* ── Mount ─────────────────────────────────────────── */
  mount(rootEl) {
    this._root = rootEl;
    this._render();
    this._bindEvents();
    // Wait for Chart.js to be available
    this._waitForChartJs();
    this._loadInitialTelemetry();
  }

  /* ── Initial Telemetry Fetch ────────────────────────── */
  async _loadInitialTelemetry() {
    try {
      const data = await eel.get_telemetry()();
      if (data) {
        this._onTelemetry(data);
      }
    } catch (err) {
      console.warn('TelemetryView: get_telemetry error', err);
    }
  }

  /* ── Build DOM ──────────────────────────────────────── */
  _render() {
    this._root.innerHTML = `
      <!-- Stat counters row -->
      <div class="telemetry-stats-row" style="margin-bottom:16px">
        <div class="stat-counter glass" style="background:rgba(26,26,46,0.6);border:1px solid var(--border-glass);border-radius:12px">
          <span class="stat-counter-value" id="stat-clones">0</span>
          <span class="stat-counter-label">Total Clones Spawned</span>
        </div>
        <div class="stat-counter glass" style="background:rgba(26,26,46,0.6);border:1px solid var(--border-glass);border-radius:12px">
          <span class="stat-counter-value" id="stat-mutations">0</span>
          <span class="stat-counter-label">Total Mutations</span>
        </div>
        <div class="stat-counter glass" style="background:rgba(26,26,46,0.6);border:1px solid var(--border-glass);border-radius:12px">
          <span class="stat-counter-value" id="stat-fitness">—</span>
          <span class="stat-counter-label">Avg Fitness Score</span>
        </div>
        <div class="stat-counter glass" style="background:rgba(26,26,46,0.6);border:1px solid var(--border-glass);border-radius:12px">
          <span class="stat-counter-value" id="stat-agents-live">0</span>
          <span class="stat-counter-label">Active Agents</span>
        </div>
      </div>

      <!-- Charts row -->
      <div class="telemetry-layout" style="margin-bottom:16px">
        <div class="panel glass">
          <div class="panel-title">🖥 CPU Usage (%)</div>
          <div class="chart-wrap">
            <canvas id="chart-cpu"></canvas>
          </div>
        </div>
        <div class="panel glass">
          <div class="panel-title">🗄 RAM Usage (%)</div>
          <div class="chart-wrap">
            <canvas id="chart-ram"></canvas>
          </div>
        </div>
        <div class="panel glass" style="grid-column:1 / -1">
          <div class="panel-title">🤖 Active Agents</div>
          <div class="chart-wrap" style="height:160px">
            <canvas id="chart-agents"></canvas>
          </div>
        </div>
      </div>

      <!-- Mutation log stream -->
      <div class="panel glass">
        <div class="flex-row" style="margin-bottom:12px">
          <div class="panel-title" style="margin:0;padding:0;border:none;flex:1">
            📋 Mutation Log Stream
          </div>
          <button id="telemetry-clear-log" class="btn btn-secondary" style="padding:4px 12px;font-size:0.75rem">
            Clear
          </button>
          <label class="flex-row text-sm text-muted" style="gap:6px;cursor:pointer">
            <input type="checkbox" id="telemetry-autoscroll" checked />
            Auto-scroll
          </label>
        </div>
        <div class="log-panel" id="telemetry-log" style="height:280px"></div>
      </div>
    `;

    this._logEl          = this._root.querySelector('#telemetry-log');
    this._autoScrollChk  = this._root.querySelector('#telemetry-autoscroll');

    this._statClones     = this._root.querySelector('#stat-clones');
    this._statMutations  = this._root.querySelector('#stat-mutations');
    this._statFitness    = this._root.querySelector('#stat-fitness');
    this._statAgents     = this._root.querySelector('#stat-agents-live');
  }

  /* ── Event wiring ───────────────────────────────────── */
  _bindEvents() {
    window.AetherForge.EventBus.on('telemetry:update', d  => this._onTelemetry(d));
    window.AetherForge.EventBus.on('mutation:log',     ev => this._onMutationLog(ev));
    window.AetherForge.EventBus.on('agent:update',     d  => this._onAgentUpdate(d));

    this._root.querySelector('#telemetry-clear-log')
      .addEventListener('click', () => {
        this._logEl.innerHTML = '';
        this._logLines = 0;
      });
  }

  /* ── Wait for Chart.js, then initialise charts ──────── */
  _waitForChartJs() {
    if (typeof Chart !== 'undefined') {
      this._initCharts();
      return;
    }
    let tries = 0;
    const poll = setInterval(() => {
      tries++;
      if (typeof Chart !== 'undefined') {
        clearInterval(poll);
        this._initCharts();
      } else if (tries > 40) {
        clearInterval(poll);
        console.warn('TelemetryView: Chart.js not available after 4s');
      }
    }, 100);
  }

  /* ── Init Chart.js instances ─────────────────────────── */
  _initCharts() {
    const chartDefaults = {
      type: 'line',
      options: {
        animation: { duration: 0 },
        responsive: true,
        maintainAspectRatio: false,
        interaction: { mode: 'index', intersect: false },
        plugins: {
          legend: { display: false },
          tooltip: {
            backgroundColor: 'rgba(10,10,15,0.9)',
            borderColor: 'rgba(124,58,237,0.5)',
            borderWidth: 1,
            titleColor: '#e2e8f0',
            bodyColor: '#94a3b8',
          },
        },
        scales: {
          x: {
            ticks: { color: '#475569', maxTicksLimit: 8, maxRotation: 0 },
            grid:  { color: 'rgba(255,255,255,0.04)' },
          },
          y: {
            ticks: { color: '#475569' },
            grid:  { color: 'rgba(255,255,255,0.04)' },
            min: 0,
          },
        },
      },
    };

    this._charts.cpu = new Chart(
      document.getElementById('chart-cpu').getContext('2d'),
      {
        ...chartDefaults,
        data: {
          labels: this._labels,
          datasets: [{
            label: 'CPU %',
            data: this._cpuData,
            borderColor: '#00d4ff',
            backgroundColor: 'rgba(0,212,255,0.08)',
            borderWidth: 2,
            fill: true,
            tension: 0.4,
            pointRadius: 0,
          }],
        },
        options: {
          ...chartDefaults.options,
          scales: {
            ...chartDefaults.options.scales,
            y: { ...chartDefaults.options.scales.y, max: 100 },
          },
        },
      }
    );

    this._charts.ram = new Chart(
      document.getElementById('chart-ram').getContext('2d'),
      {
        ...chartDefaults,
        data: {
          labels: this._labels,
          datasets: [{
            label: 'RAM %',
            data: this._ramData,
            borderColor: '#7c3aed',
            backgroundColor: 'rgba(124,58,237,0.08)',
            borderWidth: 2,
            fill: true,
            tension: 0.4,
            pointRadius: 0,
          }],
        },
        options: {
          ...chartDefaults.options,
          scales: {
            ...chartDefaults.options.scales,
            y: { ...chartDefaults.options.scales.y, max: 100 },
          },
        },
      }
    );

    this._charts.agents = new Chart(
      document.getElementById('chart-agents').getContext('2d'),
      {
        ...chartDefaults,
        data: {
          labels: this._labels,
          datasets: [{
            label: 'Active Agents',
            data: this._agentData,
            borderColor: '#4f46e5',
            backgroundColor: 'rgba(79,70,229,0.1)',
            borderWidth: 2,
            fill: true,
            tension: 0.4,
            pointRadius: 2,
            stepped: false,
          }],
        },
        options: {
          ...chartDefaults.options,
          scales: {
            ...chartDefaults.options.scales,
            y: {
              ...chartDefaults.options.scales.y,
              ticks: { ...chartDefaults.options.scales.y.ticks, stepSize: 1 },
            },
          },
        },
      }
    );
  }

  /* ── Telemetry update (from Python) ─────────────────── */
  _onTelemetry({ cpu = 0, ram = 0, agent_count = 0, timestamp }) {
    const label = timestamp
      ? new Date(timestamp).toLocaleTimeString()
      : new Date().toLocaleTimeString();

    // Sliding window
    this._labels.push(label);
    this._cpuData.push(parseFloat(cpu.toFixed(1)));
    this._ramData.push(parseFloat(ram.toFixed(1)));
    this._agentData.push(agent_count);

    if (this._labels.length > this._maxPoints) {
      this._labels.shift();
      this._cpuData.shift();
      this._ramData.shift();
      this._agentData.shift();
    }

    // Update charts
    for (const chart of Object.values(this._charts)) {
      if (chart) chart.update('none');
    }

    // Update live agent stat
    this._statAgents.textContent = agent_count;

    // Log line
    this._appendLog(
      `cpu=${cpu.toFixed(1)}%  ram=${ram.toFixed(1)}%  agents=${agent_count}`,
      'debug'
    );
  }

  /* ── Agent update → update clone/fitness counters ───── */
  _onAgentUpdate({ id, status, fitness_score = 0 }) {
    // Track unique agents
    if (!this._seenAgents) this._seenAgents = new Set();
    if (!this._seenAgents.has(id)) {
      this._seenAgents.add(id);
      this._totalClones++;
      this._statClones.textContent = this._totalClones;
    }

    // Update fitness rolling average
    this._fitnessScores.push(fitness_score);
    if (this._fitnessScores.length > 200) this._fitnessScores.shift();
    const avg = this._fitnessScores.reduce((a, b) => a + b, 0) / this._fitnessScores.length;
    this._statFitness.textContent = avg.toFixed(3);
  }

  /* ── Mutation log event ──────────────────────────────── */
  _onMutationLog({ agent_name, iteration, passed, failure_reason, timestamp }) {
    this._totalMutations++;
    this._statMutations.textContent = this._totalMutations;

    const ts   = timestamp ? new Date(timestamp).toLocaleTimeString() : new Date().toLocaleTimeString();
    const cls  = passed ? 'success' : 'error';
    const mark = passed ? '✓' : '✗';
    const msg  = passed
      ? `${mark} [${agent_name}] iter ${iteration} PASSED`
      : `${mark} [${agent_name}] iter ${iteration} FAILED — ${failure_reason || 'unknown reason'}`;

    this._appendLog(msg, cls, ts);
  }

  /* ── Append a line to the log stream ────────────────── */
  _appendLog(msg, type = 'info', ts) {
    if (!this._logEl) return;

    const timeStr = ts || new Date().toLocaleTimeString();

    const line = document.createElement('span');
    line.className = `log-line ${type}`;
    line.innerHTML = `<span class="log-timestamp">[${timeStr}]</span>${this._esc(msg)}`;

    this._logEl.appendChild(line);
    this._logEl.appendChild(document.createTextNode('\n'));
    this._logLines++;

    // Trim old lines
    while (this._logLines > this._maxLogLines) {
      this._logEl.removeChild(this._logEl.firstChild);
      this._logLines--;
    }

    // Auto-scroll
    if (this._autoScrollChk && this._autoScrollChk.checked) {
      this._logEl.scrollTop = this._logEl.scrollHeight;
    }
  }

  /* ── Utility ─────────────────────────────────────────── */
  _esc(str = '') {
    return String(str)
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;');
  }
}

/* ── Bootstrap ─────────────────────────────────────── */
document.addEventListener('DOMContentLoaded', () => {
  const root = document.getElementById('telemetry-root');
  if (!root) return;

  const telemetryView = new TelemetryView();
  telemetryView.mount(root);
});
