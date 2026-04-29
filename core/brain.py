"""
Eva AI - Brain / Intent Recognition
Routes user commands to the appropriate handler.
Uses rule-based matching first (no API calls), then LLM for complex queries.
"""

import re
import logging
from enum import Enum

logger = logging.getLogger("eva.brain")


class Intent(Enum):
    OPEN_APP = "open_app"
    CLOSE_APP = "close_app"
    SYSTEM_COMMAND = "system_command"
    SEARCH_WEB = "search_web"
    BROWSE_URL = "browse_url"
    FILE_OPERATION = "file_operation"
    MEDIA_CONTROL = "media_control"
    SET_REMINDER = "set_reminder"
    LIST_TASKS = "list_tasks"
    SYSTEM_INFO = "system_info"
    TRANSLATE = "translate"
    GENERATE_CODE = "generate_code"
    GENERATE_DOC = "generate_doc"
    CONVERSATION = "conversation"
    API_KEY_MANAGE = "api_key_manage"
    SETTINGS = "settings"
    HELP = "help"
    SELF_UPGRADE = "self_upgrade"
    SHUTDOWN = "shutdown"
    UNKNOWN = "unknown"


INTENT_PATTERNS = [
    (Intent.SHUTDOWN, [
        r"^(exit|quit|bye|goodbye|stop|shutdown|close yourself|shut down)",
        r"eva.*\b(exit|quit|shutdown|bye)\b",
    ]),
    (Intent.HELP, [
        r"^(help|what can you do|commands|capabilities)",
        r"show.*help",
    ]),
    (Intent.OPEN_APP, [
        r"^open\s+(.+)",
        r"^launch\s+(.+)",
        r"^start\s+(.+)",
        r"^run\s+(.+)",
    ]),
    (Intent.CLOSE_APP, [
        r"^close\s+(.+)",
        r"^kill\s+(.+)",
        r"^stop\s+(.+)",
        r"^end\s+(.+)",
    ]),
    (Intent.SEARCH_WEB, [
        r"^search\s+(?:for\s+)?(.+)",
        r"^google\s+(.+)",
        r"^look up\s+(.+)",
        r"^find\s+(?:information\s+)?(?:about\s+)?(.+)",
    ]),
    (Intent.BROWSE_URL, [
        r"^(?:go to|open|browse|visit|navigate to)\s+(https?://\S+)",
        r"^(?:go to|open|browse|visit)\s+(\S+\.\S+)",
    ]),
    (Intent.MEDIA_CONTROL, [
        r"^(play|pause|stop|next|previous|skip|resume|mute|unmute|volume)\b",
    ]),
    (Intent.FILE_OPERATION, [
        r"^(?:create|make|delete|remove|rename|move|copy|list|show)\s+(?:a\s+)?(?:file|folder|directory)\b",
        r"^(?:create|make)\s+(?:a\s+)?(?:new\s+)?\w+\s+(?:file|folder)",
    ]),
    (Intent.SET_REMINDER, [
        r"^remind\s+me\b",
        r"^set\s+(?:a\s+)?reminder\b",
        r"^add\s+(?:a\s+)?(?:task|reminder|todo)\b",
        r"^schedule\b",
    ]),
    (Intent.LIST_TASKS, [
        r"^(?:list|show|what are)\s+(?:my\s+)?(?:tasks|reminders|todos)",
    ]),
    (Intent.SYSTEM_INFO, [
        r"^(?:system|cpu|memory|ram|disk|battery|network|ip|processes?)\s*(?:info|status|usage|stats)?$",
        r"^(?:show|what|check)\s+(?:my\s+)?(?:system|cpu|memory|ram|disk|battery|ip|network)",
        r"^how much\s+(?:cpu|memory|ram|disk|storage)",
        r"^what\s+(?:is|are)\s+(?:my\s+)?(?:ip|specs|system)",
    ]),
    (Intent.TRANSLATE, [
        r"^translate\s+(.+)",
        r"^say\s+.+\s+in\s+\w+$",
    ]),
    (Intent.GENERATE_CODE, [
        r"^(?:write|generate|create|make|code|debug|fix)\s+(?:a\s+)?(?:\w+\s+)?(?:code|script|program|function|class)\b",
        r"^debug\s+",
        r"^(?:fix|solve|resolve)\s+(?:this|my|the)\s+(?:code|bug|error|issue)",
    ]),
    (Intent.GENERATE_DOC, [
        r"^(?:create|make|generate|write)\s+(?:a\s+)?(?:doc|document|report|pdf|ppt|presentation)\b",
    ]),
    (Intent.SYSTEM_COMMAND, [
        r"^(?:run command|execute|cmd|terminal|shell)\s+(.+)",
        r"^(?:ping|ipconfig|ifconfig|netstat|tasklist|dir|ls|cat|type|echo|mkdir|rmdir)\b",
    ]),
    (Intent.API_KEY_MANAGE, [
        r"^(?:add|set|update|remove|show|list)\s+(?:my\s+)?(?:api|key)\b",
        r"^api\s+(?:key|status|keys)\b",
    ]),
    (Intent.SETTINGS, [
        r"^(?:set|change|update|configure)\s+(?:my\s+)?(?:voice|speed|volume|settings?)\b",
        r"^(?:settings?|preferences?|config)\b",
    ]),
    (Intent.SELF_UPGRADE, [
        r"^(?:upgrade|update|improve)\s+(?:yourself|your)\b",
        r"^learn\s+(?:to|how)\b",
        r"^add\s+(?:a\s+)?(?:new\s+)?(?:capability|feature|skill|plugin)\b",
    ]),
]


