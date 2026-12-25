/**
 * app.js — Aether-Forge Meta-Engine
 * Core SPA controller + Eel bridge
 *
 * Responsibilities:
 *  - View router (5 sections, no page reload)
 *  - Constellation canvas background animation
 *  - Eel-exposed callbacks: onAgentUpdate, onTelemetryUpdate,
 *                           onMutationLog, onLoreUpdate
 *  - Global event bus (EventBus) for cross-module communication
 *  - System-status indicator updates
 */

'use strict';

/* ═══════════════════════════════════════════════════════
   EventBus — lightweight pub/sub for cross-module comms
═══════════════════════════════════════════════════════ */
const EventBus = (() => {
  const handlers = {};

  return {
    /**
     * Subscribe to an event.
     * @param {string} event
     * @param {Function} fn
     */
    on(event, fn) {
      (handlers[event] = handlers[event] || []).push(fn);
    },

    /**
     * Emit an event with optional data payload.
     * @param {string} event
     * @param {*} data
     */
    emit(event, data) {
      (handlers[event] || []).forEach(fn => {
        try { fn(data); } catch (err) { console.error(`EventBus[${event}]:`, err); }
      });
    },

    /** Remove all handlers for an event. */
    off(event) {
      delete handlers[event];
    },
  };
})();

/* ═══════════════════════════════════════════════════════
   Router — SPA view switching
═══════════════════════════════════════════════════════ */
const Router = (() => {
  const VIEW_TITLES = {
    swarm:     '🧠 Swarm Orchestrator',
    fitness:   '📊 Fitness Dashboard',
    mutation:  '🔬 Mutation Lab',
    lore:      '📖 Lore Forge',
    telemetry: '📡 Telemetry',
  };

  let _currentView = null;

  /**
   * Navigate to a named view, activating its panel + nav item.
   * @param {string} view  — one of swarm | fitness | mutation | lore | telemetry
   */
  function navigate(view) {
    if (!VIEW_TITLES[view]) {
      console.warn(`Router: unknown view "${view}"`);
      return;
    }
    if (view === _currentView) return;

    // Deactivate all panels and nav items
    document.querySelectorAll('.view-panel').forEach(el => el.classList.remove('active'));
    document.querySelectorAll('.nav-item').forEach(el => el.classList.remove('active'));

    // Activate target panel and nav item
    const panel = document.getElementById(`view-${view}`);
    const navBtn = document.querySelector(`.nav-item[data-view="${view}"]`);

    if (panel)  panel.classList.add('active');
    if (navBtn) navBtn.classList.add('active');

    // Update topbar title
    const titleEl = document.getElementById('view-title');
    if (titleEl) titleEl.textContent = VIEW_TITLES[view];

    _currentView = view;
    EventBus.emit('router:navigate', { view });
  }

  /** Return the currently active view name. */
  function current() { return _currentView; }

  return { navigate, current };
})();

/* ═══════════════════════════════════════════════════════
   TopbarMetrics — live CPU / RAM / agent count pills
═══════════════════════════════════════════════════════ */
const TopbarMetrics = (() => {
  const elAgents = document.getElementById('metric-agents');
  const elCpu    = document.getElementById('metric-cpu');
  const elRam    = document.getElementById('metric-ram');

  function update(metrics = {}) {
    const agent_count = metrics.agent_count ?? metrics.active_agents ?? metrics.active_clones;
    const cpu = metrics.cpu ?? metrics.cpu_percent;
    const ram = metrics.ram ?? metrics.ram_percent ?? metrics.memory_percent;

    if (elAgents && agent_count !== undefined) elAgents.textContent = agent_count;
    if (elCpu    && cpu         !== undefined) elCpu.textContent    = `${Number(cpu).toFixed(1)}%`;
    if (elRam    && ram         !== undefined) elRam.textContent    = `${Number(ram).toFixed(1)}%`;
  }

  return { update };
})();

