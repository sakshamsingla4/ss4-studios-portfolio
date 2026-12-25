/**
 * Module 6: Plugin Architecture & Extension Manager Controller
 * SS4 Studios OmniTool Sovereign Suite
 * Architect: Saksham Singla
 * Brand: SS4 Studios
 */

window.PluginsUI = {
  activePluginId: null,

  init() {
    this.loadList();
  },

  async loadList() {
    const grid = document.getElementById('plugins-grid');
    if (!grid) return;

    if (!window.eel) {
      grid.innerHTML = '<div class="empty-msg">Eel bridge not initialized.</div>';
      return;
    }

    try {
      const plugins = await eel.plugin_list()();
      if (!plugins || plugins.length === 0) {
        grid.innerHTML = `
          <div class="empty-placeholder" style="grid-column: 1 / -1; padding: 40px 20px; text-align: center;">
            <div style="font-size: 3rem; margin-bottom: 12px;">🧩</div>
            <h4 style="color: #F8FAFC; margin-bottom: 8px;">No Plugins Installed Yet</h4>
            <p style="color: #94A3B8; max-width: 500px; margin: 0 auto 20px;">
              Download extensions from your website as <code>.zip</code> packages, then click <strong>"Install Plugin (.zip)"</strong> or drop them into the <code>plugins/</code> folder.
            </p>
            <button class="btn btn-primary" onclick="PluginsUI.installDialog()">
              <span class="icon">📦</span> Install Plugin (.zip)...
            </button>
          </div>
        `;
        return;
      }

      grid.innerHTML = plugins.map(p => {
        const isEnabled = p.enabled !== false;
        const icon = p.icon || '🧩';
        return `
          <div class="card glass plugin-card ${isEnabled ? '' : 'plugin-disabled'}">
            <div class="plugin-card-header">
              <div class="plugin-card-icon">${icon}</div>
              <div class="plugin-card-info">
                <div class="plugin-card-title-row">
                  <h4 class="plugin-card-name">${escapeHtml(p.name)}</h4>
                  <span class="plugin-ver-badge">v${escapeHtml(p.version || '1.0.0')}</span>
                </div>
                <div class="plugin-card-meta">
                  <span>By: <strong>${escapeHtml(p.author || 'SS4 Studios')}</strong></span>
                  <span class="plugin-cat-badge">${escapeHtml(p.category || 'Extension')}</span>
                </div>
              </div>
            </div>

            <p class="plugin-card-desc">${escapeHtml(p.description || 'No description provided.')}</p>

            <div class="plugin-card-actions">
              <div class="toggle-control">
                <input type="checkbox" id="toggle-${p.id}" ${isEnabled ? 'checked' : ''} onchange="PluginsUI.togglePlugin('${p.id}', this.checked)">
                <label for="toggle-${p.id}">${isEnabled ? 'Enabled' : 'Disabled'}</label>
              </div>
              <div class="btn-group-sm">
                <button class="btn btn-primary btn-sm" onclick="PluginsUI.launchPlugin('${p.id}')" ${!isEnabled ? 'disabled' : ''}>
                  <span class="icon">🚀</span> Launch
                </button>
                <button class="btn btn-ghost btn-sm btn-danger-hover" onclick="PluginsUI.deletePlugin('${p.id}', '${escapeHtml(p.name)}')">
                  <span class="icon">🗑️</span>
                </button>
              </div>
            </div>
          </div>
        `;
      }).join('');
    } catch (e) {
      grid.innerHTML = `<div class="result-box error">Failed to load plugins: ${e}</div>`;
    }
  },

  async installDialog() {
    if (!window.eel) return;
    try {
      App.showToast("Opening plugin file picker...");
      const res = await eel.plugin_install_dialog()();
      if (res && res.success) {
        App.showToast(res.message || "Plugin installed successfully!");
        this.loadList();
      } else if (res && !res.cancelled) {
        alert("Failed to install plugin: " + (res.error || "Unknown error"));
      }
    } catch (e) {
      alert("Plugin installation error: " + e);
    }
  },

  async openFolder() {
    if (!window.eel) return;
    try {
      const res = await eel.plugin_open_folder()();
      if (res && res.success) {
        App.showToast("Plugins directory opened in File Explorer");
      } else {
        alert("Could not open directory: " + (res.error || "Unknown error"));
      }
    } catch (e) {
      alert("Error opening directory: " + e);
    }
  },

  async togglePlugin(pluginId, enabled) {
    if (!window.eel) return;
    try {
      const res = await eel.plugin_toggle(pluginId, enabled)();
      if (res && res.success) {
        App.showToast(`Plugin ${enabled ? 'enabled' : 'disabled'}`);
        this.loadList();
      } else {
        alert("Failed to toggle plugin: " + (res.error || "Unknown"));
        this.loadList();
      }
    } catch (e) {
      alert("Error toggling plugin: " + e);
      this.loadList();
    }
  },

  async deletePlugin(pluginId, pluginName) {
    if (!confirm(`Are you sure you want to uninstall and delete '${pluginName}'?`)) {
      return;
    }
    if (!window.eel) return;
    try {
      const res = await eel.plugin_delete(pluginId)();
      if (res && res.success) {
        App.showToast("Plugin uninstalled");
        if (this.activePluginId === pluginId) {
          this.closePlugin();
        }
        this.loadList();
      } else {
        alert("Failed to uninstall plugin: " + (res.error || "Unknown"));
      }
    } catch (e) {
      alert("Error deleting plugin: " + e);
    }
  },

  async launchPlugin(pluginId) {
    if (!window.eel) return;
    try {
      const res = await eel.plugin_get_ui(pluginId)();
      if (!res || !res.success) {
        alert("Cannot launch plugin: " + (res ? res.error : "Unknown error"));
        return;
      }

      this.activePluginId = pluginId;
      const listView = document.getElementById('plugins-list-view');
      const runnerView = document.getElementById('plugin-runner-container');
      const runnerContent = document.getElementById('plugin-runner-content');
      const runnerTitle = document.getElementById('plugin-runner-title');
      const runnerAuthor = document.getElementById('plugin-runner-author');

      if (listView) listView.style.display = 'none';
      if (runnerView) runnerView.style.display = 'block';

      if (runnerTitle) runnerTitle.innerText = res.manifest.name || pluginId;
      if (runnerAuthor) runnerAuthor.innerText = `Created by: ${res.manifest.author || 'Community'}`;

      if (runnerContent) {
        runnerContent.innerHTML = res.html;
        // Dynamically execute embedded script tags
        const scripts = runnerContent.querySelectorAll('script');
        scripts.forEach(s => {
          const newScript = document.createElement('script');
          if (s.src) {
            newScript.src = s.src;
          } else {
            newScript.textContent = s.textContent;
          }
          document.body.appendChild(newScript);
        });
      }

      App.showToast(`Launched ${res.manifest.name}`);
    } catch (e) {
      alert("Error loading plugin interface: " + e);
    }
  },

  closePlugin() {
    this.activePluginId = null;
    const listView = document.getElementById('plugins-list-view');
    const runnerView = document.getElementById('plugin-runner-container');
    const runnerContent = document.getElementById('plugin-runner-content');

    if (runnerContent) runnerContent.innerHTML = '';
    if (runnerView) runnerView.style.display = 'none';
    if (listView) listView.style.display = 'block';
  }
};

function escapeHtml(str) {
  if (!str) return '';
  return String(str)
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/'/g, '&#039;');
}
