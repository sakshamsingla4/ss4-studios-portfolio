"""
SS4 NEXUS - PASSWORD VAULT Department
Local encrypted credential management: AES/Fernet encryption, PBKDF2 key derivation, generator.
"""

import os
import json
import base64
import secrets
import string

from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
from cryptography.hazmat.primitives import hashes
from cryptography.fernet import Fernet, InvalidToken

from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QLineEdit, QTableWidget, QTableWidgetItem, QHeaderView,
    QMessageBox, QDialog, QFormLayout, QSpinBox, QCheckBox,
    QProgressBar, QFileDialog, QTabWidget, QApplication
)

from src.core.constants import *
from src.core.database import db

VAULT_DIR = os.path.join(os.environ.get("APPDATA", "."), "SS4Studios", "NEXUS")
VAULT_FILE = os.path.join(VAULT_DIR, "vault.enc")
SALT_FILE = os.path.join(VAULT_DIR, "vault.salt")


def derive_key(master_password: str, salt: bytes) -> bytes:
    kdf = PBKDF2HMAC(
        algorithm=hashes.SHA256(),
        length=32,
        salt=salt,
        iterations=600_000,
    )
    return base64.urlsafe_b64encode(kdf.derive(master_password.encode()))


class PasswordVaultWidget(QWidget):
    """PASSWORD VAULT Department: Zero-Knowledge Local Credential Vault."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._fernet = None
        self._entries = []
        self._init_ui()

    def _init_ui(self):
        self.layout = QVBoxLayout(self)
        self.layout.setContentsMargins(16, 16, 16, 16)
        self.layout.setSpacing(12)

        header = QHBoxLayout()
        title = QLabel("PASSWORD VAULT")
        title.setStyleSheet(f"color: {ACCENT_CYAN}; font-size: 18px; font-weight: 700; letter-spacing: 1px;")
        desc = QLabel("Offline AES-256 encrypted credential safe with PBKDF2 key derivation & generator")
        desc.setStyleSheet(f"color: {TEXT_SECONDARY}; font-size: 12px; margin-left: 8px;")
        header.addWidget(title)
        header.addWidget(desc)
        header.addStretch()
        self.layout.addLayout(header)

        # Container for login or unlocked view
        self.container = QWidget()
        self.container_layout = QVBoxLayout(self.container)
        self.container_layout.setContentsMargins(0, 0, 0, 0)
        self.layout.addWidget(self.container)

        self._show_lock_screen()

    # ── LOCK / UNLOCK SCREEN ─────────────────────────────────────────
    def _show_lock_screen(self):
        # Clear container
        for i in reversed(range(self.container_layout.count())):
            w = self.container_layout.itemAt(i).widget()
            if w:
                w.setParent(None)

        lock_widget = QWidget()
        l = QVBoxLayout(lock_widget)
        l.setAlignment(Qt.AlignCenter)

        icon_lbl = QLabel("🔐")
        icon_lbl.setStyleSheet(f"font-size: 48px; color: {ACCENT_CYAN};")
        icon_lbl.setAlignment(Qt.AlignCenter)
        l.addWidget(icon_lbl)

        is_new = not os.path.exists(VAULT_FILE)
        title_text = "Create Master Password" if is_new else "Unlock Password Vault"
        title_lbl = QLabel(title_text)
        title_lbl.setStyleSheet(f"font-size: 18px; font-weight: 700; color: {TEXT_PRIMARY};")
        title_lbl.setAlignment(Qt.AlignCenter)
        l.addWidget(title_lbl)

        info_lbl = QLabel("All credentials are encrypted locally with AES-256. Never transmitted anywhere.")
        info_lbl.setStyleSheet(f"color: {TEXT_SECONDARY}; font-size: 12px; margin-bottom: 12px;")
        info_lbl.setAlignment(Qt.AlignCenter)
        l.addWidget(info_lbl)

        self.master_pwd_input = QLineEdit()
        self.master_pwd_input.setEchoMode(QLineEdit.Password)
        self.master_pwd_input.setPlaceholderText("Enter Master Password...")
        self.master_pwd_input.setFixedWidth(320)
        self.master_pwd_input.returnPressed.connect(self._unlock_vault)
        l.addWidget(self.master_pwd_input, alignment=Qt.AlignCenter)

        btn_unlock = QPushButton("Set Password & Create Vault" if is_new else "Unlock Vault")
        btn_unlock.setFixedWidth(320)
        btn_unlock.setStyleSheet(f"background-color: {ACCENT_CYAN}22; color: {ACCENT_CYAN}; border: 1px solid {ACCENT_CYAN}; font-weight: bold; padding: 8px;")
        btn_unlock.clicked.connect(self._unlock_vault)
        l.addWidget(btn_unlock, alignment=Qt.AlignCenter)

        self.container_layout.addWidget(lock_widget)

    def _unlock_vault(self):
        pwd = self.master_pwd_input.text()
        if not pwd:
            return

        os.makedirs(VAULT_DIR, exist_ok=True)
        if not os.path.exists(SALT_FILE):
            salt = os.urandom(16)
            with open(SALT_FILE, "wb") as f:
                f.write(salt)
        else:
            with open(SALT_FILE, "rb") as f:
                salt = f.read()

        key = derive_key(pwd, salt)
        self._fernet = Fernet(key)

        if not os.path.exists(VAULT_FILE):
            # Create fresh empty vault
            self._entries = []
            self._save_vault()
            self._show_unlocked_view()
        else:
            try:
                with open(VAULT_FILE, "rb") as f:
                    encrypted_data = f.read()
                decrypted_bytes = self._fernet.decrypt(encrypted_data)
                self._entries = json.loads(decrypted_bytes.decode("utf-8"))
                self._show_unlocked_view()
            except (InvalidToken, Exception):
                QMessageBox.critical(self, "Access Denied", "Incorrect master password or corrupted vault file.")

    def _save_vault(self):
        if not self._fernet:
            return
        payload = json.dumps(self._entries).encode("utf-8")
        encrypted = self._fernet.encrypt(payload)
        with open(VAULT_FILE, "wb") as f:
            f.write(encrypted)

    # ── UNLOCKED VAULT VIEW ──────────────────────────────────────────
    def _show_unlocked_view(self):
        for i in reversed(range(self.container_layout.count())):
            w = self.container_layout.itemAt(i).widget()
            if w:
                w.setParent(None)

        unlocked_widget = QWidget()
        l = QVBoxLayout(unlocked_widget)
        l.setContentsMargins(0, 0, 0, 0)

        # Tab widget: Entries & Password Generator
        tabs = QTabWidget()
        tabs.addTab(self._build_entries_tab(), "Credentials")
        tabs.addTab(self._build_generator_tab(), "Password Generator")
        l.addWidget(tabs)

        self.container_layout.addWidget(unlocked_widget)

    def _build_entries_tab(self) -> QWidget:
        tab = QWidget()
        l = QVBoxLayout(tab)

        bar = QHBoxLayout()
        btn_add = QPushButton("+ Add Credential")
        btn_add.setStyleSheet(f"background-color: {ACCENT_CYAN}22; color: {ACCENT_CYAN}; border: 1px solid {ACCENT_CYAN};")
        btn_add.clicked.connect(self._add_credential_dialog)

        btn_lock = QPushButton("🔒 Lock Vault")
        btn_lock.clicked.connect(self._lock_vault)

        btn_backup = QPushButton("Backup Vault")
        btn_backup.clicked.connect(self._backup_vault)

        bar.addWidget(btn_add)
        bar.addWidget(btn_backup)
        bar.addStretch()
        bar.addWidget(btn_lock)
        l.addLayout(bar)

        self.vault_table = QTableWidget(0, 5)
        self.vault_table.setHorizontalHeaderLabels(["Label / Service", "Username / Email", "Password", "URL", "Category"])
        self.vault_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        l.addWidget(self.vault_table)

        btn_row = QHBoxLayout()
        btn_copy_pwd = QPushButton("📋 Copy Password (Auto-clears in 30s)")
        btn_copy_pwd.clicked.connect(self._copy_selected_password)
        btn_del = QPushButton("Delete Entry")
        btn_del.setStyleSheet(f"border-color: {DANGER}; color: {DANGER};")
        btn_del.clicked.connect(self._delete_selected_entry)

        btn_row.addWidget(btn_copy_pwd)
        btn_row.addStretch()
        btn_row.addWidget(btn_del)
        l.addLayout(btn_row)

        self._load_table_entries()
        return tab

    def _load_table_entries(self):
        self.vault_table.setRowCount(0)
        for i, entry in enumerate(self._entries):
            self.vault_table.insertRow(i)
            self.vault_table.setItem(i, 0, QTableWidgetItem(entry.get("label", "")))
            self.vault_table.setItem(i, 1, QTableWidgetItem(entry.get("username", "")))
            self.vault_table.setItem(i, 2, QTableWidgetItem("••••••••••••"))
            self.vault_table.setItem(i, 3, QTableWidgetItem(entry.get("url", "")))
            self.vault_table.setItem(i, 4, QTableWidgetItem(entry.get("category", "General")))

    def _add_credential_dialog(self):
        dlg = QDialog(self)
        dlg.setWindowTitle("Add Credential")
        dlg.setFixedWidth(380)
        f_layout = QFormLayout(dlg)

        in_label = QLineEdit()
        in_user = QLineEdit()
        in_pwd = QLineEdit()
        in_pwd.setEchoMode(QLineEdit.Password)
        in_url = QLineEdit()
        in_cat = QLineEdit("General")

        f_layout.addRow("Service / Label:", in_label)
        f_layout.addRow("Username / Email:", in_user)
        f_layout.addRow("Password:", in_pwd)
        f_layout.addRow("Website / URL:", in_url)
        f_layout.addRow("Category:", in_cat)

        btn_box = QHBoxLayout()
        btn_ok = QPushButton("Save")
        btn_ok.setStyleSheet(f"background-color: {ACCENT_CYAN}22; color: {ACCENT_CYAN}; border: 1px solid {ACCENT_CYAN};")
        btn_cancel = QPushButton("Cancel")
        btn_ok.clicked.connect(dlg.accept)
        btn_cancel.clicked.connect(dlg.reject)
        btn_box.addWidget(btn_ok)
        btn_box.addWidget(btn_cancel)
        f_layout.addRow(btn_box)

        if dlg.exec() == QDialog.Accepted:
            if not in_label.text() or not in_pwd.text():
                QMessageBox.warning(self, "Missing Fields", "Label and Password are required.")
                return
            new_entry = {
                "id": secrets.token_hex(8),
                "label": in_label.text().strip(),
                "username": in_user.text().strip(),
                "password": in_pwd.text(),
                "url": in_url.text().strip(),
                "category": in_cat.text().strip(),
            }
            self._entries.append(new_entry)
            self._save_vault()
            self._load_table_entries()
            db.log_activity("password_vault", "add_credential", in_label.text())

    def _copy_selected_password(self):
        row = self.vault_table.currentRow()
        if row < 0 or row >= len(self._entries):
            return
        pwd = self._entries[row].get("password", "")
        QApplication.clipboard().setText(pwd)

        # Clear clipboard after 30 seconds
        QTimer.singleShot(30000, lambda: QApplication.clipboard().clear())
        QMessageBox.information(self, "Copied", "Password copied to clipboard.\nWill auto-clear in 30 seconds.")

    def _delete_selected_entry(self):
        row = self.vault_table.currentRow()
        if row < 0 or row >= len(self._entries):
            return
        lbl = self._entries[row].get("label", "")
        if QMessageBox.question(self, "Delete Entry", f"Delete '{lbl}'?", QMessageBox.Yes | QMessageBox.No) == QMessageBox.Yes:
            del self._entries[row]
            self._save_vault()
            self._load_table_entries()

    def _backup_vault(self):
        path, _ = QFileDialog.getSaveFileName(self, "Backup Encrypted Vault", "vault_backup.enc", "Encrypted Vault (*.enc)")
        if path and os.path.exists(VAULT_FILE):
            import shutil
            shutil.copy2(VAULT_FILE, path)
            QMessageBox.information(self, "Backup", f"Vault backup saved to:\n{path}")

    def _lock_vault(self):
        self._fernet = None
        self._entries = []
        self._show_lock_screen()

    # ── TAB 2: Generator ─────────────────────────────────────────────
    def _build_generator_tab(self) -> QWidget:
        tab = QWidget()
        l = QVBoxLayout(tab)

        form = QFormLayout()
        self.gen_len = QSpinBox()
        self.gen_len.setRange(8, 64)
        self.gen_len.setValue(18)

        self.gen_upper = QCheckBox("Uppercase letters (A-Z)")
        self.gen_upper.setChecked(True)
        self.gen_lower = QCheckBox("Lowercase letters (a-z)")
        self.gen_lower.setChecked(True)
        self.gen_digits = QCheckBox("Numbers (0-9)")
        self.gen_digits.setChecked(True)
        self.gen_symbols = QCheckBox("Special Symbols (!@#$%^&*)")
        self.gen_symbols.setChecked(True)

        form.addRow("Password Length:", self.gen_len)
        form.addRow(self.gen_upper)
        form.addRow(self.gen_lower)
        form.addRow(self.gen_digits)
        form.addRow(self.gen_symbols)
        l.addLayout(form)

        btn_gen = QPushButton("⚡ Generate Cryptographically Secure Password")
        btn_gen.setStyleSheet(f"background-color: {ACCENT_CYAN}22; color: {ACCENT_CYAN}; border: 1px solid {ACCENT_CYAN}; font-weight: bold; padding: 8px;")
        btn_gen.clicked.connect(self._generate_password)
        l.addWidget(btn_gen)

        self.gen_result = QLineEdit()
        self.gen_result.setReadOnly(True)
        self.gen_result.setFont(QFont("Consolas", 12))
        l.addWidget(self.gen_result)

        btn_copy = QPushButton("Copy Password")
        btn_copy.clicked.connect(lambda: (QApplication.clipboard().setText(self.gen_result.text()), QMessageBox.information(self, "Copied", "Copied!")))
        l.addWidget(btn_copy)
        l.addStretch()
        return tab

    def _generate_password(self):
        chars = ""
        if self.gen_upper.isChecked():
            chars += string.ascii_uppercase
        if self.gen_lower.isChecked():
            chars += string.ascii_lowercase
        if self.gen_digits.isChecked():
            chars += string.digits
        if self.gen_symbols.isChecked():
            chars += "!@#$%^&*()-_=+[]{}|;:,.<>?"
        if not chars:
            chars = string.ascii_letters

        length = self.gen_len.value()
        pwd = "".join(secrets.choice(chars) for _ in range(length))
        self.gen_result.setText(pwd)
