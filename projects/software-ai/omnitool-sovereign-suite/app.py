"""
SS4 Studios OmniTool Sovereign Suite
Developer / Brand: SS4 Studios
Architect: Saksham Singla

Main Application Entrypoint:
- Enforces Native Standalone Window Mode (NO BROWSER TABS)
- Dispatches Eel bridge APIs to all 5 core modules
- Provides native Windows file selection dialogues
"""

import os
import sys
import shutil
import tkinter as tk
from tkinter import filedialog
from typing import List, Dict, Any, Optional

import eel

# Import Core Modules
from modules.papertrail import PaperTrailStudio
from modules.mediaforge import MediaForgeProcessor
from modules.apex_vault import ApexSecureVault
from modules.devforge import DevForgeSandbox
from modules.telemetry import SystemTelemetryHub
from modules.plugin_manager import PluginManager

# Initialize Subsystem Engines
pt_engine = PaperTrailStudio()
mf_engine = MediaForgeProcessor()
vault_engine = ApexSecureVault()
dev_engine = DevForgeSandbox()
tel_engine = SystemTelemetryHub()
plugin_engine = PluginManager()

# Determine web assets directory
if getattr(sys, 'frozen', False):
    BASE_DIR = sys._MEIPASS
else:
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))

WEB_DIR = os.path.join(BASE_DIR, "web")
eel.init(WEB_DIR)

# --- NATIVE FILE PICKER BRIDGES ---
def _get_hidden_tk_root():
    root = tk.Tk()
    root.withdraw()
    root.attributes('-topmost', True)
    return root

@eel.expose
def browse_files(title: str = "Select Files", file_types: Optional[List[List[str]]] = None, multiple: bool = True) -> List[str]:
    """Open native Windows file selection dialogue."""
    root = _get_hidden_tk_root()
    types_tuple = [tuple(ft) for ft in (file_types or [["All Files", "*.*"]])]
    if multiple:
        files = filedialog.askopenfilenames(title=title, filetypes=types_tuple, parent=root)
        root.destroy()
        return list(files) if files else []
    else:
        file = filedialog.askopenfilename(title=title, filetypes=types_tuple, parent=root)
        root.destroy()
        return [file] if file else []

@eel.expose
def browse_folder(title: str = "Select Destination Directory") -> str:
    """Open native Windows folder selection dialogue."""
    root = _get_hidden_tk_root()
    folder = filedialog.askdirectory(title=title, parent=root)
    root.destroy()
    return folder or ""

@eel.expose
def browse_save_file(title: str = "Save File As", default_name: str = "output.pdf", file_types: Optional[List[List[str]]] = None) -> str:
    """Open native Windows save-as dialogue."""
    root = _get_hidden_tk_root()
    types_tuple = [tuple(ft) for ft in (file_types or [["All Files", "*.*"]])]
    out = filedialog.asksaveasfilename(title=title, initialfile=default_name, filetypes=types_tuple, parent=root)
    root.destroy()
    return out or ""


# --- MODULE 1: PAPERTRAIL EXPOSED APIS ---
@eel.expose
def pt_get_metadata(file_path: str) -> Dict[str, Any]:
    try:
        return {"success": True, "data": pt_engine.get_pdf_metadata(file_path)}
    except Exception as e:
        return {"success": False, "error": str(e)}

@eel.expose
def pt_merge_pdfs(file_paths: List[str], output_path: str) -> Dict[str, Any]:
    try:
        return pt_engine.merge_pdfs(file_paths, output_path)
    except Exception as e:
        return {"success": False, "error": str(e)}

@eel.expose
def pt_split_pdf(file_path: str, output_dir: str, page_ranges: Optional[str] = None) -> Dict[str, Any]:
    try:
        return pt_engine.split_pdf(file_path, output_dir, page_ranges)
    except Exception as e:
        return {"success": False, "error": str(e)}

@eel.expose
def pt_extract_text(file_path: str, max_pages: int = 50) -> Dict[str, Any]:
    try:
        return pt_engine.extract_text_and_ocr(file_path, max_pages)
    except Exception as e:
        return {"success": False, "error": str(e)}

@eel.expose
def pt_compress_pdf(file_path: str, output_path: str) -> Dict[str, Any]:
    try:
        return pt_engine.compress_pdf(file_path, output_path)
    except Exception as e:
        return {"success": False, "error": str(e)}

