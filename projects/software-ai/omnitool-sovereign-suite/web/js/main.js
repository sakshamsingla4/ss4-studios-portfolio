/**
 * SS4 Studios OmniTool Sovereign Suite - Master UI Router & Shared Utilities
 * Architect: Saksham Singla
 * Brand: SS4 Studios
 */

window.App = {
  activeTab: 'tab-papertrail',

  init() {
    this.bindTabNavigation();
    this.bindSubTabNavigation();
    
    // Initialize Subsystems
    if (window.PaperTrailUI) PaperTrailUI.init();
    if (window.MediaForgeUI) MediaForgeUI.init();
    if (window.ApexUI) ApexUI.init();
    if (window.DevForgeUI) DevForgeUI.init();
    if (window.TelemetryUI) TelemetryUI.init();
    if (window.PluginsUI) PluginsUI.init();

    this.showToast("SS4 Studios OmniTool Sovereign Suite Initialized");
  },

  bindTabNavigation() {
    document.querySelectorAll('.sidebar .nav-item').forEach(btn => {
      btn.addEventListener('click', () => {
        document.querySelectorAll('.sidebar .nav-item').forEach(b => b.classList.remove('active'));
        document.querySelectorAll('.tab-panel').forEach(panel => panel.classList.remove('active'));
        
        btn.classList.add('active');
        const tabId = btn.getAttribute('data-tab');
        const targetPanel = document.getElementById(tabId);
        if (targetPanel) {
          targetPanel.classList.add('active');
          this.activeTab = tabId;
        }
      });
    });
  },

  bindSubTabNavigation() {
    document.querySelectorAll('.sub-tab').forEach(btn => {
      btn.addEventListener('click', () => {
        const parentContainer = btn.closest('.tab-panel');
        if (!parentContainer) return;

        parentContainer.querySelectorAll('.sub-tab').forEach(b => b.classList.remove('active'));
        parentContainer.querySelectorAll('.subtab-content').forEach(c => c.classList.remove('active'));

        btn.classList.add('active');
        const subId = btn.getAttribute('data-sub');
        const targetContent = document.getElementById(subId);
        if (targetContent) targetContent.classList.add('active');
      });
    });
  },

  showToast(message, duration = 3000) {
    const container = document.getElementById('toast-container');
    if (!container) return;

    const toast = document.createElement('div');
    toast.className = 'toast';
    toast.innerText = message;
    container.appendChild(toast);

    setTimeout(() => {
      toast.style.opacity = '0';
      setTimeout(() => toast.remove(), 300);
    }, duration);
  }
};

document.addEventListener('DOMContentLoaded', () => {
  window.App.init();
});
