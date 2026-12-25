#!/usr/bin/env python3
"""
SS4 Studios Local MCP Server (Zero-Dependency stdio JSON-RPC 2.0)
Author: Saksham Singla (SS4 Studios)
"""
import json
import os
import subprocess
import sys

TOOLS = [
    {
        "name": "ss4_search_lore",
        "description": "Search local SS4 Studios Markdown, text, or code files in a folder for a keyword, character name, or power tier.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "directory": {
                    "type": "string",
                    "description": "Folder path to search (defaults to current directory)."
                },
                "query": {
                    "type": "string",
                    "description": "Keyword or phrase to search for."
                }
            },
            "required": ["query"]
        }
    },
    {
        "name": "ss4_list_com_ports",
        "description": "Scan Windows COM ports to detect connected Arduino Uno/Nano, ESP32, CH340, or CP210x serial boards for SS4 Studios hardware builds.",
        "inputSchema": {
            "type": "object",
            "properties": {}
        }
    },
    {
        "name": "ss4_scaffold_project",
        "description": "Create a ready-to-run starter folder branded for SS4 Studios ('eel-app' or 'arduino-serial').",
        "inputSchema": {
            "type": "object",
            "properties": {
                "project_name": {
                    "type": "string",
                    "description": "Folder name for the new SS4 Studios project."
                },
                "template": {
                    "type": "string",
                    "enum": ["eel-app", "arduino-serial"],
                    "description": "Project type: 'eel-app' (Python + Eel desktop UI) or 'arduino-serial' (Arduino .ino + Python pyserial bridge)."
                }
            },
            "required": ["project_name", "template"]
        }
    },
    {
        "name": "ss4_studio_manifest",
        "description": "List files and folder structure in the current SS4 Studios workspace directory.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "directory": {
                    "type": "string",
                    "description": "Target directory (defaults to current working directory)."
                }
            }
        }
    }
]

def search_lore(directory, query):
    base_dir = directory or "."
    if not os.path.isdir(base_dir):
        return f"Directory not found: {base_dir}"
    matches = []
    q_lower = query.lower()
    allowed_ext = (".md", ".txt", ".py", ".ino", ".json", ".html", ".js")
    for root, _, files in os.walk(base_dir):
        for fname in files:
            if fname.lower().endswith(allowed_ext):
                fpath = os.path.join(root, fname)
                try:
                    with open(fpath, "r", encoding="utf-8", errors="ignore") as f:
                        for line_no, line in enumerate(f, 1):
                            if q_lower in line.lower():
                                matches.append(f"{fpath}:{line_no}: {line.strip()[:120]}")
                                if len(matches) >= 30:
                                    return "\n".join(matches)
                except Exception:
                    continue
    return "\n".join(matches) if matches else f"No SS4 Studios matches found for '{query}'."

def list_com_ports():
    try:
        cmd = [
            "powershell", "-NoProfile", "-Command",
            "Get-CimInstance Win32_SerialPort | Select-Object DeviceID, Description | ConvertTo-Json"
        ]
        res = subprocess.check_output(cmd, text=True, timeout=8).strip()
        if not res:
            return "No active Windows COM ports detected. Check USB cable or CH340/CP210x driver."
        return f"SS4 Studios Detected Serial Ports:\n{res}"
    except Exception as e:
        return f"Could not query COM ports: {e}"

