/**
 * Module 4: DevForge Code & Utility Sandbox Controller
 * SS4 Studios OmniTool Sovereign Suite
 */

window.DevForgeUI = {
  presets: {
    email: { pattern: "([a-zA-Z0-9_.+-]+)@([a-zA-Z0-9-]+\\.[a-zA-Z0-9-.]+)", flags: "gm" },
    url: { pattern: "https?:\\/\\/(www\\.)?[-a-zA-Z0-9@:%._\\+~#=]{1,256}\\.[a-zA-Z0-9()]{1,6}\\b([-a-zA-Z0-9()@:%_\\+.~#?&//=]*)", flags: "gm" },
    ipv4: { pattern: "\\b(?:(?:25[0-5]|2[0-4][0-9]|[01]?[0-9][0-9]?)\\.){3}(?:25[0-5]|2[0-4][0-9]|[01]?[0-9][0-9]?)\\b", flags: "g" },
    phone: { pattern: "(\\+?\\d{1,3}[- ]?)?\\(?\\d{3}\\)?[- ]?\\d{3}[- ]?\\d{4}", flags: "gm" },
    uuid: { pattern: "[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}", flags: "gi" },
    hex: { pattern: "#([A-Fa-f0-9]{6}|[A-Fa-f0-9]{3})", flags: "g" }
  },

  snippets: [],

  init() {
    this.runRegex();
    this.loadSnippets();
  },

  // --- REGEX TESTER ---
  setPattern(key) {
    const p = this.presets[key];
    if (p) {
      document.getElementById('df-regex-pattern').value = p.pattern;
      document.getElementById('df-regex-flags').value = p.flags;
      this.runRegex();
    }
  },

  async runRegex() {
    if (!window.eel) return;
    const pattern = document.getElementById('df-regex-pattern').value;
    const flags = document.getElementById('df-regex-flags').value;
    const text = document.getElementById('df-regex-text').value;

    const countEl = document.getElementById('df-regex-count');
    const statusEl = document.getElementById('df-regex-status');
    const listEl = document.getElementById('df-regex-matches-list');

    try {
      const res = await eel.df_test_regex(pattern, text, flags)();
      if (!res.valid) {
        statusEl.innerText = `Error: ${res.error}`;
        statusEl.className = "status-indicator text-danger";
        countEl.innerText = "0";
        listEl.innerHTML = '<div class="empty-msg">Invalid Regular Expression syntax.</div>';
        return;
      }

      statusEl.innerText = "Pattern Valid";
      statusEl.className = "status-indicator highlight-cyan";
      countEl.innerText = res.match_count;
      listEl.innerHTML = "";

      if (res.match_count === 0) {
        listEl.innerHTML = '<div class="empty-msg">No matches found in sample text.</div>';
        return;
      }

      res.matches.forEach((m, idx) => {
        const item = document.createElement('div');
        item.className = "match-item";
        let groupsStr = m.groups && m.groups.length > 0 ? ` | Groups: [${m.groups.join(', ')}]` : '';
        item.innerHTML = `<strong>#${idx + 1}</strong> [${m.start}:${m.end}] <code>${this.escapeHtml(m.match)}</code>${this.escapeHtml(groupsStr)}`;
        listEl.appendChild(item);
      });
    } catch (e) {
      statusEl.innerText = `Error: ${e}`;
    }
  },

  // --- JSON & YAML ---
  async formatJson(indent = 2) {
    const input = document.getElementById('df-json-input').value;
    const status = document.getElementById('df-json-status');
    const out = document.getElementById('df-json-output');

    const res = await eel.df_format_json(input, indent)();
    if (res.valid) {
      out.value = res.formatted;
      status.innerText = `Valid JSON (${res.size} bytes)`;
      status.style.color = "var(--success-green)";
      App.showToast("JSON Formatted");
    } else {
      out.value = "";
      status.innerText = `JSON Syntax Error: ${res.error}`;
      status.style.color = "var(--danger-red)";
    }
  },

  async minifyJson() {
    await this.formatJson(0);
  },

  async formatYaml() {
    const input = document.getElementById('df-json-input').value;
    const status = document.getElementById('df-json-status');
    const out = document.getElementById('df-json-output');

    const res = await eel.df_format_yaml(input)();
    if (res.valid) {
      out.value = res.formatted;
      status.innerText = `Valid YAML (${res.size} bytes)`;
      status.style.color = "var(--success-green)";
      App.showToast("YAML Formatted");
    } else {
      out.value = "";
      status.innerText = `YAML Error: ${res.error}`;
      status.style.color = "var(--danger-red)";
    }
  },

  async jsonToYaml() {
    const input = document.getElementById('df-json-input').value;
    const status = document.getElementById('df-json-status');
    const out = document.getElementById('df-json-output');

    const res = await eel.df_json_to_yaml(input)();
    if (res.success) {
      out.value = res.result;
      status.innerText = "Converted to YAML successfully";
      status.style.color = "var(--accent-cyan)";
      App.showToast("Converted JSON to YAML");
    } else {
      status.innerText = `Conversion Error: ${res.error}`;
      status.style.color = "var(--danger-red)";
    }
  },

  async yamlToJson() {
    const input = document.getElementById('df-json-input').value;
    const status = document.getElementById('df-json-status');
    const out = document.getElementById('df-json-output');

    const res = await eel.df_yaml_to_json(input, 2)();
    if (res.success) {
      out.value = res.result;
      status.innerText = "Converted to JSON successfully";
      status.style.color = "var(--accent-cyan)";
      App.showToast("Converted YAML to JSON");
    } else {
      status.innerText = `Conversion Error: ${res.error}`;
      status.style.color = "var(--danger-red)";
    }
  },

  // --- SQL SANDBOX ---
  setQuery(sql) {
    document.getElementById('df-sql-query').value = sql;
    this.executeSql();
  },

  async executeSql() {
    const query = document.getElementById('df-sql-query').value;
    const timeEl = document.getElementById('df-sql-time');
    const tableWrap = document.getElementById('df-sql-table-wrap');

    timeEl.innerText = "Executing...";

    try {
      const res = await eel.df_execute_sql(query)();
      timeEl.innerText = `${res.execution_time_ms} ms (${res.row_count || 0} rows)`;

      if (!res.success) {
        tableWrap.innerHTML = `<div class="result-box error" style="margin:10px;">SQL Error: ${this.escapeHtml(res.error)}</div>`;
        return;
      }

      if (!res.columns || res.columns.length === 0) {
        tableWrap.innerHTML = '<div class="empty-msg">Query completed with no rows returned.</div>';
        return;
      }

      let html = '<table class="sovereign-table"><thead><tr>';
      res.columns.forEach(col => {
        html += `<th>${this.escapeHtml(col)}</th>`;
      });
      html += '</tr></thead><tbody>';

      res.rows.forEach(row => {
        html += '<tr>';
        row.forEach(val => {
          html += `<td>${this.escapeHtml(val !== null ? String(val) : 'NULL')}</td>`;
        });
        html += '</tr>';
      });
      html += '</tbody></table>';

      tableWrap.innerHTML = html;
      App.showToast("Query Executed");
    } catch (e) {
      tableWrap.innerHTML = `<div class="result-box error">Error: ${e}</div>`;
    }
  },

  async resetSqlDb() {
    await eel.df_reset_sql()();
    App.showToast("SQLite Database Reset to Seed State");
    this.setQuery("SELECT * FROM users;");
  },

  // --- SNIPPET VAULT ---
  async loadSnippets() {
    this.snippets = await eel.df_list_snippets()();
    this.renderSnippets();
  },

  renderSnippets(query = "") {
    const grid = document.getElementById('df-snippet-grid');
    grid.innerHTML = "";

    const filtered = this.snippets.filter(s => {
      const q = query.toLowerCase();
      return s.title.toLowerCase().includes(q) || s.language.toLowerCase().includes(q) || s.tags.some(t => t.toLowerCase().includes(q));
    });

    if (filtered.length === 0) {
      grid.innerHTML = '<div class="empty-msg">No snippets found.</div>';
      return;
    }

    filtered.forEach(s => {
      const card = document.createElement('div');
      card.className = "snippet-card";
      card.innerHTML = `
        <div class="snippet-card-top">
          <span class="snippet-title">${this.escapeHtml(s.title)}</span>
          <span class="snippet-lang-tag">${this.escapeHtml(s.language)}</span>
        </div>
        <div class="snippet-code-box"><pre>${this.escapeHtml(s.code)}</pre></div>
        <div style="display:flex; justify-content:space-between; align-items:center;">
          <button class="btn btn-xs btn-primary" onclick="DevForgeUI.copySnippetCode('${s.id}')">Copy Code</button>
          <button class="btn btn-xs btn-ghost text-danger" onclick="DevForgeUI.deleteSnippet('${s.id}')">&times;</button>
        </div>
      `;
      grid.appendChild(card);
    });
  },

  filterSnippets() {
    const q = document.getElementById('df-snippet-search').value;
    this.renderSnippets(q);
  },

  openAddSnippetModal() {
    document.getElementById('modal-add-snippet').classList.remove('hidden');
  },
  closeAddSnippetModal() {
    document.getElementById('modal-add-snippet').classList.add('hidden');
  },
  async saveSnippet() {
    const title = document.getElementById('modal-snip-title').value.trim();
    const lang = document.getElementById('modal-snip-lang').value;
    const tags = document.getElementById('modal-snip-tags').value.split(',').map(t => t.trim()).filter(Boolean);
    const code = document.getElementById('modal-snip-code').value;

    if (!title || !code) {
      alert("Please enter title and code.");
      return;
    }

    await eel.df_add_snippet(title, lang, code, tags)();
    this.closeAddSnippetModal();
    App.showToast("Snippet Added");
    await this.loadSnippets();
  },
  async deleteSnippet(id) {
    await eel.df_delete_snippet(id)();
    App.showToast("Snippet Removed");
    await this.loadSnippets();
  },
  async copySnippetCode(id) {
    const snip = this.snippets.find(s => s.id === id);
    if (snip && window.eel) {
      await eel.apex_copy_to_clipboard(snip.code)();
      App.showToast("Snippet Copied!");
    }
  },

  escapeHtml(str) {
    return (str || "").replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
  }
};
