"""
Module 5: System Telemetry & Hardware Hub
SS4 Studios OmniTool Sovereign Suite
Architect: Saksham Singla
Brand: SS4 Studios

Real-time telemetry and hardware prototyping bridge:
- Live CPU (overall & per-core), RAM, disk, and network throughput monitoring
- Local network diagnostics: active adapters, MACs, IP routing, ping latency, and port testing
- Hardware prototyping hub: COM/Serial port scanner, baud selector, and real-time serial terminal
"""

import os
import socket
import subprocess
import time
import threading
from typing import List, Dict, Any, Optional
import psutil
import serial
import serial.tools.list_ports

class SystemTelemetryHub:
    """Core telemetry and hardware interface manager."""

    def __init__(self):
        self._active_serial: Optional[serial.Serial] = None
        self._serial_port_name: Optional[str] = None
        self._serial_buffer: List[str] = []
        self._serial_reading = False
        self._read_thread: Optional[threading.Thread] = None

    @staticmethod
    def get_system_metrics() -> Dict[str, Any]:
        """Collect instantaneous CPU, memory, disk, and process telemetry."""
        # CPU
        cpu_pct = psutil.cpu_percent(interval=None)
        cpu_cores = psutil.cpu_percent(interval=None, percpu=True)
        cpu_freq = psutil.cpu_freq()
        
        # Memory
        mem = psutil.virtual_memory()
        swap = psutil.swap_memory()

        # Disks
        disks = []
        for part in psutil.disk_partitions(all=False):
            try:
                usage = psutil.disk_usage(part.mountpoint)
                disks.append({
                    "device": part.device,
                    "mountpoint": part.mountpoint,
                    "fstype": part.fstype,
                    "total_gb": round(usage.total / (1024 ** 3), 1),
                    "used_gb": round(usage.used / (1024 ** 3), 1),
                    "free_gb": round(usage.free / (1024 ** 3), 1),
                    "percent": usage.percent
                })
            except (PermissionError, OSError):
                continue

        # Top processes by memory
        top_procs = []
        try:
            for p in sorted(psutil.process_iter(['pid', 'name', 'cpu_percent', 'memory_percent']),
                            key=lambda x: x.info['memory_percent'] or 0, reverse=True)[:5]:
                top_procs.append({
                    "pid": p.info['pid'],
                    "name": p.info['name'],
                    "cpu_pct": p.info['cpu_percent'] or 0.0,
                    "mem_pct": round(p.info['memory_percent'] or 0.0, 1)
                })
        except Exception:
            pass

        return {
            "timestamp": time.strftime("%H:%M:%S"),
            "cpu": {
                "overall_percent": cpu_pct,
                "cores_percent": cpu_cores,
                "logical_cores": psutil.cpu_count(logical=True),
                "physical_cores": psutil.cpu_count(logical=False),
                "frequency_mhz": round(cpu_freq.current, 0) if cpu_freq else 0
            },
            "memory": {
                "total_gb": round(mem.total / (1024 ** 3), 2),
                "used_gb": round(mem.used / (1024 ** 3), 2),
                "available_gb": round(mem.available / (1024 ** 3), 2),
                "percent": mem.percent,
                "swap_percent": swap.percent
            },
            "disks": disks,
            "top_processes": top_procs
        }

    @staticmethod
    def get_network_diagnostics() -> Dict[str, Any]:
        """Inspect network interfaces, IP addresses, and hostname."""
        hostname = socket.gethostname()
        adapters = []

        try:
            addrs = psutil.net_if_addrs()
            stats = psutil.net_if_stats()
            for iface_name, iface_addrs in addrs.items():
                stat = stats.get(iface_name)
                is_up = stat.isup if stat else False
                
                ipv4 = None
                ipv6 = None
                mac = None

                for addr in iface_addrs:
                    if addr.family == socket.AF_INET:
                        ipv4 = addr.address
                    elif hasattr(socket, 'AF_INET6') and addr.family == socket.AF_INET6:
                        ipv6 = addr.address
                    elif hasattr(psutil, 'AF_LINK') and addr.family == psutil.AF_LINK:
                        mac = addr.address

                if ipv4 or is_up:
                    adapters.append({
                        "name": iface_name,
                        "is_up": is_up,
                        "ipv4": ipv4 or "N/A",
                        "ipv6": ipv6 or "N/A",
                        "mac": mac or "N/A",
                        "speed_mbps": stat.speed if stat else 0
                    })
        except Exception as e:
            print(f"Network inspection error: {e}")

        return {
            "hostname": hostname,
            "adapters": adapters
        }

    @staticmethod
    def ping_host(target: str = "127.0.0.1", count: int = 3) -> Dict[str, Any]:
        """Ping target IP or domain and return round-trip latency statistics."""
        if not target or not target.strip():
            target = "127.0.0.1"

        # Windows ping command
        cmd = ["ping", "-n", str(count), target.strip()]
        try:
            res = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, timeout=10)
            raw_output = res.stdout
            
            # Simple latency parse
            avg_ms = 0.0
            packet_loss = 0
            if "Average =" in raw_output:
                part = raw_output.split("Average =")[-1].strip()
                avg_ms = float(part.split("ms")[0].strip())
            if "% loss" in raw_output:
                loss_part = raw_output.split("% loss")[0].split("(")[-1].strip()
                packet_loss = int(loss_part.replace("%", "").strip())

            return {
                "success": res.returncode == 0,
                "target": target,
                "output": raw_output,
                "avg_latency_ms": avg_ms,
                "packet_loss_pct": packet_loss
            }
        except subprocess.TimeoutExpired:
            return {"success": False, "target": target, "error": "Ping request timed out."}
        except Exception as e:
            return {"success": False, "target": target, "error": str(e)}

    @staticmethod
    def test_tcp_port(host: str, port: int, timeout_sec: float = 2.0) -> Dict[str, Any]:
        """Test whether a TCP port is open and listening."""
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(timeout_sec)
        start = time.perf_counter()
        try:
            result = sock.connect_ex((host, int(port)))
            elapsed = round((time.perf_counter() - start) * 1000, 2)
            sock.close()
            is_open = (result == 0)
            return {
                "host": host,
                "port": port,
                "is_open": is_open,
                "status": "OPEN / LISTENING" if is_open else "CLOSED / FILTERED",
                "response_time_ms": elapsed
            }
        except Exception as e:
            return {
                "host": host,
                "port": port,
                "is_open": False,
                "status": f"ERROR: {str(e)}",
                "response_time_ms": 0
            }

    # --- SERIAL HARDWARE HUB ---
    @staticmethod
    def list_serial_ports() -> List[Dict[str, Any]]:
        """List all connected serial COM ports (Arduino, ESP32, Pico, FTDI)."""
        ports = serial.tools.list_ports.comports()
        port_list = []
        for p in ports:
            port_list.append({
                "device": p.device,
                "description": p.description,
                "hwid": p.hwid,
                "manufacturer": getattr(p, "manufacturer", "Unknown") or "Unknown"
            })
        return port_list

    def connect_serial(self, port_name: str, baud_rate: int = 115200) -> Dict[str, Any]:
        """Open serial port connection and begin background listening."""
        self.disconnect_serial()
        try:
            self._active_serial = serial.Serial(port_name, baud_rate, timeout=1)
            self._serial_port_name = port_name
            self._serial_buffer = [f"[{time.strftime('%H:%M:%S')}] Connected to {port_name} @ {baud_rate} baud."]
            self._serial_reading = True
            
            def _reader():
                while self._serial_reading and self._active_serial and self._active_serial.is_open:
                    try:
                        line = self._active_serial.readline()
                        if line:
                            decoded = line.decode('utf-8', errors='replace').strip()
                            if decoded:
                                self._serial_buffer.append(f"[{time.strftime('%H:%M:%S')}] {decoded}")
                                if len(self._serial_buffer) > 200:
                                    self._serial_buffer.pop(0)
                    except Exception:
                        break
                        
            self._read_thread = threading.Thread(target=_reader, daemon=True)
            self._read_thread.start()

            return {"success": True, "port": port_name, "baud": baud_rate}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def disconnect_serial(self) -> Dict[str, Any]:
        """Close active serial connection."""
        self._serial_reading = False
        if self._active_serial:
            try:
                self._active_serial.close()
            except Exception:
                pass
            self._active_serial = None
            port = self._serial_port_name
            self._serial_port_name = None
            self._serial_buffer.append(f"[{time.strftime('%H:%M:%S')}] Disconnected from {port}.")
            return {"success": True, "message": "Disconnected."}
        return {"success": True, "message": "No active connection."}

    def send_serial_data(self, data_str: str) -> Dict[str, Any]:
        """Send command string to connected serial port."""
        if not self._active_serial or not self._active_serial.is_open:
            return {"success": False, "error": "No serial port is currently connected."}
        try:
            out_bytes = (data_str + "\n").encode('utf-8')
            self._active_serial.write(out_bytes)
            self._serial_buffer.append(f"[{time.strftime('%H:%M:%S')}] >> {data_str}")
            return {"success": True, "sent": data_str}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def read_serial_buffer(self) -> List[str]:
        """Fetch latest log buffer from the serial port monitor."""
        return self._serial_buffer
