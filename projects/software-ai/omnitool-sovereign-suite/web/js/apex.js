/**
 * Module 3: Apex Secure Vault & Distraction-Free Workspace
 * SS4 Studios OmniTool Sovereign Suite
 */

window.ApexUI = {
  isInitialized: false,
  isUnlocked: false,
  notes: [],
  activeNoteId: null,
  clipboardTimer: null,

  async init() {
    await this.checkVaultState();
    this.startClipboardPolling();
  },

  async checkVaultState() {
    if (!window.eel) return;
    try {
      this.isInitialized = await eel.apex_is_initialized()();
      this.isUnlocked = await eel.apex_is_unlocked()();

      const lockTitle = document.getElementById('apex-lock-title');
      const lockDesc = document.getElementById('apex-lock-desc');
      const unlockBtn = document.getElementById('apex-btn-unlock');

      if (!this.isInitialized) {
        lockTitle.innerText = "Setup Sovereign Master Vault";
        lockDesc.innerText = "Create a master passphrase (min 6 chars) to initialize your local AES-256 encrypted vault.";
        unlockBtn.innerText = "Initialize Vault";
      } else if (this.isUnlocked) {
        this.showUnlockedWorkspace();
      } else {
        lockTitle.innerText = "Apex Secure Vault Locked";
        lockDesc.innerText = "Your vault is encrypted with AES-256-GCM. Enter your master passphrase to unlock.";
        unlockBtn.innerText = "Unlock Vault";
        this.showLockScreen();
      }
    } catch (e) {}
  },

  async unlockVault() {
    const input = document.getElementById('apex-passphrase-input');
    const status = document.getElementById('apex-lock-status');
    const pass = input.value;

    if (!pass || pass.length < 6) {
      status.innerText = "Passphrase must be at least 6 characters.";
      return;
    }
    status.innerText = "Decrypting vault...";

    try {
      let res;
      if (!this.isInitialized) {
        res = await eel.apex_initialize_vault(pass)();
        this.isInitialized = true;
      } else {
        res = await eel.apex_unlock_vault(pass)();
      }

      if (res.success) {
        this.isUnlocked = true;
        input.value = "";
        status.innerText = "";
        App.showToast("Vault Unlocked");
        await this.showUnlockedWorkspace();
      } else {
        status.innerText = res.error || "Authentication failed.";
      }
    } catch (e) {
      status.innerText = `Error: ${e}`;
    }
  },

  async lockVault() {
    await eel.apex_lock_vault()();
    this.isUnlocked = false;
    this.notes = [];
    this.activeNoteId = null;
    this.showLockScreen();
    App.showToast("Vault Locked");
  },

  showLockScreen() {
    document.getElementById('apex-vault-lock-screen').classList.remove('hidden');
    document.getElementById('apex-unlocked-workspace').classList.add('hidden');
  },

  async showUnlockedWorkspace() {
    document.getElementById('apex-vault-lock-screen').classList.add('hidden');
    document.getElementById('apex-unlocked-workspace').classList.remove('hidden');
    await this.loadNotes();
  },

  async loadNotes() {
    const res = await eel.apex_list_notes()();
    if (res.success) {
      this.notes = res.notes || [];
      this.renderNotesList();
      if (this.notes.length > 0) {
        this.selectNote(this.notes[0].id);
      } else {
        this.newNote();
      }
    }
  },

  renderNotesList(filterText = "") {
    const listEl = document.getElementById('apex-note-list');
    listEl.innerHTML = "";
    
    const filtered = this.notes.filter(n => {
      const q = filterText.toLowerCase();
      return n.title.toLowerCase().includes(q) || (n.content && n.content.toLowerCase().includes(q));
    });

    if (filtered.length === 0) {
      listEl.innerHTML = '<li class="empty-msg">No matching notes.</li>';
      return;
    }

    filtered.forEach(note => {
      const li = document.createElement('li');
      li.className = `note-list-item ${note.id === this.activeNoteId ? 'active' : ''}`;
      li.innerText = note.title || "Untitled Note";
      li.onclick = () => this.selectNote(note.id);
      listEl.appendChild(li);
    });
  },

  filterNotes() {
    const q = document.getElementById('apex-note-search').value;
    this.renderNotesList(q);
  },

  selectNote(id) {
    this.activeNoteId = id;
    const note = this.notes.find(n => n.id === id);
    if (!note) return;

    document.getElementById('apex-editor-title').value = note.title || "";
    document.getElementById('apex-editor-content').value = note.content || "";
    this.onContentChange();
    this.renderNotesList();
  },

  newNote() {
    this.activeNoteId = null;
    document.getElementById('apex-editor-title').value = "New Note";
    document.getElementById('apex-editor-content').value = "# New Note\n\nWrite your thoughts or secrets securely here...";
    this.onContentChange();
    this.saveCurrentNote();
  },

  async saveCurrentNote() {
    const title = document.getElementById('apex-editor-title').value || "Untitled";
    const content = document.getElementById('apex-editor-content').value || "";

    const res = await eel.apex_save_note(this.activeNoteId, title, content, "Notes", [])();
    if (res.success) {
      this.activeNoteId = res.note_id;
      App.showToast("Note Saved (Encrypted)");
      await this.loadNotes();
    }
  },

  async deleteCurrentNote() {
    if (!this.activeNoteId) return;
    if (!confirm("Are you sure you want to delete this note?")) return;

    await eel.apex_delete_note(this.activeNoteId)();
    App.showToast("Note Deleted");
    await this.loadNotes();
  },

  onContentChange() {
    const content = document.getElementById('apex-editor-content').value;
    const words = content.trim() ? content.trim().split(/\s+/).length : 0;
    const readMin = Math.ceil(words / 200);

    document.getElementById('apex-word-count').innerText = `${words} words`;
    document.getElementById('apex-read-time').innerText = `${readMin} min read`;

    // Render Live Markdown
    const previewEl = document.getElementById('apex-live-preview');
    previewEl.innerHTML = this.renderMarkdown(content);
  },

  renderMarkdown(text) {
    if (!text) return "";
    let html = text
      .replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;")
      // Headers
      .replace(/^### (.*$)/gim, '<h3>$1</h3>')
      .replace(/^## (.*$)/gim, '<h2>$1</h2>')
      .replace(/^# (.*$)/gim, '<h1>$1</h1>')
      // Bold & Italic
      .replace(/\*\*(.*?)\*\*/gim, '<strong>$1</strong>')
      .replace(/\*(.*?)\*/gim, '<em>$1</em>')
      // Code blocks
      .replace(/```([\s\S]*?)```/gim, '<pre><code>$1</code></pre>')
      .replace(/`([^`]+)`/gim, '<code>$1</code>')
      // Blockquotes
      .replace(/^\> (.*$)/gim, '<blockquote>$1</blockquote>')
      // Unordered lists
      .replace(/^\- (.*$)/gim, '<li>$1</li>')
      // Line breaks
      .replace(/\n$/gim, '<br />');

    return html;
  },

  toggleZenMode() {
    const layout = document.getElementById('apex-unlocked-workspace');
    const sidebar = document.querySelector('.notes-sidebar');
    if (sidebar.style.display === 'none') {
      sidebar.style.display = 'flex';
    } else {
      sidebar.style.display = 'none';
      App.showToast("Zen Mode Active - Press Zen Mode again to restore sidebar");
    }
  },

  // --- CLIPBOARD TRACKER ---
  startClipboardPolling() {
    this.pollClipboardOnce();
    // Poll every 3 seconds for new clipboard text
    if (!this.clipboardTimer) {
      this.clipboardTimer = setInterval(() => this.pollClipboardOnce(), 3000);
    }
  },

  async pollClipboardOnce() {
    if (!window.eel) return;
    try {
      const res = await eel.apex_poll_clipboard()();
      if (res.updated || !this._clipboardLoaded) {
        this._clipboardLoaded = true;
        this.renderClipboard();
      }
    } catch (e) {}
  },

  async renderClipboard() {
    const list = await eel.apex_get_clipboard_history()();
    const listEl = document.getElementById('apex-clipboard-list');
    listEl.innerHTML = "";

    if (!list || list.length === 0) {
      listEl.innerHTML = '<li class="empty-msg">No clipboard history tracked yet. Copy any text on your computer!</li>';
      return;
    }

    list.forEach(item => {
      const card = document.createElement('li');
      card.className = "clip-card";
      card.innerHTML = `
        <div class="clip-text" title="${this.escapeHtml(item.content)}">${this.escapeHtml(item.content)}</div>
        <div class="clip-actions">
          <span class="badge">${item.timestamp}</span>
          <button class="btn btn-xs ${item.is_pinned ? 'btn-primary' : 'btn-ghost'}" onclick="ApexUI.togglePin('${item.id}')">${item.is_pinned ? '📌 Pinned' : 'Pin'}</button>
          <button class="btn btn-xs btn-secondary" onclick="ApexUI.copyText('${item.id}')">Copy</button>
        </div>
      `;
      listEl.appendChild(card);
    });
  },

  async copyText(id) {
    const list = await eel.apex_get_clipboard_history()();
    const item = list.find(i => i.id === id);
    if (item) {
      await eel.apex_copy_to_clipboard(item.content)();
      App.showToast("Copied to Clipboard!");
    }
  },

  async togglePin(id) {
    await eel.apex_toggle_pin_clipboard(id)();
    this.renderClipboard();
  },

  async clearClipboard() {
    await eel.apex_clear_clipboard()();
    this.renderClipboard();
    App.showToast("Cleared Unpinned Clips");
  },

  escapeHtml(str) {
    return (str || "").replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");
  }
};