@eel.expose
def pt_encrypt_pdf(file_path: str, output_path: str, password: str) -> Dict[str, Any]:
    try:
        return pt_engine.encrypt_pdf(file_path, output_path, password)
    except Exception as e:
        return {"success": False, "error": str(e)}

@eel.expose
def pt_decrypt_pdf(file_path: str, output_path: str, password: str) -> Dict[str, Any]:
    try:
        return pt_engine.decrypt_pdf(file_path, output_path, password)
    except Exception as e:
        return {"success": False, "error": str(e)}

@eel.expose
def pt_watermark_pdf(file_path: str, output_path: str, text: str, opacity: float, angle: int, font_size: int) -> Dict[str, Any]:
    try:
        return pt_engine.watermark_pdf(file_path, output_path, text, opacity, angle, font_size)
    except Exception as e:
        return {"success": False, "error": str(e)}


# --- MODULE 2: MEDIAFORGE EXPOSED APIS ---
@eel.expose
def mf_get_ffmpeg_status() -> Dict[str, Any]:
    try:
        path = mf_engine.get_ffmpeg_path()
        accel = mf_engine.detect_hardware_acceleration()
        return {"success": True, "path": path, "is_available": True, "acceleration": accel}
    except Exception as e:
        return {"success": False, "error": str(e), "is_available": False}

@eel.expose
def mf_detect_acceleration() -> Dict[str, Any]:
    try:
        return {"success": True, "data": mf_engine.detect_hardware_acceleration()}
    except Exception as e:
        return {"success": False, "error": str(e)}

@eel.expose
def mf_compress_video(input_path: str, output_path: str, crf: int = 28, preset: str = "veryfast", scale: Optional[str] = None, audio_bitrate: str = "128k", speed_mode: str = "auto") -> Dict[str, Any]:
    try:
        return mf_engine.compress_video(input_path, output_path, crf, preset, scale, audio_bitrate, speed_mode)
    except Exception as e:
        return {"success": False, "error": str(e)}

@eel.expose
def mf_convert_audio(input_path: str, output_path: str, target_format: str = "mp3", bitrate: str = "192k") -> Dict[str, Any]:
    try:
        return mf_engine.convert_audio(input_path, output_path, target_format, bitrate)
    except Exception as e:
        return {"success": False, "error": str(e)}

@eel.expose
def mf_generate_gif(input_path: str, output_path: str, fps: int = 15, scale_width: int = 480, start_time: Optional[str] = None, duration: Optional[str] = None) -> Dict[str, Any]:
    try:
        return mf_engine.generate_gif(input_path, output_path, fps, scale_width, start_time, duration)
    except Exception as e:
        return {"success": False, "error": str(e)}

@eel.expose
def mf_batch_process_images(file_paths: List[str], output_dir: str, target_format: str, resize_mode: str, resize_val: int, height_val: Optional[int], grayscale: bool, rotate_deg: int, strip_exif: bool, quality: int) -> Dict[str, Any]:
    try:
        return mf_engine.batch_process_images(file_paths, output_dir, target_format, resize_mode, resize_val, height_val, grayscale, rotate_deg, strip_exif, quality)
    except Exception as e:
        return {"success": False, "error": str(e)}


# --- MODULE 3: APEX SECURE VAULT EXPOSED APIS ---
@eel.expose
def apex_is_initialized() -> bool:
    return vault_engine.is_vault_initialized()

@eel.expose
def apex_is_unlocked() -> bool:
    return vault_engine.is_unlocked()

@eel.expose
def apex_initialize_vault(passphrase: str) -> Dict[str, Any]:
    try:
        return vault_engine.initialize_vault(passphrase)
    except Exception as e:
        return {"success": False, "error": str(e)}

@eel.expose
def apex_unlock_vault(passphrase: str) -> Dict[str, Any]:
    try:
        return vault_engine.unlock_vault(passphrase)
    except Exception as e:
        return {"success": False, "error": str(e)}

@eel.expose
def apex_lock_vault() -> Dict[str, Any]:
    return vault_engine.lock_vault()

@eel.expose
def apex_list_notes() -> Dict[str, Any]:
    try:
        return {"success": True, "notes": vault_engine.list_notes()}
    except Exception as e:
        return {"success": False, "error": str(e)}

@eel.expose
def apex_save_note(note_id: Optional[str], title: str, content: str, category: str = "Notes", tags: Optional[List[str]] = None) -> Dict[str, Any]:
    try:
        return vault_engine.save_note(note_id, title, content, category, tags)
    except Exception as e:
        return {"success": False, "error": str(e)}

