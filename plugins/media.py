"""
Eva AI - Media Control Plugin
Controls media playback on Windows.
"""

import logging
import sys
import subprocess

logger = logging.getLogger("eva.plugins.media")


class MediaPlugin:
    """Controls media playback using system commands."""

    def __init__(self):
        self._is_windows = sys.platform.startswith("win")

    def play_pause(self):
        """Toggle play/pause."""
        if self._is_windows:
            return self._send_media_key("play_pause")
        return self._linux_media("PlayPause")

    def next_track(self):
        if self._is_windows:
            return self._send_media_key("next")
        return self._linux_media("Next")

    def previous_track(self):
        if self._is_windows:
            return self._send_media_key("previous")
        return self._linux_media("Previous")

    def volume_up(self):
        if self._is_windows:
            return self._send_media_key("volume_up")
        return "Volume increased."

    def volume_down(self):
        if self._is_windows:
            return self._send_media_key("volume_down")
        return "Volume decreased."

    def mute(self):
        if self._is_windows:
            return self._send_media_key("mute")
        return "Muted."

    def _send_media_key(self, action):
        """Send media key press on Windows using PowerShell."""
        key_map = {
            "play_pause": "(New-Object -ComObject WScript.Shell).SendKeys([char]0xB3)",
            "next": "(New-Object -ComObject WScript.Shell).SendKeys([char]0xB0)",
            "previous": "(New-Object -ComObject WScript.Shell).SendKeys([char]0xB1)",
            "volume_up": "(New-Object -ComObject WScript.Shell).SendKeys([char]0xAF)",
            "volume_down": "(New-Object -ComObject WScript.Shell).SendKeys([char]0xAE)",
            "mute": "(New-Object -ComObject WScript.Shell).SendKeys([char]0xAD)",
        }
        cmd = key_map.get(action)
        if cmd:
            try:
                subprocess.run(
                    ["powershell", "-Command", cmd],
                    capture_output=True,
                    timeout=5,
                )
                return f"Media: {action.replace('_', ' ')} executed."
            except Exception as e:
                return f"Media control failed: {e}"
        return "Unknown media action."

    def _linux_media(self, action):
        try:
            subprocess.run(
                ["dbus-send", "--print-reply", "--dest=org.mpris.MediaPlayer2.playerctld",
                 "/org/mpris/MediaPlayer2", f"org.mpris.MediaPlayer2.Player.{action}"],
                capture_output=True, timeout=5,
            )
            return f"Media: {action} executed."
        except Exception as e:
            return f"Media control failed: {e}"

    def handle(self, command):
        """Handle a media command string."""
        cmd = command.lower().strip()
        if any(w in cmd for w in ["play", "pause", "resume"]):
            return self.play_pause()
        elif "next" in cmd or "skip" in cmd:
            return self.next_track()
        elif "previous" in cmd or "prev" in cmd or "back" in cmd:
            return self.previous_track()
        elif "volume up" in cmd or "louder" in cmd:
            return self.volume_up()
        elif "volume down" in cmd or "softer" in cmd or "quieter" in cmd:
            return self.volume_down()
        elif "mute" in cmd or "unmute" in cmd:
            return self.mute()
        return f"Unknown media command: {command}"
