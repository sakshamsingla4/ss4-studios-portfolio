/**
 * lore-view.js — Lore Forge Module (Panel 4)
 *
 * Renders:
 *  - Project selector (populated from Python via eel.get_projects())
 *  - Long-form text editor area
 *  - Right panel: AI suggestions / expansions pushed by swarm
 *  - "Forge" button → calls eel.forge_lore(project, content)()
 */

'use strict';

class LoreView {
  constructor() {
    this._root        = null;
    this._editor      = null;
    this._projectSel  = null;
    this._newProjBtn  = null;
    this._saveBtn     = null;
    this._forgeBtn    = null;
    this._suggestList = null;
    this._statusEl    = null;

    /** Array of suggestion strings received so far */
    this._suggestions = [];
    this._forging     = false;
  }

  /* ── Mount ─────────────────────────────────────────── */
  mount(rootEl) {
    this._root = rootEl;
    this._render();
    this._bindEvents();
    this._loadProjects();
  }

  /* ── Build DOM ──────────────────────────────────────── */
  _render() {
    this._root.innerHTML = `
      <div class="panel glass" style="margin-bottom:16px">
        <div class="flex-row" style="flex-wrap:wrap;gap:10px">
          <h2 class="panel-title" style="margin-bottom:0;border:none;padding:0;flex:1">
            📖 Lore Forge
          </h2>
          <select id="lore-project-select" class="project-select" style="min-width:180px">
            <option value="" disabled selected>Loading projects…</option>
          </select>
          <button id="lore-new-proj-btn" class="btn btn-secondary" style="font-size:0.8rem">
            + New
          </button>
          <button id="lore-save-btn" class="btn btn-secondary" style="font-size:0.8rem">
            💾 Save
          </button>
          <button id="lore-forge-btn" class="btn btn-cyan">
            ⚗ Forge
          </button>
        </div>
        <div id="lore-status" class="text-sm text-muted mt-8" style="min-height:1.2em"></div>
      </div>

      <!-- Two-column layout: editor + suggestions -->
      <div class="lore-layout">
        <!-- Left: text editor -->
        <div class="lore-editor-wrap panel glass">
          <div class="flex-row" style="margin-bottom:8px">
            <span class="text-sm text-muted" style="flex:1">Chapter / Scene Content</span>
            <span class="text-sm text-muted" id="lore-char-count">0 chars</span>
          </div>
          <textarea
            id="lore-editor"
            class="lore-editor"
            placeholder="Write your lore, chapter draft, or scene description here…

The swarm will analyse the content and forge AI-powered expansions and suggestions in the right panel."
            spellcheck="true"
          ></textarea>
          <div class="flex-row" style="justify-content:flex-end;gap:8px;margin-top:8px">
            <button id="lore-clear-btn"  class="btn btn-secondary">🗑 Clear</button>
            <button id="lore-copy-btn"   class="btn btn-secondary">📋 Copy</button>
            <button id="lore-append-btn" class="btn btn-secondary" title="Append latest suggestion to editor">
              ↙ Append suggestion
            </button>
          </div>
        </div>

        <!-- Right: AI suggestions -->
        <div class="panel glass" style="display:flex;flex-direction:column;gap:12px;overflow:hidden">
          <div class="panel-title" style="margin-bottom:0">
            ✨ Swarm Suggestions
            <span class="iter-badge" id="lore-sug-count" style="margin-left:auto">0</span>
          </div>
          <div class="text-sm text-muted">
            Click a suggestion to preview — click "Append suggestion" to insert it.
          </div>
          <div class="lore-suggestions" id="lore-suggestions-list">
            <div class="empty-state" style="padding:24px;border:1px dashed var(--border-glass);border-radius:8px">
              No suggestions yet. Write some content and click <strong>⚗ Forge</strong>.
            </div>
          </div>
        </div>
      </div>
    `;

    this._editor      = this._root.querySelector('#lore-editor');
    this._projectSel  = this._root.querySelector('#lore-project-select');
    this._newProjBtn  = this._root.querySelector('#lore-new-proj-btn');
    this._saveBtn     = this._root.querySelector('#lore-save-btn');
    this._forgeBtn    = this._root.querySelector('#lore-forge-btn');
    this._suggestList = this._root.querySelector('#lore-suggestions-list');
    this._statusEl    = this._root.querySelector('#lore-status');
    this._charCount   = this._root.querySelector('#lore-char-count');
    this._sugCount    = this._root.querySelector('#lore-sug-count');
    this._appendBtn   = this._root.querySelector('#lore-append-btn');
    this._clearBtn    = this._root.querySelector('#lore-clear-btn');
    this._copyBtn     = this._root.querySelector('#lore-copy-btn');
  }