@eel.expose
def apex_delete_note(note_id: str) -> Dict[str, Any]:
    try:
        return vault_engine.delete_note(note_id)
    except Exception as e:
        return {"success": False, "error": str(e)}

@eel.expose
def apex_poll_clipboard() -> Dict[str, Any]:
    return vault_engine.poll_clipboard()

@eel.expose
def apex_get_clipboard_history() -> List[Dict[str, Any]]:
    return vault_engine.get_clipboard_history()

@eel.expose
def apex_copy_to_clipboard(text: str) -> bool:
    return vault_engine.copy_to_clipboard(text)

@eel.expose
def apex_clear_clipboard() -> bool:
    return vault_engine.clear_clipboard_history()

@eel.expose
def apex_toggle_pin_clipboard(item_id: str) -> bool:
    return vault_engine.toggle_pin_clipboard(item_id)


# --- MODULE 4: DEVFORGE EXPOSED APIS ---
@eel.expose
def df_test_regex(pattern: str, text: str, flags_str: str = "gm") -> Dict[str, Any]:
    return dev_engine.test_regex(pattern, text, flags_str)

@eel.expose
def df_format_json(raw_text: str, indent: int = 2) -> Dict[str, Any]:
    return dev_engine.format_json(raw_text, indent)

@eel.expose
def df_format_yaml(raw_text: str) -> Dict[str, Any]:
    return dev_engine.format_yaml(raw_text)

@eel.expose
def df_json_to_yaml(json_text: str) -> Dict[str, Any]:
    return dev_engine.convert_json_to_yaml(json_text)

@eel.expose
def df_yaml_to_json(yaml_text: str, indent: int = 2) -> Dict[str, Any]:
    return dev_engine.convert_yaml_to_json(yaml_text, indent)

@eel.expose
def df_execute_sql(query: str) -> Dict[str, Any]:
    return dev_engine.execute_sql(query)

@eel.expose
def df_reset_sql() -> Dict[str, Any]:
    return dev_engine.reset_sql_database()

@eel.expose
def df_list_snippets(query: str = "") -> List[Dict[str, Any]]:
    return dev_engine.list_snippets(query)

@eel.expose
def df_add_snippet(title: str, language: str, code: str, tags: Optional[List[str]] = None) -> Dict[str, Any]:
    return dev_engine.add_snippet(title, language, code, tags)

@eel.expose
def df_delete_snippet(snippet_id: str) -> Dict[str, Any]:
    return dev_engine.delete_snippet(snippet_id)


# --- MODULE 5: SYSTEM TELEMETRY & HARDWARE HUB EXPOSED APIS ---
@eel.expose
def tel_get_system_metrics() -> Dict[str, Any]:
    return tel_engine.get_system_metrics()

@eel.expose
def tel_get_network_diagnostics() -> Dict[str, Any]:
    return tel_engine.get_network_diagnostics()

@eel.expose
def tel_ping_host(target: str = "127.0.0.1", count: int = 3) -> Dict[str, Any]:
    return tel_engine.ping_host(target, count)

@eel.expose
def tel_test_port(host: str, port: int) -> Dict[str, Any]:
    return tel_engine.test_tcp_port(host, port)

@eel.expose
def tel_list_serial_ports() -> List[Dict[str, Any]]:
    return tel_engine.list_serial_ports()

@eel.expose
def tel_connect_serial(port_name: str, baud_rate: int = 115200) -> Dict[str, Any]:
    return tel_engine.connect_serial(port_name, baud_rate)

@eel.expose
def tel_disconnect_serial() -> Dict[str, Any]:
    return tel_engine.disconnect_serial()

@eel.expose
def tel_send_serial(data_str: str) -> Dict[str, Any]:
    return tel_engine.send_serial_data(data_str)

@eel.expose
def tel_read_serial() -> List[str]:
    return tel_engine.read_serial_buffer()


# --- MODULE 6: PLUGIN ARCHITECTURE & EXTENSION MANAGER EXPOSED APIS ---
@eel.expose
def plugin_list() -> List[Dict[str, Any]]:
    try:
        return plugin_engine.list_plugins()
    except Exception as e:
        return [{"id": "error", "name": "Error listing plugins", "error": str(e)}]

@eel.expose
def plugin_install_from_zip(zip_path: str) -> Dict[str, Any]:
    try:
        return plugin_engine.install_plugin_from_zip(zip_path)
    except Exception as e:
        return {"success": False, "error": str(e)}