class Brain:
    """Intent recognition and command routing."""

    def __init__(self, api_manager=None):
        self._api_manager = api_manager
        self._compiled_patterns = []
        for intent, patterns in INTENT_PATTERNS:
            compiled = [re.compile(p, re.IGNORECASE) for p in patterns]
            self._compiled_patterns.append((intent, compiled))

    def classify(self, text):
        """Classify user input into an intent. Returns (Intent, extracted_args)."""
        if not text or not text.strip():
            return Intent.UNKNOWN, {}

        cleaned = text.strip()

        for prefix in ["eva ", "hey eva ", "eva, ", "hey eva, "]:
            if cleaned.lower().startswith(prefix):
                cleaned = cleaned[len(prefix):].strip()
                break

        for intent, patterns in self._compiled_patterns:
            for pattern in patterns:
                match = pattern.match(cleaned)
                if match:
                    args = {"raw": cleaned, "groups": match.groups()}
                    if match.groups():
                        args["target"] = match.group(1).strip()
                    logger.debug(f"Intent: {intent.value} | Args: {args}")
                    return intent, args

        return self._classify_with_llm(cleaned)

    def _classify_with_llm(self, text):
        """Use LLM for complex intent classification."""
        if self._api_manager:
            try:
                prompt = (
                    "Classify this user command into one category. "
                    "Reply with ONLY the category name.\n"
                    "Categories: conversation, system_command, search_web, "
                    "generate_code, generate_doc, file_operation, translate, "
                    "open_app, media_control, system_info, unknown\n"
                    f'Command: "{text}"\nCategory:'
                )
                result = self._api_manager.query(prompt, max_tokens=20)
                if result:
                    category = result.strip().lower().replace(" ", "_")
                    try:
                        intent = Intent(category)
                        return intent, {"raw": text}
                    except ValueError:
                        pass
            except Exception as e:
                logger.debug(f"LLM classification failed: {e}")

        if "?" in text or any(
            text.lower().startswith(w) for w in [
                "what", "who", "where", "when", "why", "how",
                "tell me", "do you", "can you", "are you",
                "i want", "i need", "please",
            ]
        ):
            return Intent.CONVERSATION, {"raw": text}

        return Intent.UNKNOWN, {"raw": text}

    def get_response_prompt(self, text, conversation_context=""):
        """Build a prompt for generating a conversational response."""
        return (
            "You are Eva, a helpful AI assistant similar to JARVIS. "
            "You are running on the user's Windows computer with full access. "
            "Be concise, friendly, and helpful. "
            "If the user asks you to do something, explain what you're doing.\n\n"
            f"{conversation_context}\n"
            f"User: {text}\n"
            "Eva:"
        )
