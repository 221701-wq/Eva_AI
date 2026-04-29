"""
Eva AI - Your Personal JARVIS-like AI Assistant
Main entry point. Handles wake word detection, voice/text input,
intent routing, task execution, and response delivery.
"""

import sys
import os
import threading
import time
import logging
import signal

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from config import Config
from utils.helpers import setup_logging
from core.display import (
    banner, info, success, warning, error, user_input,
    thinking, listening, wake_word_waiting, transcription,
    response, command_exec, command_output, api_status, prompt,
    countdown,
)
from core.brain import Brain, Intent
from core.executor import Executor
from core.conversation import Conversation
from upgrade.failure_report import FailureReporter


class Eva:
    """Main Eva AI assistant class."""

    def __init__(self):
        self.config = Config()
        self.logger = setup_logging(self.config.get("log_level", "INFO"))
        self.conversation = Conversation(self.config.get("max_conversation_history", 50))
        self.executor = Executor()
        self.failure_reporter = FailureReporter()

        self.speaker = None
        self.listener = None
        self.wake_word_detector = None
        self.api_manager = None
        self.brain = None
        self.upgrade_system = None

        self.browser_plugin = None
        self.system_plugin = None
        self.file_plugin = None
        self.task_plugin = None
        self.media_plugin = None

        self._running = False
        self._voice_available = False

    def initialize(self):
        """Initialize all modules with error handling."""
        banner()
        info("Initializing Eva AI...")

        self._init_api_manager()
        self._init_brain()
        self._init_voice()
        self._init_plugins()
        self._init_upgrade()
        self._check_first_run()

        success("Eva is ready!")
        if self._voice_available:
            info("Say 'Eva' to activate voice, or type commands below.")
        else:
            info("Voice not available. Using text input mode.")

    def _init_api_manager(self):
        info("Loading API manager...")
        try:
            from api.api_manager import APIManager
            self.api_manager = APIManager(self.config)
        except Exception as e:
            warning(f"API manager init failed: {e}")
            self.logger.error(f"API manager error: {e}")

    def _init_brain(self):
        self.brain = Brain(api_manager=self.api_manager)

    def _init_voice(self):
        if not self.config.get("stt_enabled", True):
            info("Voice input disabled in config.")
            return

        info("Loading speech engine...")
        try:
            from core.speaker import Speaker
            self.speaker = Speaker(
                rate=self.config.get("voice_speed", 175),
                volume=self.config.get("voice_volume", 0.9),
            )
        except Exception as e:
            warning(f"TTS init failed: {e}")

        try:
            from core.listener import Listener
            self.listener = Listener(
                whisper_model_size=self.config.get("whisper_model", "tiny")
            )
        except Exception as e:
            warning(f"STT init failed: {e}")

        try:
            from core.wake_word import WakeWordDetector
            self.wake_word_detector = WakeWordDetector(
                wake_word=self.config.get("wake_word", "eva"),
                sensitivity=self.config.get("wake_word_sensitivity", 0.6),
            )
            if self.wake_word_detector.is_available:
                self._voice_available = True
            else:
                info("No microphone detected. Voice input disabled.")
        except Exception as e:
            warning(f"Wake word detector init failed: {e}")

    def _init_plugins(self):
        info("Loading plugins...")
        try:
            from plugins.system_info import SystemInfoPlugin
            self.system_plugin = SystemInfoPlugin()
        except Exception as e:
            self.logger.warning(f"System plugin: {e}")

        try:
            from plugins.file_ops import FileOpsPlugin
            self.file_plugin = FileOpsPlugin()
        except Exception as e:
            self.logger.warning(f"File plugin: {e}")

        try:
            from plugins.task_manager import TaskManagerPlugin
            self.task_plugin = TaskManagerPlugin()
        except Exception as e:
            self.logger.warning(f"Task plugin: {e}")

        try:
            from plugins.media import MediaPlugin
            self.media_plugin = MediaPlugin()
        except Exception as e:
            self.logger.warning(f"Media plugin: {e}")

        try:
            from plugins.browser import BrowserPlugin
            self.browser_plugin = BrowserPlugin()
        except Exception as e:
            self.logger.warning(f"Browser plugin: {e}")

    def _init_upgrade(self):
        try:
            from upgrade.self_upgrade import SelfUpgrade
            self.upgrade_system = SelfUpgrade(self.api_manager, self.failure_reporter)
        except Exception as e:
            self.logger.warning(f"Upgrade system: {e}")

    def _check_first_run(self):
        """Check for API keys on first run."""
        has_any_key = False
        for provider in ["huggingface", "groq", "nvidia_nim", "openrouter"]:
            if self.config.get_api_key(provider):
                has_any_key = True
                break

        if not has_any_key:
            print()
            warning("No API keys configured. Eva will work with limited capabilities.")
            info("To add API keys, type: add api key")
            info("Supported: huggingface, groq, nvidia_nim, openrouter, camb_ai")
            info("Example: set huggingface key hf_xxxxxxxxxxxx")
            print()

    def run(self):
        """Main run loop."""
        self._running = True
        signal.signal(signal.SIGINT, self._signal_handler)

        voice_thread = None
        if self._voice_available:
            voice_thread = threading.Thread(target=self._voice_loop, daemon=True)
            voice_thread.start()

        reminder_thread = threading.Thread(target=self._reminder_loop, daemon=True)
        reminder_thread.start()

        self._text_loop()

    def _signal_handler(self, signum, frame):
        info("\nShutting down...")
        self._running = False
        self._cleanup()
        sys.exit(0)

    def _voice_loop(self):
        """Background loop: listen for wake word, then capture command."""
        while self._running:
            try:
                wake_word_waiting()
                detected = self.wake_word_detector.wait_for_wake_word(timeout=None)
                if not detected or not self._running:
                    continue

                if self.speaker:
                    self.speaker.speak("Yes?")
                listening()

                text = self.listener.listen() if self.listener else None
                if text:
                    transcription(text)
                    wait_secs = self.config.get("command_wait_seconds", 3)
                    countdown(wait_secs, "Executing in")

                    self.conversation.add_user(text)
                    result = self._process_command(text)
                    if result:
                        response(result)
                        self.conversation.add_assistant(result)
                        if self.speaker:
                            short_response = result[:300] if len(result) > 300 else result
                            self.speaker.speak(short_response)
                else:
                    info("Didn't catch that. Say 'Eva' again.")

            except Exception as e:
                self.logger.error(f"Voice loop error: {e}")
                time.sleep(1)

    def _text_loop(self):
        """Text input loop running in main thread."""
        while self._running:
            try:
                text = prompt()
                if text is None:
                    continue
                text = text.strip()
                if not text:
                    continue

                user_input(text)
                self.conversation.add_user(text)
                result = self._process_command(text)
                if result:
                    response(result)
                    self.conversation.add_assistant(result)
                    if self.speaker and self.speaker.enabled:
                        short_response = result[:300] if len(result) > 300 else result
                        self.speaker.speak(short_response)

            except KeyboardInterrupt:
                self._signal_handler(None, None)
            except EOFError:
                break
            except Exception as e:
                error(f"Error: {e}")
                self.logger.error(f"Text loop error: {e}", exc_info=True)

    def _reminder_loop(self):
        """Check for due reminders periodically."""
        while self._running:
            try:
                if self.task_plugin:
                    due = self.task_plugin.get_due_reminders()
                    for task in due:
                        msg = f"Reminder: {task['description']}"
                        info(msg)
                        if self.speaker:
                            self.speaker.speak(msg)
                        self.task_plugin.complete_task(task["id"])
            except Exception as e:
                self.logger.debug(f"Reminder check error: {e}")
            time.sleep(60)

    def _process_command(self, text):
        """Route and execute a user command."""
        intent, args = self.brain.classify(text)
        self.logger.info(f"Intent: {intent.value} | Text: {text}")
        thinking()

        try:
            return self._handle_intent(intent, args, text)
        except Exception as e:
            self.logger.error(f"Command processing error: {e}", exc_info=True)
            self._handle_failure(text, e)
            return f"Sorry, I encountered an error: {e}"

    def _handle_intent(self, intent, args, raw_text):
        """Handle classified intent."""
        target = args.get("target", args.get("raw", raw_text))

        if intent == Intent.SHUTDOWN:
            info("Goodbye!")
            if self.speaker:
                self.speaker.speak_sync("Goodbye! Shutting down.")
            self._running = False
            self._cleanup()
            sys.exit(0)

        elif intent == Intent.HELP:
            return self._show_help()

        elif intent == Intent.OPEN_APP:
            command_exec(f"Opening: {target}")
            success_flag, output, err = self.executor.open_application(target)
            return f"Opened {target}" if success_flag else f"Failed to open {target}: {err or output}"

        elif intent == Intent.CLOSE_APP:
            if sys.platform.startswith("win"):
                cmd = f"taskkill /IM {target}.exe /F"
            else:
                cmd = f"pkill -f {target}"
            command_exec(cmd)
            success_flag, output, err = self.executor.run(cmd)
            return f"Closed {target}" if success_flag else f"Could not close {target}: {err}"

        elif intent == Intent.SEARCH_WEB:
            if self.browser_plugin and self.browser_plugin.available:
                return self.browser_plugin.search(target)
            import webbrowser
            url = f"https://www.google.com/search?q={target.replace(' ', '+')}"
            webbrowser.open(url)
            return f"Searching for: {target}"

        elif intent == Intent.BROWSE_URL:
            if self.browser_plugin and self.browser_plugin.available:
                return self.browser_plugin.open_url(target)
            import webbrowser
            url = target if target.startswith("http") else f"https://{target}"
            webbrowser.open(url)
            return f"Opening: {url}"

        elif intent == Intent.SYSTEM_COMMAND:
            cmd = target
            for prefix in ["run command ", "execute ", "cmd ", "terminal ", "shell "]:
                if cmd.lower().startswith(prefix):
                    cmd = cmd[len(prefix):]
                    break
            command_exec(cmd)
            success_flag, output, err = self.executor.run(cmd)
            if output:
                command_output(output)
            if err and not success_flag:
                command_output(f"Error: {err}")
            return output if success_flag else f"Command failed: {err or output}"

        elif intent == Intent.SYSTEM_INFO:
            if self.system_plugin:
                raw = raw_text.lower()
                if "cpu" in raw:
                    return self.system_plugin.get_cpu()
                elif "memory" in raw or "ram" in raw:
                    return self.system_plugin.get_memory()
                elif "disk" in raw or "storage" in raw:
                    return self.system_plugin.get_disk()
                elif "network" in raw or "ip" in raw:
                    return self.system_plugin.get_ip()
                elif "process" in raw:
                    return self.system_plugin.get_processes()
                return self.system_plugin.get_summary()
            return "System monitoring not available (install psutil)."

        elif intent == Intent.FILE_OPERATION:
            return self._handle_file_operation(raw_text)

        elif intent == Intent.SET_REMINDER:
            if self.task_plugin:
                desc, due = self.task_plugin.parse_reminder(raw_text)
                return self.task_plugin.add_task(desc, due=due)
            return "Task manager not available."

        elif intent == Intent.LIST_TASKS:
            if self.task_plugin:
                return self.task_plugin.list_tasks()
            return "Task manager not available."

        elif intent == Intent.MEDIA_CONTROL:
            if self.media_plugin:
                return self.media_plugin.handle(raw_text)
            return "Media control not available."

        elif intent == Intent.TRANSLATE:
            parts = raw_text.lower().split(" to ", 1)
            if len(parts) == 2:
                text_to_translate = parts[0].replace("translate ", "").strip()
                target_lang = parts[1].strip()
            else:
                parts = raw_text.lower().split(" in ", 1)
                if len(parts) == 2:
                    text_to_translate = parts[0].replace("translate ", "").strip()
                    target_lang = parts[1].strip()
                else:
                    text_to_translate = raw_text.replace("translate ", "").strip()
                    target_lang = "english"

            if self.api_manager:
                result = self.api_manager.translate(text_to_translate, target_lang)
                if result:
                    return f"Translation ({target_lang}): {result}"
            return "Translation requires an API key. Add one with: add api key"

        elif intent == Intent.GENERATE_CODE:
            if self.api_manager:
                result = self.api_manager.generate_code(raw_text)
                if result:
                    return f"Generated code:\n```\n{result}\n```"
            return "Code generation requires an API key."

        elif intent == Intent.GENERATE_DOC:
            if self.api_manager:
                result = self.api_manager.query(
                    f"Generate the content for: {raw_text}. Be detailed and professional.",
                    max_tokens=1024,
                )
                if result:
                    return result
            return "Document generation requires an API key."

        elif intent == Intent.API_KEY_MANAGE:
            return self._handle_api_key_command(raw_text)

        elif intent == Intent.SETTINGS:
            return self._handle_settings(raw_text)

        elif intent == Intent.SELF_UPGRADE:
            return self._handle_self_upgrade(raw_text)

        elif intent == Intent.CONVERSATION:
            if self.api_manager:
                context = self.conversation.get_context_prompt(5)
                result = self.api_manager.chat(raw_text, context=context)
                if result:
                    return result
            return self._fallback_response(raw_text)

        elif intent == Intent.UNKNOWN:
            if self.api_manager:
                context = self.conversation.get_context_prompt(5)
                result = self.api_manager.chat(raw_text, context=context)
                if result:
                    return result
            return self._fallback_response(raw_text)

        return f"I heard you say: '{raw_text}'. I'm not sure how to handle that yet."

    def _handle_file_operation(self, text):
        if not self.file_plugin:
            return "File operations plugin not available."

        lower = text.lower()
        words = text.split()

        if "list" in lower or "show" in lower:
            path = words[-1] if len(words) > 2 else "."
            return self.file_plugin.list_dir(path)
        elif "create" in lower and ("folder" in lower or "directory" in lower):
            name = words[-1] if len(words) > 2 else "new_folder"
            return self.file_plugin.create_folder(name)
        elif "create" in lower and "file" in lower:
            name = words[-1] if len(words) > 2 else "new_file.txt"
            return self.file_plugin.create_file(name)
        elif "delete" in lower or "remove" in lower:
            name = words[-1]
            return self.file_plugin.delete(name)
        elif "read" in lower:
            name = words[-1]
            return self.file_plugin.read_file(name)

        return "I can create, delete, list, read files and folders. Be more specific."

    def _handle_api_key_command(self, text):
        lower = text.lower()

        if "status" in lower or "list" in lower or "show" in lower:
            status = self.config.get_api_status()
            api_status(status)
            return "API status displayed above."

        parts = text.split()
        if len(parts) >= 4 and ("set" in lower or "add" in lower):
            provider = None
            key = parts[-1]
            for name in ["huggingface", "groq", "nvidia_nim", "openrouter", "camb_ai"]:
                if name in lower or name.replace("_", " ") in lower:
                    provider = name
                    break
            if provider:
                self.config.set_api_key(provider, key)
                if self.api_manager:
                    self.api_manager.add_provider(provider, key)
                return f"API key for {provider} has been saved."

        return (
            "API Key Management:\n"
            "  set [provider] key [YOUR_KEY] - Add a key\n"
            "  api status - Show all keys status\n"
            "Providers: huggingface, groq, nvidia_nim, openrouter, camb_ai"
        )

    def _handle_settings(self, text):
        lower = text.lower()
        if "voice" in lower and ("off" in lower or "disable" in lower):
            if self.speaker:
                self.speaker.toggle()
                return "Voice output disabled."
        elif "voice" in lower and ("on" in lower or "enable" in lower):
            if self.speaker:
                self.speaker.toggle()
                return "Voice output enabled."

        return (
            "Settings:\n"
            "  voice on/off - Toggle speech output\n"
            "  Current wake word: " + self.config.get("wake_word", "eva") + "\n"
            "  Whisper model: " + self.config.get("whisper_model", "tiny")
        )

    def _handle_self_upgrade(self, text):
        if not self.upgrade_system:
            return "Self-upgrade system not available."

        if "list" in text.lower() or "plugins" in text.lower():
            return self.upgrade_system.list_plugins()

        return (
            "Self-upgrade system is active. When I can't perform a task, "
            "I'll automatically try to generate and install new capabilities. "
            "You can also provide me with code to install as a plugin."
        )

    def _handle_failure(self, task, error_obj):
        """Handle a task failure with reporting and optional self-upgrade."""
        report = self.failure_reporter.report(task, str(error_obj))

        if self.config.get("auto_upgrade", True) and self.upgrade_system:
            info("Attempting self-upgrade to handle this task...")
            plugin, _ = self.upgrade_system.attempt_upgrade(task, str(error_obj))
            if plugin:
                success(f"Learned new capability: {plugin.name}")
                try:
                    result = plugin.execute(task)
                    return result
                except Exception as e:
                    self.logger.error(f"New plugin failed: {e}")

    def _fallback_response(self, text):
        """Provide a response without API access."""
        greetings = ["hello", "hi", "hey", "good morning", "good evening", "howdy"]
        if any(g in text.lower() for g in greetings):
            return "Hello! I'm Eva, your AI assistant. How can I help you?"

        if "your name" in text.lower() or "who are you" in text.lower():
            return "I'm Eva, your personal AI assistant, similar to JARVIS."

        if "time" in text.lower():
            from datetime import datetime
            now = datetime.now()
            return f"The current time is {now.strftime('%I:%M %p')} on {now.strftime('%A, %B %d, %Y')}."

        if "date" in text.lower():
            from datetime import datetime
            return f"Today is {datetime.now().strftime('%A, %B %d, %Y')}."

        return (
            f"I understand you said: '{text}'. "
            "I'd need an API key to give a detailed response. "
            "Type 'add api key' to configure one."
        )

    def _show_help(self):
        return (
            "Eva AI - Available Commands:\n"
            "  Voice: Say 'Eva' to activate, then speak your command\n"
            "  Text: Type any command below\n\n"
            "  open [app]         - Open an application\n"
            "  close [app]        - Close an application\n"
            "  search [query]     - Search the web\n"
            "  system info        - Show system status\n"
            "  remind me [task]   - Set a reminder\n"
            "  list tasks         - Show your tasks\n"
            "  translate [text]   - Translate text\n"
            "  run command [cmd]  - Execute a terminal command\n"
            "  create file/folder - File operations\n"
            "  play/pause/next    - Media control\n"
            "  add api key        - Configure API keys\n"
            "  api status         - Show API usage\n"
            "  settings           - View/change settings\n"
            "  help               - Show this help\n"
            "  exit               - Shutdown Eva\n"
        )

    def _cleanup(self):
        """Clean up resources."""
        if self.speaker:
            self.speaker.stop()
        if self.wake_word_detector:
            self.wake_word_detector.stop()
        if self.browser_plugin:
            self.browser_plugin.close()


def main():
    eva = Eva()
    eva.initialize()
    eva.run()


if __name__ == "__main__":
    main()