@eel.expose
def plugin_install_dialog() -> Dict[str, Any]:
    """Open file picker to select a plugin .zip file downloaded from the website."""
    root = _get_hidden_tk_root()
    zip_path = filedialog.askopenfilename(
        title="Select Plugin Archive (.zip)",
        filetypes=[["Plugin Archive", "*.zip"], ["All Files", "*.*"]],
        parent=root
    )
    root.destroy()
    if not zip_path:
        return {"success": False, "cancelled": True}
    return plugin_engine.install_plugin_from_zip(zip_path)

@eel.expose
def plugin_toggle(plugin_id: str, enabled: bool) -> Dict[str, Any]:
    try:
        return plugin_engine.toggle_plugin(plugin_id, enabled)
    except Exception as e:
        return {"success": False, "error": str(e)}

@eel.expose
def plugin_delete(plugin_id: str) -> Dict[str, Any]:
    try:
        return plugin_engine.delete_plugin(plugin_id)
    except Exception as e:
        return {"success": False, "error": str(e)}

@eel.expose
def plugin_open_folder() -> Dict[str, Any]:
    return plugin_engine.open_plugins_directory()

@eel.expose
def plugin_get_ui(plugin_id: str) -> Dict[str, Any]:
    try:
        return plugin_engine.get_plugin_ui(plugin_id)
    except Exception as e:
        return {"success": False, "error": str(e)}

@eel.expose
def plugin_execute(plugin_id: str, action: str, payload: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    try:
        return plugin_engine.execute_action(plugin_id, action, payload)
    except Exception as e:
        return {"success": False, "error": str(e)}


# --- MANDATORY NATIVE WINDOW ARCHITECTURE ENFORCEMENT ---
def launch_sovereign_suite():
    """
    Launches Eel strictly inside a native application window.
    NEVER opens in an external web browser tab or multi-tab browser session.
    Prioritizes Edge/Chrome in dedicated application mode (--app) with zero navigation or URL bar.
    """
    print("=" * 60)
    print("  SS4 Studios OmniTool Sovereign Suite")
    print("  Developer / Brand: SS4 Studios")
    print("  Architect: Saksham Singla")
    print("  Status: Initializing Standalone Native Window")
    print("=" * 60)

    # Edge is standard on Windows 10 & 11
    edge_paths = [
        os.path.expandvars(r"%ProgramFiles(x86)%\Microsoft\Edge\Application\msedge.exe"),
        os.path.expandvars(r"%ProgramFiles%\Microsoft\Edge\Application\msedge.exe"),
        os.path.expandvars(r"%LocalAppData%\Microsoft\Edge\Application\msedge.exe"),
    ]
    chrome_paths = [
        os.path.expandvars(r"%ProgramFiles%\Google\Chrome\Application\chrome.exe"),
        os.path.expandvars(r"%ProgramFiles(x86)%\Google\Chrome\Application\chrome.exe"),
        os.path.expandvars(r"%LocalAppData%\Google\Chrome\Application\chrome.exe"),
    ]

    selected_mode = None
    
    # Check Edge availability
    for p in edge_paths:
        if os.path.isfile(p):
            selected_mode = "edge"
            break
            
    # Fallback to Chrome if Edge not found
    if not selected_mode:
        for p in chrome_paths:
            if os.path.isfile(p):
                selected_mode = "chrome"
                break

    # If neither path matched directly, test Eel's internal finder
    if not selected_mode:
        selected_mode = "edge"

    app_args = [
        "--window-size=1360,860",
        "--min-window-size=1100,700",
        "--disable-extensions",
        "--disable-plugins",
        "--disable-translate",
        "--no-first-run",
        "--no-default-browser-check"
    ]

    try:
        eel.start(
            "index.html",
            mode=selected_mode,
            size=(1360, 860),
            cmdline_args=app_args,
            port=0, # Random available local port
            close_callback=lambda page, sockets: sys.exit(0)
        )
    except (SystemExit, KeyboardInterrupt):
        sys.exit(0)
    except Exception as e:
        print(f"Primary window launch encountered notice: {e}. Retrying in resilient standalone mode...")
        # Fallback to custom / chrome mode
        try:
            eel.start("index.html", mode="chrome", size=(1360, 860), cmdline_args=app_args, port=0)
        except Exception as err:
            print(f"Fallback window error: {err}")
            sys.exit(1)

if __name__ == "__main__":
    launch_sovereign_suite()
