/**
 * Module 5: System Telemetry & Hardware Hub Controller
 * SS4 Studios OmniTool Sovereign Suite
 */

window.TelemetryUI = {
  metricsTimer: null,
  serialTimer: null,
  isConnectedSerial: false,

  init() {
    this.startMetricsPolling();
    this.refreshNetwork();
    this.scanPorts();
  },

  startMetricsPolling() {
    this.fetchMetrics();
    if (!this.metricsTimer) {
      this.metricsTimer = setInterval(() => {
        if (window.App && window.App.activeTab === 'tab-telemetry') {
          this.fetchMetrics();
        }
      }, 2000);
    }
  },

  async fetchMetrics() {
    if (!window.eel) return;
    try {
      const data = await eel.tel_get_system_metrics()();
      if (!data) return;

      // CPU
      const cpuPct = Math.round(data.cpu.overall_percent);
      document.getElementById('tel-cpu-percent').innerText = `${cpuPct}%`;
      document.getElementById('tel-cpu-bar').style.width = `${cpuPct}%`;
      document.getElementById('tel-cpu-cores').innerText = `${data.cpu.physical_cores}P / ${data.cpu.logical_cores}L`;
      document.getElementById('tel-cpu-freq').innerText = `${data.cpu.frequency_mhz} MHz`;

      // Memory
      const ramPct = Math.round(data.memory.percent);
      document.getElementById('tel-ram-percent').innerText = `${ramPct}%`;
      document.getElementById('tel-ram-bar').style.width = `${ramPct}%`;
      document.getElementById('tel-ram-used').innerText = `${data.memory.used_gb} GB`;
      document.getElementById('tel-ram-total').innerText = `${data.memory.total_gb} GB`;

      // Disks
      const disksContainer = document.getElementById('tel-disks-container');
      if (disksContainer && data.disks) {
        disksContainer.innerHTML = "";
        data.disks.forEach(d => {
          const card = document.createElement('div');
          card.className = "disk-card";
          card.innerHTML = `
            <div class="disk-name">${d.device} (${d.mountpoint})</div>
            <div class="disk-info">${d.used_gb} GB used of ${d.total_gb} GB (${d.percent}%)</div>
            <div class="progress-bar-bg" style="margin-bottom:0;">
              <div class="progress-bar-fill gold-bar" style="width: ${d.percent}%"></div>
            </div>
          `;
          disksContainer.appendChild(card);
        });
      }

      // Top Processes
      const procsBody = document.getElementById('tel-procs-body');
      if (procsBody && data.top_processes) {
        let html = "";
        data.top_processes.forEach(p => {
          html += `
            <tr>
              <td><code>${p.pid}</code></td>
              <td><strong>${this.escapeHtml(p.name)}</strong></td>
              <td>${p.cpu_pct}%</td>
              <td>${p.mem_pct}%</td>
            </tr>
          `;
        });
        procsBody.innerHTML = html;
      }
    } catch (e) {}
  },

  // --- NETWORK DIAGNOSTICS ---
  async refreshNetwork() {
    if (!window.eel) return;
    try {
      const net = await eel.tel_get_network_diagnostics()();
      const listEl = document.getElementById('tel-adapters-list');
      listEl.innerHTML = "";

      if (!net.adapters || net.adapters.length === 0) {
        listEl.innerHTML = '<div class="empty-msg">No active network adapters found.</div>';
        return;
      }

      net.adapters.forEach(a => {
        const card = document.createElement('div');
        card.className = "card";
        card.style.padding = "12px";
        card.innerHTML = `
          <div style="font-weight:700; color:#fff; font-size:12px; margin-bottom:4px;">${this.escapeHtml(a.name)}</div>
          <div style="font-size:11px; color:var(--text-muted); font-family:var(--font-mono);">
            IPv4: <strong style="color:var(--accent-cyan);">${a.ipv4}</strong><br>
            MAC: ${a.mac}<br>
            Status: ${a.is_up ? '<span style="color:var(--success-green);">ONLINE</span>' : '<span style="color:var(--danger-red);">OFFLINE</span>'}
          </div>
        `;
        listEl.appendChild(card);
      });
    } catch (e) {}
  },

  async runPing() {
    const target = document.getElementById('tel-ping-target').value;
    const resBox = document.getElementById('tel-ping-result');
    resBox.className = "result-box";
    resBox.classList.remove('hidden');
    resBox.innerText = `Pinging ${target}...`;

    try {
      const res = await eel.tel_ping_host(target, 3)();
      if (res.success) {
        resBox.className = "result-box success";
        resBox.innerHTML = `&check; Ping to <strong>${res.target}</strong> successful.<br>Average Latency: <strong>${res.avg_latency_ms} ms</strong> | Packet Loss: <strong>${res.packet_loss_pct}%</strong>`;
      } else {
        resBox.className = "result-box error";
        resBox.innerText = `Ping Failed: ${res.error || 'Destination unreachable'}`;
      }
    } catch (e) {
      resBox.className = "result-box error";
      resBox.innerText = `Error: ${e}`;
    }
  },

  async testPort() {
    const host = document.getElementById('tel-port-host').value;
    const port = parseInt(document.getElementById('tel-port-num').value);
    const resBox = document.getElementById('tel-port-result');

    resBox.className = "result-box";
    resBox.classList.remove('hidden');
    resBox.innerText = `Testing port ${port} on ${host}...`;

    try {
      const res = await eel.tel_test_port(host, port)();
      resBox.className = `result-box ${res.is_open ? 'success' : 'error'}`;
      resBox.innerHTML = `Port <strong>${res.port}</strong> on <code>${res.host}</code>: <strong>${res.status}</strong> (${res.response_time_ms} ms)`;
    } catch (e) {
      resBox.className = "result-box error";
      resBox.innerText = `Error: ${e}`;
    }
  },

  // --- SERIAL HARDWARE HUB ---
  async scanPorts() {
    if (!window.eel) return;
    try {
      const ports = await eel.tel_list_serial_ports()();
      const select = document.getElementById('tel-serial-ports');
      select.innerHTML = "";

      if (!ports || ports.length === 0) {
        select.innerHTML = '<option value="">No COM ports detected</option>';
        return;
      }

      ports.forEach(p => {
        const opt = document.createElement('option');
        opt.value = p.device;
        opt.innerText = `${p.device} (${p.description || 'Serial Device'})`;
        select.appendChild(opt);
      });
    } catch (e) {}
  },

  async toggleConnect() {
    const btn = document.getElementById('tel-btn-connect');
    if (!this.isConnectedSerial) {
      const port = document.getElementById('tel-serial-ports').value;
      const baud = parseInt(document.getElementById('tel-serial-baud').value);
      if (!port) {
        alert("Please select a COM port.");
        return;
      }
      const res = await eel.tel_connect_serial(port, baud)();
      if (res.success) {
        this.isConnectedSerial = true;
        btn.innerText = "Disconnect";
        btn.className = "btn btn-danger btn-sm";
        App.showToast(`Connected to ${port}`);
        this.startSerialReader();
      } else {
        alert("Connection failed: " + res.error);
      }
    } else {
      await eel.tel_disconnect_serial()();
      this.isConnectedSerial = false;
      btn.innerText = "Connect";
      btn.className = "btn btn-primary btn-sm";
      App.showToast("Disconnected from serial port");
      if (this.serialTimer) clearInterval(this.serialTimer);
      this.readSerialLogs();
    }
  },

  startSerialReader() {
    if (this.serialTimer) clearInterval(this.serialTimer);
    this.serialTimer = setInterval(() => this.readSerialLogs(), 800);
  },

  async readSerialLogs() {
    if (!window.eel) return;
    try {
      const logs = await eel.tel_read_serial()();
      const container = document.getElementById('tel-serial-logs');
      if (logs && logs.length > 0) {
        container.innerHTML = logs.map(l => `<div class="log-line">${this.escapeHtml(l)}</div>`).join("");
        container.scrollTop = container.scrollHeight;
      }
    } catch (e) {}
  },

  async sendSerial() {
    const input = document.getElementById('tel-serial-cmd');
    const cmd = input.value.trim();
    if (!cmd) return;
    input.value = "";
    const res = await eel.tel_send_serial(cmd)();
    if (!res.success) {
      alert("Failed to send command: " + res.error);
    }
    this.readSerialLogs();
  },

  escapeHtml(str) {
    return (str || "").replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
  }
};
