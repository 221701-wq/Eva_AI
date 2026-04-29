"""
Eva AI - Self-Upgrade System
Generates, tests, and installs new plugins when tasks fail.
"""

import os
import sys
import importlib
import importlib.util
import logging
import traceback
from pathlib import Path

logger = logging.getLogger("eva.upgrade.self_upgrade")

PLUGINS_DIR = Path(__file__).parent.parent / "data" / "plugins"


class SelfUpgrade:
    """Handles Eva's self-improvement by generating and installing new plugins."""

    def __init__(self, api_manager, failure_reporter):
        self.api_manager = api_manager
        self.failure_reporter = failure_reporter
        self._loaded_plugins = {}
        PLUGINS_DIR.mkdir(parents=True, exist_ok=True)
        self._load_custom_plugins()

    def _load_custom_plugins(self):
        """Load all custom plugins from the plugins directory."""
        for py_file in PLUGINS_DIR.glob("*.py"):
            if py_file.name.startswith("_"):
                continue
            try:
                spec = importlib.util.spec_from_file_location(py_file.stem, py_file)
                module = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(module)

                for attr_name in dir(module):
                    obj = getattr(module, attr_name)
                    if (isinstance(obj, type) and
                            hasattr(obj, "execute") and
                            hasattr(obj, "name")):
                        instance = obj()
                        self._loaded_plugins[instance.name.lower()] = instance
                        logger.info(f"Loaded custom plugin: {instance.name}")
            except Exception as e:
                logger.warning(f"Failed to load plugin {py_file}: {e}")

    def attempt_upgrade(self, task, error):
        """Try to generate a new plugin to handle a failed task."""
        report = self.failure_reporter.report(task, error)
        prompt = self.failure_reporter.get_upgrade_prompt(report)

        logger.info(f"Attempting self-upgrade for: {task}")

        code = self.api_manager.query(prompt, max_tokens=1024, temperature=0.3)
        if not code:
            logger.warning("Could not generate upgrade code (no API available).")
            return None, report

        code = self._clean_code(code)

        test_result = self._test_code(code, task)
        if not test_result["success"]:
            logger.warning(f"Generated code failed testing: {test_result['error']}")
            return None, report

        plugin_name = f"auto_plugin_{report['id']}"
        plugin_path = PLUGINS_DIR / f"{plugin_name}.py"
        plugin_path.write_text(code, encoding="utf-8")

        try:
            spec = importlib.util.spec_from_file_location(plugin_name, plugin_path)
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)

            for attr_name in dir(module):
                obj = getattr(module, attr_name)
                if (isinstance(obj, type) and
                        hasattr(obj, "execute") and
                        hasattr(obj, "name")):
                    instance = obj()
                    self._loaded_plugins[instance.name.lower()] = instance
                    self.failure_reporter.mark_resolved(report["id"], f"auto-plugin: {plugin_name}")
                    logger.info(f"Self-upgrade successful! New plugin: {instance.name}")
                    return instance, report
        except Exception as e:
            logger.error(f"Plugin installation failed: {e}")

        return None, report

    def _clean_code(self, code):
        """Extract Python code from LLM response."""
        if "```python" in code:
            code = code.split("```python", 1)[1]
            if "```" in code:
                code = code.split("```", 1)[0]
        elif "```" in code:
            code = code.split("```", 1)[1]
            if "```" in code:
                code = code.split("```", 1)[0]
        return code.strip()

    def _test_code(self, code, task):
        """Test generated code in a safe sandbox."""
        try:
            compiled = compile(code, "<upgrade>", "exec")

            safe_globals = {
                "__builtins__": {
                    "print": print, "len": len, "range": range,
                    "str": str, "int": int, "float": float,
                    "list": list, "dict": dict, "tuple": tuple,
                    "True": True, "False": False, "None": None,
                    "Exception": Exception, "isinstance": isinstance,
                    "hasattr": hasattr, "getattr": getattr,
                    "__import__": __import__,
                },
            }
            exec(compiled, safe_globals)
            return {"success": True}
        except SyntaxError as e:
            return {"success": False, "error": f"Syntax error: {e}"}
        except Exception as e:
            return {"success": False, "error": f"Runtime error: {e}"}

    def get_plugin(self, name):
        """Get a loaded custom plugin by name."""
        return self._loaded_plugins.get(name.lower())

    def list_plugins(self):
        """List all custom plugins."""
        if not self._loaded_plugins:
            return "No custom plugins installed."
        lines = ["Custom plugins:"]
        for name, plugin in self._loaded_plugins.items():
            desc = getattr(plugin, "description", "No description")
            lines.append(f"  - {name}: {desc}")
        return "\n".join(lines)

    def install_from_code(self, name, code):
        """Manually install a plugin from code string."""
        plugin_path = PLUGINS_DIR / f"{name}.py"
        plugin_path.write_text(code, encoding="utf-8")

        test = self._test_code(code, "manual install")
        if test["success"]:
            try:
                spec = importlib.util.spec_from_file_location(name, plugin_path)
                module = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(module)
                for attr_name in dir(module):
                    obj = getattr(module, attr_name)
                    if isinstance(obj, type) and hasattr(obj, "execute"):
                        instance = obj()
                        self._loaded_plugins[name] = instance
                        return f"Plugin '{name}' installed successfully."
            except Exception as e:
                return f"Plugin install failed: {e}"
        return f"Plugin code failed testing: {test.get('error', 'unknown')}"