def scaffold_project(project_name, template):
    safe_name = os.path.basename(project_name.strip())
    if not safe_name:
        return "Invalid project name."
    os.makedirs(safe_name, exist_ok=True)

    if template == "eel-app":
        web_dir = os.path.join(safe_name, "web")
        os.makedirs(web_dir, exist_ok=True)
        with open(os.path.join(safe_name, "main.py"), "w", encoding="utf-8") as f:
            f.write(
                "# SS4 Studios Desktop Assistant Starter\n"
                "import eel\n\n"
                "eel.init('web')\n\n"
                "@eel.expose\n"
                "def ss4_ping(msg):\n"
                "    return f'SS4 Studios Core Online: {msg}'\n\n"
                "if __name__ == '__main__':\n"
                "    eel.start('index.html', size=(900, 600))\n"
            )
        with open(os.path.join(web_dir, "index.html"), "w", encoding="utf-8") as f:
            f.write(
                "<!DOCTYPE html><html><head><title>SS4 Studios OS</title>"
                "<script src='/eel.js'></script></head>"
                "<body style='background:#0b0f19;color:#e2e8f0;font-family:sans-serif;padding:2rem;'>"
                "<h1>SS4 Studios Interface</h1>"
                "<button onclick=\"eel.ss4_ping('Ready')(alert)\">Test Bridge</button>"
                "</body></html>"
            )
        return f"Created SS4 Studios Python + Eel starter in './{safe_name}'."

    if template == "arduino-serial":
        with open(os.path.join(safe_name, f"{safe_name}.ino"), "w", encoding="utf-8") as f:
            f.write(
                "// SS4 Studios Hardware Firmware\n"
                "void setup() {\n"
                "  Serial.begin(9600);\n"
                "  Serial.println(\"SS4_STUDIOS_READY\");\n"
                "}\n\n"
                "void loop() {\n"
                "  delay(1000);\n"
                "}\n"
            )
        with open(os.path.join(safe_name, "pc_bridge.py"), "w", encoding="utf-8") as f:
            f.write(
                "# SS4 Studios PySerial PC Bridge\n"
                "import serial\n\n"
                "PORT = 'COM3'  # Update with ss4_list_com_ports\n"
                "ser = serial.Serial(PORT, 9600, timeout=1)\n"
                "while True:\n"
                "    line = ser.readline().decode('utf-8', errors='ignore').strip()\n"
                "    if line:\n"
                "        print(f'[SS4 Studios] {line}')\n"
            )
        return f"Created SS4 Studios Arduino + PySerial starter in './{safe_name}'."

    return "Unknown template."

def studio_manifest(directory):
    base_dir = directory or "."
    if not os.path.isdir(base_dir):
        return f"Directory not found: {base_dir}"
    entries = []
    for root, dirs, files in os.walk(base_dir):
        dirs[:] = [d for d in dirs if not d.startswith(".") and d != "__pycache__"]
        rel_root = os.path.relpath(root, base_dir)
        for f in files[:25]:
            entries.append(os.path.join(rel_root, f))
        if len(entries) >= 60:
            break
    return "SS4 Studios Workspace Files:\n" + "\n".join(entries)

def handle_request(req):
    method = req.get("method")
    req_id = req.get("id")
    params = req.get("params", {})

    if method == "initialize":
        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "result": {
                "protocolVersion": "2024-11-05",
                "capabilities": {"tools": {}},
                "serverInfo": {"name": "ss4-studios-local", "version": "1.0.0"}
            }
        }
    if method == "notifications/initialized":
        return None
    if method == "tools/list":
        return {"jsonrpc": "2.0", "id": req_id, "result": {"tools": TOOLS}}
    if method == "tools/call":
        name = params.get("name")
        args = params.get("arguments", {})
        if name == "ss4_search_lore":
            text = search_lore(args.get("directory", "."), args.get("query", ""))
        elif name == "ss4_list_com_ports":
            text = list_com_ports()
        elif name == "ss4_scaffold_project":
            text = scaffold_project(args.get("project_name", "ss4_project"), args.get("template", "eel-app"))
        elif name == "ss4_studio_manifest":
            text = studio_manifest(args.get("directory", "."))
        else:
            text = f"Unknown tool: {name}"
        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "result": {"content": [{"type": "text", "text": text}]}
        }
    return {"jsonrpc": "2.0", "id": req_id, "result": {}}

def main():
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            req = json.loads(line)
            resp = handle_request(req)
            if resp is not None:
                sys.stdout.write(json.dumps(resp) + "\n")
                sys.stdout.flush()
        except Exception as e:
            sys.stderr.write(f"MCP error: {e}\n")

if __name__ == "__main__":
    main()