/* ═══════════════════════════════════════════════════════
   SystemStatus — sidebar dot + label
═══════════════════════════════════════════════════════ */
const SystemStatus = (() => {
  const dot   = document.getElementById('system-status-dot');
  const label = document.getElementById('system-status-label');

  const STATES = {
    offline: { cls: '',      text: 'Offline'  },
    online:  { cls: 'online', text: 'Online'  },
    busy:    { cls: 'busy',   text: 'Running' },
  };

  function set(state) {
    if (!STATES[state]) return;
    dot.className   = `status-dot ${STATES[state].cls}`;
    label.textContent = STATES[state].text;
  }

  return { set };
})();

/* ═══════════════════════════════════════════════════════
   NavBadge helpers
═══════════════════════════════════════════════════════ */
const NavBadge = {
  set(view, count) {
    const el = document.getElementById(`badge-${view}`);
    if (!el) return;
    if (count > 0) {
      el.textContent = count > 99 ? '99+' : count;
      el.classList.add('visible');
    } else {
      el.textContent = '';
      el.classList.remove('visible');
    }
  },
};

/* ═══════════════════════════════════════════════════════
   EelBridge — JS functions exposed to Python via eel
   Each function dispatches on EventBus so modules react.
═══════════════════════════════════════════════════════ */
const EelBridge = (() => {

  /**
   * Called by Python to push an agent status update.
   * Payload: { id, name, task, status, fitness_score, iteration_count }
   */
  function onAgentUpdate(agentData) {
    if (Array.isArray(agentData)) {
      agentData.forEach(a => { if (a && (a.id || a.name)) EventBus.emit('agent:update', a); });
    } else if (agentData && (agentData.id || agentData.name)) {
      EventBus.emit('agent:update', agentData);
    }
  }

  function onSwarmComplete(result) {
    EventBus.emit('swarm:complete', result);
  }

  /**
   * Called by Python to push telemetry metrics.
   * Payload: { cpu, ram, agent_count, timestamp }
   */
  function onTelemetryUpdate(metrics) {
    TopbarMetrics.update(metrics);
    EventBus.emit('telemetry:update', metrics);
    const count = metrics.agent_count ?? metrics.active_agents ?? 0;
    SystemStatus.set(count > 0 ? 'busy' : 'online');
  }

  /**
   * Called by Python on each mutation iteration event.
   * Payload: { agent_id, agent_name, iteration, original_prompt,
   *            mutated_prompt, failure_reason, passed, timestamp }
   */
  function onMutationLog(mutationEvent) {
    EventBus.emit('mutation:log', mutationEvent);
    // Bump mutation lab badge
    _mutationBadgeCount++;
    NavBadge.set('mutation', _mutationBadgeCount);
  }

  /**
   * Called by Python with lore AI suggestions / expansions.
   * Payload: { project, suggestions: string[] }
   */
  function onLoreUpdate(loreData) {
    EventBus.emit('lore:update', loreData);
  }

  let _mutationBadgeCount = 0;

  // Register with eel (safe-guard if eel not loaded in browser dev mode)
  function register() {
    if (typeof eel === 'undefined') {
      console.warn('EelBridge: eel.js not loaded — running in demo mode');
      window.eel = {
        expose() {},
        launch_swarm:      () => async () => ({ status: 'started' }),
        stop_swarm:        () => async () => ({ status: 'stopped' }),
        get_active_agents: () => async () => [],
        get_telemetry:     () => async () => ({ cpu: 12.5, ram: 34.2, agent_count: 0 }),
        get_mutation_log:  () => async () => [],
        forge_lore:        () => async () => 'Forged lore output',
        get_projects:      () => async () => ['Project Alpha', 'Project Beta'],
        create_project:    () => async () => ({ status: 'created' }),
        save_lore:         () => async () => ({ status: 'saved' }),
        load_lore:         () => async () => 'Sample lore content',
        get_swarm_config:  () => async () => ({ max_agents: 5, fitness_threshold: 0.85, max_mutations: 5 }),
        set_swarm_config:  () => async () => ({ status: 'updated' }),
      };
    }
    eel.expose(onAgentUpdate,    'onAgentUpdate');
    eel.expose(onTelemetryUpdate,'onTelemetryUpdate');
    eel.expose(onMutationLog,    'onMutationLog');
    eel.expose(onLoreUpdate,     'onLoreUpdate');
    eel.expose(onSwarmComplete,  'onSwarmComplete');
  }

  /** Reset mutation badge when user visits the mutation view. */
  EventBus.on('router:navigate', ({ view }) => {
    if (view === 'mutation') {
      _mutationBadgeCount = 0;
      NavBadge.set('mutation', 0);
    }
  });

  return { register, onAgentUpdate, onTelemetryUpdate, onMutationLog, onLoreUpdate };
})();

