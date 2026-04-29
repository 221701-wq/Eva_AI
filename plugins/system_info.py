"""
Eva AI - System Information Plugin
Monitors CPU, RAM, disk, network, and processes.
"""

import logging
import sys
import os

logger = logging.getLogger("eva.plugins.system_info")


class SystemInfoPlugin:
    """Provides system monitoring and information."""

    def __init__(self):
        self._psutil = None
        try:
            import psutil
            self._psutil = psutil
        except ImportError:
            logger.warning("psutil not installed. System monitoring limited.")

    def get_summary(self):
        if not self._psutil:
            return self._basic_info()
        try:
            cpu = self._psutil.cpu_percent(interval=1)
            mem = self._psutil.virtual_memory()
            disk = self._psutil.disk_usage("/")
            info = (
                f"CPU: {cpu}%\n"
                f"RAM: {mem.percent}% ({mem.used // (1024**3):.1f}/{mem.total // (1024**3):.1f} GB)\n"
                f"Disk: {disk.percent}% ({disk.used // (1024**3):.1f}/{disk.total // (1024**3):.1f} GB)"
            )
            try:
                battery = self._psutil.sensors_battery()
                if battery:
                    info += f"\nBattery: {battery.percent}%"
                    if battery.power_plugged:
                        info += " (charging)"
            except Exception:
                pass
            return info
        except Exception as e:
            return f"Error getting system info: {e}"

    def get_cpu(self):
        if not self._psutil:
            return "psutil not available"
        return f"CPU Usage: {self._psutil.cpu_percent(interval=1)}% ({self._psutil.cpu_count()} cores)"

    def get_memory(self):
        if not self._psutil:
            return "psutil not available"
        mem = self._psutil.virtual_memory()
        return f"RAM: {mem.percent}% used ({mem.used // (1024**3):.1f}/{mem.total // (1024**3):.1f} GB)"

    def get_disk(self):
        if not self._psutil:
            return "psutil not available"
        disk = self._psutil.disk_usage("/")
        return f"Disk: {disk.percent}% used ({disk.used // (1024**3):.1f}/{disk.total // (1024**3):.1f} GB)"

    def get_network(self):
        if not self._psutil:
            return "psutil not available"
        try:
            addrs = self._psutil.net_if_addrs()
            info = []
            for name, entries in addrs.items():
                for entry in entries:
                    if entry.family.name == "AF_INET" and entry.address != "127.0.0.1":
                        info.append(f"{name}: {entry.address}")
            return "Network interfaces:\n" + "\n".join(info) if info else "No active network interfaces"
        except Exception as e:
            return f"Network info error: {e}"

    def get_processes(self, top_n=10):
        if not self._psutil:
            return "psutil not available"
        try:
            procs = []
            for p in self._psutil.process_iter(["pid", "name", "cpu_percent", "memory_percent"]):
                procs.append(p.info)
            procs.sort(key=lambda x: x.get("cpu_percent", 0) or 0, reverse=True)
            lines = [f"{'PID':>7}  {'CPU%':>5}  {'MEM%':>5}  Name"]
            for p in procs[:top_n]:
                lines.append(
                    f"{p['pid']:>7}  {(p.get('cpu_percent') or 0):>5.1f}  "
                    f"{(p.get('memory_percent') or 0):>5.1f}  {p.get('name', '?')}"
                )
            return "\n".join(lines)
        except Exception as e:
            return f"Process list error: {e}"

    def get_ip(self):
        """Get local and public IP."""
        import socket
        info = []
        try:
            hostname = socket.gethostname()
            local_ip = socket.gethostbyname(hostname)
            info.append(f"Hostname: {hostname}")
            info.append(f"Local IP: {local_ip}")
        except Exception:
            info.append("Local IP: unavailable")
        try:
            import requests
            public_ip = requests.get("https://api.ipify.org", timeout=5).text
            info.append(f"Public IP: {public_ip}")
        except Exception:
            info.append("Public IP: unavailable (no internet or requests not installed)")
        return "\n".join(info)

    def _basic_info(self):
        info = [f"OS: {sys.platform}", f"Python: {sys.version.split()[0]}"]
        try:
            info.append(f"CWD: {os.getcwd()}")
        except Exception:
            pass
        return "\n".join(info)