  /* ── Event wiring ───────────────────────────────────── */
  _bindEvents() {
    // Project selection change -> load lore
    this._projectSel.addEventListener('change', () => this._onProjectChange());

    // New project button
    this._newProjBtn.addEventListener('click', () => this._onNewProject());

    // Save lore button
    this._saveBtn.addEventListener('click', () => this._onSaveLore());

    // Forge button
    this._forgeBtn.addEventListener('click', () => this._onForge());

    // Clear editor
    this._clearBtn.addEventListener('click', () => {
      this._editor.value = '';
      this._updateCharCount();
    });

    // Copy editor content
    this._copyBtn.addEventListener('click', async () => {
      try {
        await navigator.clipboard.writeText(this._editor.value);
        this._setStatus('Copied to clipboard!', 'success');
      } catch {
        this._setStatus('Copy failed — please use Ctrl+C.', 'error');
      }
    });

    // Append latest suggestion
    this._appendBtn.addEventListener('click', () => {
      if (this._suggestions.length === 0) return;
      const last = this._suggestions[this._suggestions.length - 1];
      const cur  = this._editor.value;
      this._editor.value = cur
        ? `${cur}\n\n---\n\n${last}`
        : last;
      this._updateCharCount();
      this._setStatus('Suggestion appended to editor.', 'info');
    });

    // Live char count
    this._editor.addEventListener('input', () => this._updateCharCount());

    // Listen for lore updates from Python
    window.AetherForge.EventBus.on('lore:update', data => this._onLoreUpdate(data));

    // Ctrl+Enter to forge
    this._editor.addEventListener('keydown', e => {
      if (e.ctrlKey && e.key === 'Enter') this._onForge();
    });
  }

  /* ── Load projects from Python ──────────────────────── */
  async _loadProjects() {
    let projects = ['Project Alpha', 'Project Beta', 'Project Gamma'];

    try {
      projects = await eel.get_projects()();
    } catch (err) {
      console.warn('LoreView: could not load projects from Python', err);
    }

    this._projectSel.innerHTML = projects.map((p, i) =>
      `<option value="${this._esc(p)}" ${i === 0 ? 'selected' : ''}>${this._esc(p)}</option>`
    ).join('');
    if (projects.length > 0) {
      await this._onProjectChange();
    }
  }

  /* ── Project change handler ─────────────────────────── */
  async _onProjectChange() {
    const project = this._projectSel.value;
    if (!project) return;
    try {
      const content = await eel.load_lore(project)();
      if (typeof content === 'string') {
        this._editor.value = content;
        this._updateCharCount();
      }
    } catch (err) {
      console.warn('LoreView: load_lore error', err);
    }
  }

  /* ── New project handler ────────────────────────────── */
  async _onNewProject() {
    const name = window.prompt('Enter new project name:');
    if (!name || !name.trim()) return;
    const cleanName = name.trim();
    try {
      await eel.create_project(cleanName)();
      await this._loadProjects();
      this._projectSel.value = cleanName;
      this._editor.value = '';
      this._updateCharCount();
      this._setStatus(`Created project "${cleanName}".`, 'success');
    } catch (err) {
      console.error('LoreView: create_project error', err);
      this._setStatus(`Could not create project: ${err}`, 'error');
    }
  }

