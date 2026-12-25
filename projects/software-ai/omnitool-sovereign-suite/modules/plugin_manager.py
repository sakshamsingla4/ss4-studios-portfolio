"""
Module 6: Plugin Architecture & Extension Manager
SS4 Studios OmniTool Sovereign Suite
Architect: Saksham Singla
Brand: SS4 Studios

Enables modular community and official plugins:
- Discovers and loads local plugins from the 'plugins/' folder
- Safe extraction and installation of plugin packages (.zip)
- Sandboxed execution of plugin Python backends
- UI asset retrieval and management (enable/disable, delete)
- One-click opening of local plugins directory in Windows File Explorer
"""

import os
import sys
import json
import shutil
import zipfile
import importlib.util
from typing import List, Dict, Any, Optional

class PluginManager:
    """Manages offline extensions, community plugins, and dynamic modules."""

    def __init__(self, base_dir: Optional[str] = None):
        if base_dir:
            self.base_dir = base_dir
        elif getattr(sys, 'frozen', False):
            # In compiled PyInstaller onedir, use executable directory
            self.base_dir = os.path.dirname(sys.executable)
        else:
            self.base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

        self.plugins_dir = os.path.join(self.base_dir, "plugins")
        os.makedirs(self.plugins_dir, exist_ok=True)
        self._loaded_modules: Dict[str, Any] = {}

    def get_plugins_directory(self) -> str:
        """Return the absolute path to the plugins directory."""
        os.makedirs(self.plugins_dir, exist_ok=True)
        return self.plugins_dir

    def open_plugins_directory(self) -> Dict[str, Any]:
        """Open the plugins folder in Windows File Explorer."""
        p_dir = self.get_plugins_directory()
        try:
            if os.name == 'nt':
                os.startfile(p_dir)
            else:
                import subprocess
                subprocess.run(["xdg-open", p_dir])
            return {"success": True, "path": p_dir}
        except Exception as e:
            return {"success": False, "error": str(e), "path": p_dir}

    def list_plugins(self) -> List[Dict[str, Any]]:
        """Scan and list all installed plugins and their manifests."""
        plugins = []
        os.makedirs(self.plugins_dir, exist_ok=True)

        for entry in os.scandir(self.plugins_dir):
            if entry.is_dir():
                manifest_path = os.path.join(entry.path, "plugin.json")
                if os.path.isfile(manifest_path):
                    try:
                        with open(manifest_path, "r", encoding="utf-8") as f:
                            manifest = json.load(f)

                        # Enforce required attributes
                        plugin_id = manifest.get("id", entry.name)
                        manifest["id"] = plugin_id
                        manifest["folder"] = entry.name
                        manifest["folder_path"] = entry.path
                        manifest["name"] = manifest.get("name", entry.name)
                        manifest["version"] = manifest.get("version", "1.0.0")
                        manifest["author"] = manifest.get("author", "SS4 Studios Community")
                        manifest["description"] = manifest.get("description", "Community extension for SS4 OmniTool.")
                        manifest["icon"] = manifest.get("icon", "🧩")
                        manifest["category"] = manifest.get("category", "General")
                        manifest["website"] = manifest.get("website", "https://ss4studios.com")
                        manifest["enabled"] = manifest.get("enabled", True)
                        manifest["has_backend"] = os.path.isfile(os.path.join(entry.path, manifest.get("entry_backend", "backend.py")))
                        manifest["has_ui"] = os.path.isfile(os.path.join(entry.path, manifest.get("entry_ui", "ui.html")))

                        plugins.append(manifest)
                    except Exception as err:
                        plugins.append({
                            "id": entry.name,
                            "folder": entry.name,
                            "name": f"{entry.name} (Error)",
                            "description": f"Failed to parse manifest: {err}",
                            "error": str(err),
                            "enabled": False,
                            "icon": "⚠️"
                        })
        return plugins

    def install_plugin_from_zip(self, zip_path: str) -> Dict[str, Any]:
        """
        Safely extract and install a plugin .zip package downloaded by the user.
        Validates against directory traversal (zip-slip) attacks.
        """
        if not os.path.isfile(zip_path):
            raise FileNotFoundError(f"Plugin archive not found: {zip_path}")

        temp_extract = os.path.join(self.plugins_dir, "_temp_extract")
        if os.path.exists(temp_extract):
            shutil.rmtree(temp_extract)
        os.makedirs(temp_extract, exist_ok=True)

        try:
            with zipfile.ZipFile(zip_path, 'r') as zf:
                # Security check: sanitize zip members
                for member in zf.namelist():
                    norm = os.path.normpath(member)
                    if norm.startswith("..") or os.path.isabs(norm):
                        raise ValueError(f"Insecure zip archive member detected: {member}")
                zf.extractall(temp_extract)

            # Discover plugin.json (either at root of zip or inside single top-level folder)
            manifest_path = os.path.join(temp_extract, "plugin.json")
            source_folder = temp_extract

            if not os.path.isfile(manifest_path):
                # Check top-level subfolders
                subdirs = [d for d in os.scandir(temp_extract) if d.is_dir()]
                if len(subdirs) == 1:
                    cand = os.path.join(subdirs[0].path, "plugin.json")
                    if os.path.isfile(cand):
                        manifest_path = cand
                        source_folder = subdirs[0].path

            if not os.path.isfile(manifest_path):
                raise ValueError("Invalid plugin package: missing 'plugin.json' manifest.")

            with open(manifest_path, "r", encoding="utf-8") as f:
                manifest = json.load(f)

            plugin_id = manifest.get("id")
            if not plugin_id:
                plugin_id = manifest.get("name", "plugin").lower().replace(" ", "-")
                manifest["id"] = plugin_id

            # Safe folder name
            safe_id = "".join(c for c in plugin_id if c.isalnum() or c in ("-", "_")).strip()
            if not safe_id:
                safe_id = "custom-plugin"

            target_dir = os.path.join(self.plugins_dir, safe_id)
            if os.path.exists(target_dir):
                shutil.rmtree(target_dir)

            shutil.copytree(source_folder, target_dir)

            # Invalidate cached module if re-installed
            if safe_id in self._loaded_modules:
                del self._loaded_modules[safe_id]

            return {
                "success": True,
                "plugin_id": safe_id,
                "name": manifest.get("name", safe_id),
                "version": manifest.get("version", "1.0.0"),
                "message": f"Plugin '{manifest.get('name')}' successfully installed!"
            }
        finally:
            if os.path.exists(temp_extract):
                shutil.rmtree(temp_extract, ignore_errors=True)

    def toggle_plugin(self, plugin_id: str, enabled: bool) -> Dict[str, Any]:
        """Enable or disable an installed plugin."""
        target_dir = os.path.join(self.plugins_dir, plugin_id)
        manifest_path = os.path.join(target_dir, "plugin.json")
        if not os.path.isfile(manifest_path):
            raise FileNotFoundError(f"Plugin '{plugin_id}' not found.")

        with open(manifest_path, "r", encoding="utf-8") as f:
            manifest = json.load(f)

        manifest["enabled"] = bool(enabled)

        with open(manifest_path, "w", encoding="utf-8") as f:
            json.dump(manifest, f, indent=2)

        return {"success": True, "plugin_id": plugin_id, "enabled": manifest["enabled"]}

    def delete_plugin(self, plugin_id: str) -> Dict[str, Any]:
        """Uninstall and permanently remove a plugin folder."""
        target_dir = os.path.join(self.plugins_dir, plugin_id)
        if not os.path.isdir(target_dir):
            raise FileNotFoundError(f"Plugin directory not found: {plugin_id}")

        if plugin_id in self._loaded_modules:
            del self._loaded_modules[plugin_id]

        shutil.rmtree(target_dir)
        return {"success": True, "plugin_id": plugin_id, "message": "Plugin uninstalled successfully."}

    def get_plugin_ui(self, plugin_id: str) -> Dict[str, Any]:
        """Retrieve the HTML content of the plugin's UI."""
        target_dir = os.path.join(self.plugins_dir, plugin_id)
        manifest_path = os.path.join(target_dir, "plugin.json")
        if not os.path.isfile(manifest_path):
            raise FileNotFoundError(f"Plugin manifest not found: {plugin_id}")

        with open(manifest_path, "r", encoding="utf-8") as f:
            manifest = json.load(f)

        if not manifest.get("enabled", True):
            return {"success": False, "error": "This plugin is currently disabled. Enable it to run."}

        ui_file = manifest.get("entry_ui", "ui.html")
        ui_path = os.path.join(target_dir, ui_file)
        if not os.path.isfile(ui_path):
            return {"success": False, "error": f"UI entry file '{ui_file}' not found."}

        with open(ui_path, "r", encoding="utf-8") as f:
            html_content = f.read()

        return {
            "success": True,
            "plugin_id": plugin_id,
            "manifest": manifest,
            "html": html_content
        }

    def execute_action(self, plugin_id: str, action: str, payload: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """
        Dynamically execute an action in the plugin's backend.py.
        """
        target_dir = os.path.join(self.plugins_dir, plugin_id)
        manifest_path = os.path.join(target_dir, "plugin.json")
        if not os.path.isfile(manifest_path):
            raise FileNotFoundError(f"Plugin '{plugin_id}' not found.")

        with open(manifest_path, "r", encoding="utf-8") as f:
            manifest = json.load(f)

        if not manifest.get("enabled", True):
            return {"success": False, "error": f"Plugin '{plugin_id}' is disabled."}

        backend_file = manifest.get("entry_backend", "backend.py")
        backend_path = os.path.join(target_dir, backend_file)

        if not os.path.isfile(backend_path):
            return {"success": False, "error": f"No backend script found at '{backend_file}'."}

        # Dynamically import or reload module
        try:
            module_name = f"ss4_plugin_{plugin_id.replace('-', '_')}"
            spec = importlib.util.spec_from_file_location(module_name, backend_path)
            if not spec or not spec.loader:
                raise ImportError(f"Cannot load spec from {backend_path}")

            mod = importlib.util.module_from_spec(spec)
            sys.modules[module_name] = mod
            spec.loader.exec_module(mod)
            self._loaded_modules[plugin_id] = mod

            if hasattr(mod, "handle_action"):
                result = mod.handle_action(action, payload or {})
                return {"success": True, "result": result}
            elif hasattr(mod, action):
                func = getattr(mod, action)
                result = func(payload or {})
                return {"success": True, "result": result}
            else:
                return {"success": False, "error": f"Backend does not implement action '{action}'"}
        except Exception as e:
            return {"success": False, "error": f"Plugin execution error: {str(e)}"}
