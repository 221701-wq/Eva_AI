"""
Eva AI - Command Executor
Runs system commands and captures output.
"""

import subprocess
import logging
import os
import sys
import shlex
from pathlib import Path

logger = logging.getLogger("eva.executor")


class Executor:
    """Executes system commands safely with output capture."""

    def __init__(self):
        self._is_windows = sys.platform.startswith("win")
        self._history = []

    def run(self, command, timeout=60, cwd=None, shell=True):
        """Run a command and return (success, output, error)."""
        logger.info(f"Executing: {command}")
        self._history.append(command)

        try:
            if self._is_windows:
                result = subprocess.run(
                    command,
                    shell=shell,
                    capture_output=True,
                    text=True,
                    timeout=timeout,
                    cwd=cwd,
                    creationflags=subprocess.CREATE_NO_WINDOW if hasattr(subprocess, "CREATE_NO_WINDOW") else 0,
                )
            else:
                result = subprocess.run(
                    command,
                    shell=shell,
                    capture_output=True,
                    text=True,
                    timeout=timeout,
                    cwd=cwd,
                )

            output = result.stdout.strip()
            error = result.stderr.strip()
            success = result.returncode == 0

            if not success:
                logger.warning(f"Command failed (exit {result.returncode}): {error or output}")

            return success, output, error

        except subprocess.TimeoutExpired:
            logger.error(f"Command timed out after {timeout}s: {command}")
            return False, "", f"Command timed out after {timeout} seconds"
        except FileNotFoundError:
            logger.error(f"Command not found: {command}")
            return False, "", f"Command not found: {command.split()[0] if command else command}"
        except Exception as e:
            logger.error(f"Execution error: {e}")
            return False, "", str(e)

    def run_interactive(self, command, cwd=None):
        """Run a command in a new terminal window (Windows)."""
        try:
            if self._is_windows:
                subprocess.Popen(
                    f'start cmd /k "{command}"',
                    shell=True,
                    cwd=cwd,
                )
            else:
                terminal = self._find_terminal()
                if terminal:
                    subprocess.Popen([terminal, "-e", command], cwd=cwd)
                else:
                    return self.run(command, cwd=cwd)
            return True, "Opened in new terminal", ""
        except Exception as e:
            logger.error(f"Interactive exec error: {e}")
            return False, "", str(e)

    def _find_terminal(self):
        for term in ["gnome-terminal", "xterm", "konsole", "xfce4-terminal"]:
            try:
                subprocess.run(["which", term], capture_output=True, check=True)
                return term
            except (subprocess.CalledProcessError, FileNotFoundError):
                continue
        return None

    def open_application(self, app_name):
        """Open an application by name."""
        app_map = {
            "chrome": "start chrome" if self._is_windows else "google-chrome",
            "google chrome": "start chrome" if self._is_windows else "google-chrome",
            "firefox": "start firefox" if self._is_windows else "firefox",
            "notepad": "notepad" if self._is_windows else "gedit",
            "calculator": "calc" if self._is_windows else "gnome-calculator",
            "terminal": "start cmd" if self._is_windows else "gnome-terminal",
            "cmd": "start cmd",
            "powershell": "start powershell",
            "explorer": "explorer" if self._is_windows else "nautilus",
            "file explorer": "explorer" if self._is_windows else "nautilus",
            "task manager": "taskmgr" if self._is_windows else "gnome-system-monitor",
            "vscode": "code",
            "visual studio code": "code",
        }

        app_lower = app_name.lower().strip()
        cmd = app_map.get(app_lower)

        if cmd:
            return self.run(cmd)

        if self._is_windows:
            return self.run(f"start {app_name}")
        return self.run(app_name)

    def get_history(self, n=10):
        return self._history[-n:]

    def pip_install(self, package):
        """Install a Python package."""
        return self.run(f"{sys.executable} -m pip install {package}", timeout=120)

    def check_command_exists(self, command):
        """Check if a command exists on the system."""
        if self._is_windows:
            success, _, _ = self.run(f"where {command}")
        else:
            success, _, _ = self.run(f"which {command}")
        return success