  /* ── Save lore handler ──────────────────────────────── */
  async _onSaveLore() {
    const project = this._projectSel.value;
    const content = this._editor.value;
    if (!project) {
      this._setStatus('Please select or create a project first.', 'warn');
      return;
    }
    try {
      await eel.save_lore(project, content)();
      this._setStatus(`Saved lore for "${project}".`, 'success');
    } catch (err) {
      console.error('LoreView: save_lore error', err);
      this._setStatus(`Save failed: ${err}`, 'error');
    }
  }

  /* ── Forge handler ──────────────────────────────────── */
  async _onForge() {
    if (this._forging) return;

    const project = this._projectSel.value;
    const content = this._editor.value.trim();

    if (!project) {
      this._setStatus('Please select a project first.', 'warn');
      return;
    }
    if (!content) {
      this._editor.focus();
      this._setStatus('Please enter some content to forge.', 'warn');
      return;
    }

    this._forging = true;
    this._forgeBtn.disabled    = true;
    this._forgeBtn.textContent = '⚙ Forging…';
    this._setStatus('Sending content to swarm for forging…', 'info');

    try {
      await eel.forge_lore(project, content)();
      this._setStatus('Forge request sent! Awaiting swarm response…', 'info');
    } catch (err) {
      console.error('LoreView: forge_lore error', err);
      this._setStatus(`Forge failed: ${err}`, 'error');
      this._forging = false;
      this._forgeBtn.disabled    = false;
      this._forgeBtn.textContent = '⚗ Forge';
    }
  }

  /* ── Lore update handler (from Python) ──────────────── */
  _onLoreUpdate({ project, suggestions = [] }) {
    this._forging = false;
    this._forgeBtn.disabled    = false;
    this._forgeBtn.textContent = '⚗ Forge';

    this._setStatus(`${suggestions.length} suggestion(s) received from swarm.`, 'success');

    suggestions.forEach(s => this._addSuggestion(s));
  }

  /* ── Add a suggestion card ──────────────────────────── */
  _addSuggestion(text) {
    // Clear empty state on first suggestion
    if (this._suggestions.length === 0) {
      this._suggestList.innerHTML = '';
    }

    this._suggestions.push(text);
    this._sugCount.textContent = this._suggestions.length;

    const card = document.createElement('div');
    card.className = 'suggestion-card';
    card.style.animation = 'fadeSlideIn 0.3s ease forwards';
    card.innerHTML = `
      <div class="suggestion-label">AI Suggestion #${this._suggestions.length}</div>
      <div>${this._esc(text.slice(0, 400))}${text.length > 400 ? '…' : ''}</div>
    `;

    // Click to preview in editor (non-destructive: show at bottom)
    card.addEventListener('click', () => {
      this._editor.focus();
      const sel = this._editor.selectionStart;
      const val = this._editor.value;
      // Insert at cursor position
      this._editor.value = val.slice(0, sel) + text + val.slice(sel);
      this._updateCharCount();
      this._setStatus('Suggestion inserted at cursor.', 'info');

      // Highlight the card briefly
      card.style.borderColor = 'var(--accent-cyan)';
      setTimeout(() => { card.style.borderColor = ''; }, 1500);
    });

    this._suggestList.appendChild(card);

    // Auto-scroll suggestions list
    this._suggestList.scrollTop = this._suggestList.scrollHeight;
  }

  /* ── Helpers ─────────────────────────────────────────── */
  _updateCharCount() {
    const len = this._editor.value.length;
    this._charCount.textContent = `${len.toLocaleString()} char${len !== 1 ? 's' : ''}`;
  }

  _setStatus(msg, type = 'info') {
    const colors = {
      info:    'var(--text-muted)',
      success: 'var(--status-evolved)',
      warn:    'var(--log-warn)',
      error:   'var(--status-failed)',
    };
    this._statusEl.textContent = msg;
    this._statusEl.style.color = colors[type] || colors.info;
  }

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
  const root = document.getElementById('lore-root');
  if (!root) return;

  const loreView = new LoreView();
  loreView.mount(root);
});
