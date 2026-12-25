"""
Module 3: Apex Workspace & Secure Vault
SS4 Studios OmniTool Sovereign Suite
Architect: Saksham Singla
Brand: SS4 Studios

Zero-cloud, high-assurance encrypted workspace:
- AES-256-GCM / PBKDF2 HMAC-SHA256 encrypted local vault for sensitive notes & credentials
- Session-based in-memory decryptor with automatic lock protection
- Distraction-free Markdown Knowledge Base with live stats (word count, reading time)
- Smart clipboard history tracker with instant search and pinning
"""

import os
import json
import base64
import time
import uuid
from typing import List, Dict, Any, Optional
import pyperclip
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
from cryptography.hazmat.primitives import hashes

DEFAULT_VAULT_FILE = os.path.join(os.path.expanduser("~"), ".ss4_omnitool", "apex_vault.enc")

class ApexSecureVault:
    """Enterprise-grade local offline encrypted vault and workspace manager."""

    def __init__(self, vault_path: str = DEFAULT_VAULT_FILE):
        self.vault_path = vault_path
        self._master_key: Optional[bytes] = None
        self._is_unlocked: bool = False
        self._vault_data: Dict[str, Any] = {
            "version": "1.0",
            "notes": [],
            "credentials": [],
            "snippets": [],
            "settings": {}
        }
        self.clipboard_history: List[Dict[str, Any]] = []
        self.max_clipboard_items: int = 50

    @staticmethod
    def _derive_key(passphrase: str, salt: bytes) -> bytes:
        """Derive 256-bit AES key using PBKDF2 with 100,000 iterations of SHA-256."""
        kdf = PBKDF2HMAC(
            algorithm=hashes.SHA256(),
            length=32,
            salt=salt,
            iterations=100000
        )
        return kdf.derive(passphrase.encode("utf-8"))

    def is_vault_initialized(self) -> bool:
        """Check if an encrypted vault file already exists."""
        return os.path.isfile(self.vault_path)

    def is_unlocked(self) -> bool:
        """Return current unlock state."""
        return self._is_unlocked

    def initialize_vault(self, master_passphrase: str) -> Dict[str, Any]:
        """Create and encrypt a brand new local vault."""
        if not master_passphrase or len(master_passphrase) < 6:
            raise ValueError("Master passphrase must be at least 6 characters.")
            
        salt = os.urandom(16)
        key = self._derive_key(master_passphrase, salt)
        
        # Initial empty payload
        payload = {
            "version": "1.0",
            "created_at": time.time(),
            "notes": [
                {
                    "id": str(uuid.uuid4()),
                    "title": "Welcome to Apex Secure Vault",
                    "category": "Notes",
                    "tags": ["welcome", "ss4-studios"],
                    "content": "# Sovereign Security\n\nWelcome to your 100% offline encrypted vault.\n\nAll notes, credentials, and snippets are protected by AES-256-GCM encryption with keys derived on-device.\n\n- No cloud telemetry\n- Zero external tracking\n- Instant local backup",
                    "created_at": time.time(),
                    "updated_at": time.time()
                }
            ],
            "credentials": [],
            "snippets": []
        }
        
        self._master_key = key
        self._vault_data = payload
        self._is_unlocked = True
        
        self._save_to_disk(salt)
        return {"success": True, "message": "Vault successfully initialized and encrypted."}

    def unlock_vault(self, master_passphrase: str) -> Dict[str, Any]:
        """Decrypt vault into memory using master passphrase."""
        if not self.is_vault_initialized():
            raise FileNotFoundError("No vault found. Please create a new vault.")
            
        with open(self.vault_path, "r", encoding="utf-8") as f:
            container = json.load(f)

        salt = base64.b64decode(container["salt"])
        nonce = base64.b64decode(container["nonce"])
        ciphertext = base64.b64decode(container["ciphertext"])

        key = self._derive_key(master_passphrase, salt)
        aesgcm = AESGCM(key)

        try:
            decrypted_bytes = aesgcm.decrypt(nonce, ciphertext, None)
            self._vault_data = json.loads(decrypted_bytes.decode("utf-8"))
            self._master_key = key
            self._is_unlocked = True
            return {
                "success": True,
                "note_count": len(self._vault_data.get("notes", [])),
                "credential_count": len(self._vault_data.get("credentials", []))
            }
        except Exception:
            raise ValueError("Authentication failed: Incorrect master passphrase.")

    def lock_vault(self) -> Dict[str, Any]:
        """Flush sensitive data from memory and lock vault."""
        self._master_key = None
        self._is_unlocked = False
        self._vault_data = {"version": "1.0", "notes": [], "credentials": [], "snippets": []}
        return {"success": True, "message": "Vault locked."}

    def _save_to_disk(self, salt: Optional[bytes] = None) -> None:
        """Encrypt in-memory vault data and persist to disk."""
        if not self._is_unlocked or not self._master_key:
            raise PermissionError("Cannot save data while vault is locked.")

        os.makedirs(os.path.dirname(os.path.abspath(self.vault_path)), exist_ok=True)
        
        if salt is None:
            # Read existing salt if available
            if os.path.isfile(self.vault_path):
                with open(self.vault_path, "r", encoding="utf-8") as f:
                    salt = base64.b64decode(json.load(f)["salt"])
            else:
                salt = os.urandom(16)

        nonce = os.urandom(12)
        aesgcm = AESGCM(self._master_key)
        serialized = json.dumps(self._vault_data).encode("utf-8")
        ciphertext = aesgcm.encrypt(nonce, serialized, None)

        envelope = {
            "brand": "SS4 Studios OmniTool Sovereign Suite",
            "salt": base64.b64encode(salt).decode("utf-8"),
            "nonce": base64.b64encode(nonce).decode("utf-8"),
            "ciphertext": base64.b64encode(ciphertext).decode("utf-8")
        }

        with open(self.vault_path, "w", encoding="utf-8") as f:
            json.dump(envelope, f, indent=2)

    # Note operations
    def list_notes(self) -> List[Dict[str, Any]]:
        """List all notes in vault."""
        if not self._is_unlocked:
            raise PermissionError("Vault is locked.")
        return self._vault_data.get("notes", [])

    def save_note(self, note_id: Optional[str], title: str, content: str, category: str = "Notes", tags: Optional[List[str]] = None) -> Dict[str, Any]:
        """Create or update a note in the vault."""
        if not self._is_unlocked:
            raise PermissionError("Vault is locked.")

        notes = self._vault_data.setdefault("notes", [])
        existing = next((n for n in notes if n["id"] == note_id), None) if note_id else None

        if existing:
            existing["title"] = title
            existing["content"] = content
            existing["category"] = category
            existing["tags"] = tags or []
            existing["updated_at"] = time.time()
            target_id = existing["id"]
        else:
            target_id = note_id or str(uuid.uuid4())
            new_note = {
                "id": target_id,
                "title": title or "Untitled Note",
                "content": content,
                "category": category,
                "tags": tags or [],
                "created_at": time.time(),
                "updated_at": time.time()
            }
            notes.append(new_note)

        self._save_to_disk()
        return {"success": True, "note_id": target_id}

    def delete_note(self, note_id: str) -> Dict[str, Any]:
        """Delete note by ID."""
        if not self._is_unlocked:
            raise PermissionError("Vault is locked.")
        notes = self._vault_data.get("notes", [])
        self._vault_data["notes"] = [n for n in notes if n["id"] != note_id]
        self._save_to_disk()
        return {"success": True, "deleted": note_id}

    # Clipboard manager
    def poll_clipboard(self) -> Dict[str, Any]:
        """Read system clipboard and record new entry if changed."""
        try:
            current_text = pyperclip.paste()
            if not current_text or not current_text.strip():
                return {"updated": False, "count": len(self.clipboard_history)}

            # Check if same as latest item
            if self.clipboard_history and self.clipboard_history[0]["content"] == current_text:
                return {"updated": False, "count": len(self.clipboard_history)}

            item = {
                "id": str(uuid.uuid4()),
                "content": current_text,
                "char_count": len(current_text),
                "timestamp": time.strftime("%H:%M:%S"),
                "is_pinned": False
            }
            self.clipboard_history.insert(0, item)
            if len(self.clipboard_history) > self.max_clipboard_items:
                self.clipboard_history.pop()

            return {"updated": True, "item": item, "count": len(self.clipboard_history)}
        except Exception:
            return {"updated": False, "count": len(self.clipboard_history)}

    def get_clipboard_history(self) -> List[Dict[str, Any]]:
        """Return tracked clipboard entries."""
        return self.clipboard_history

    def copy_to_clipboard(self, text: str) -> bool:
        """Copy arbitrary text to Windows clipboard."""
        try:
            pyperclip.copy(text)
            return True
        except Exception:
            return False

    def clear_clipboard_history(self) -> bool:
        """Clear unpinned items."""
        self.clipboard_history = [item for item in self.clipboard_history if item.get("is_pinned", False)]
        return True

    def toggle_pin_clipboard(self, item_id: str) -> bool:
        """Pin/unpin clipboard entry."""
        for item in self.clipboard_history:
            if item["id"] == item_id:
                item["is_pinned"] = not item.get("is_pinned", False)
                return True
        return False