/* ═══════════════════════════════════════════════════════
   Constellation Canvas — animated starfield background
═══════════════════════════════════════════════════════ */
const ConstellationBG = (() => {
  const canvas = document.getElementById('constellation-canvas');
  const ctx    = canvas.getContext('2d');

  const STAR_COUNT   = 120;
  const CONNECT_DIST = 120;
  const SPEED        = 0.25;

  let stars = [];
  let raf;
  let W, H;

  function resize() {
    W = canvas.width  = window.innerWidth;
    H = canvas.height = window.innerHeight;
  }

  function createStar() {
    return {
      x:  Math.random() * W,
      y:  Math.random() * H,
      vx: (Math.random() - 0.5) * SPEED,
      vy: (Math.random() - 0.5) * SPEED,
      r:  Math.random() * 1.5 + 0.5,
      a:  Math.random() * 0.8 + 0.2,
    };
  }

  function init() {
    resize();
    stars = Array.from({ length: STAR_COUNT }, createStar);
    window.addEventListener('resize', resize);
    requestAnimationFrame(draw);
  }

  function draw() {
    ctx.clearRect(0, 0, W, H);

    // Move and draw stars
    for (const s of stars) {
      s.x += s.vx;
      s.y += s.vy;
      if (s.x < 0) s.x = W;
      if (s.x > W) s.x = 0;
      if (s.y < 0) s.y = H;
      if (s.y > H) s.y = 0;

      ctx.beginPath();
      ctx.arc(s.x, s.y, s.r, 0, Math.PI * 2);
      ctx.fillStyle = `rgba(0, 212, 255, ${s.a * 0.6})`;
      ctx.fill();
    }

    // Connect nearby stars with lines
    for (let i = 0; i < stars.length; i++) {
      for (let j = i + 1; j < stars.length; j++) {
        const dx   = stars[i].x - stars[j].x;
        const dy   = stars[i].y - stars[j].y;
        const dist = Math.sqrt(dx * dx + dy * dy);
        if (dist < CONNECT_DIST) {
          const alpha = (1 - dist / CONNECT_DIST) * 0.25;
          ctx.beginPath();
          ctx.moveTo(stars[i].x, stars[i].y);
          ctx.lineTo(stars[j].x, stars[j].y);
          ctx.strokeStyle = `rgba(124, 58, 237, ${alpha})`;
          ctx.lineWidth   = 0.8;
          ctx.stroke();
        }
      }
    }

    raf = requestAnimationFrame(draw);
  }

  return { init };
})();

/* ═══════════════════════════════════════════════════════
   Boot — wire everything up once DOM is ready
═══════════════════════════════════════════════════════ */
document.addEventListener('DOMContentLoaded', () => {

  // Sidebar nav click handlers
  document.querySelectorAll('.nav-item').forEach(btn => {
    btn.addEventListener('click', () => {
      Router.navigate(btn.dataset.view);
    });
  });

  // Start on swarm view
  Router.navigate('swarm');

  // Register Eel bridge callbacks
  EelBridge.register();

  // Start background animation
  ConstellationBG.init();

  // Set initial system status
  SystemStatus.set('online');

  // Keyboard shortcut: Ctrl+1-5 to switch modules
  const viewKeys = ['swarm', 'fitness', 'mutation', 'lore', 'telemetry'];
  document.addEventListener('keydown', e => {
    if (e.ctrlKey && e.key >= '1' && e.key <= '5') {
      e.preventDefault();
      Router.navigate(viewKeys[parseInt(e.key, 10) - 1]);
    }
  });
});

/* Export globals for other modules */
window.AetherForge = {
  EventBus,
  Router,
  NavBadge,
  SystemStatus,
  EelBridge,
};
