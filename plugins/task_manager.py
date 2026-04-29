"""
Eva AI - Task Manager Plugin
Reminders, to-do lists, and scheduling.
"""

import json
import logging
import re
from datetime import datetime, timedelta
from pathlib import Path

logger = logging.getLogger("eva.plugins.task_manager")

TASKS_FILE = Path(__file__).parent.parent / "data" / "tasks" / "tasks.json"


class TaskManagerPlugin:
    """Manages tasks, reminders, and schedules."""

    def __init__(self):
        self._tasks = []
        self._load()

    def _load(self):
        TASKS_FILE.parent.mkdir(parents=True, exist_ok=True)
        if TASKS_FILE.exists():
            try:
                with open(TASKS_FILE, "r") as f:
                    self._tasks = json.load(f)
            except (json.JSONDecodeError, IOError):
                self._tasks = []

    def _save(self):
        with open(TASKS_FILE, "w") as f:
            json.dump(self._tasks, f, indent=2, default=str)

    def add_task(self, description, due=None, priority="normal"):
        task = {
            "id": len(self._tasks) + 1,
            "description": description,
            "created": datetime.now().isoformat(),
            "due": due,
            "priority": priority,
            "done": False,
        }
        self._tasks.append(task)
        self._save()
        result = f"Task added: {description}"
        if due:
            result += f" (due: {due})"
        return result

    def list_tasks(self, show_done=False):
        active = [t for t in self._tasks if show_done or not t["done"]]
        if not active:
            return "No active tasks."
        lines = ["Your tasks:"]
        for t in active:
            status = "[DONE]" if t["done"] else f"[{t.get('priority', 'normal').upper()}]"
            due = f" (due: {t['due']})" if t.get("due") else ""
            lines.append(f"  {t['id']}. {status} {t['description']}{due}")
        return "\n".join(lines)

    def complete_task(self, task_id):
        for t in self._tasks:
            if t["id"] == task_id:
                t["done"] = True
                self._save()
                return f"Task {task_id} marked as done: {t['description']}"
        return f"Task {task_id} not found."

    def remove_task(self, task_id):
        for i, t in enumerate(self._tasks):
            if t["id"] == task_id:
                removed = self._tasks.pop(i)
                self._save()
                return f"Removed task: {removed['description']}"
        return f"Task {task_id} not found."

    def get_due_reminders(self):
        """Get tasks that are due now or overdue."""
        now = datetime.now()
        due = []
        for t in self._tasks:
            if t["done"] or not t.get("due"):
                continue
            try:
                due_dt = datetime.fromisoformat(t["due"])
                if due_dt <= now:
                    due.append(t)
            except (ValueError, TypeError):
                pass
        return due

    def parse_reminder(self, text):
        """Parse natural language reminder text."""
        time_patterns = [
            (r"in (\d+) minutes?", lambda m: timedelta(minutes=int(m))),
            (r"in (\d+) hours?", lambda m: timedelta(hours=int(m))),
            (r"in (\d+) days?", lambda m: timedelta(days=int(m))),
            (r"tomorrow", lambda _: timedelta(days=1)),
        ]

        due = None
        clean_text = text

        for pattern, delta_fn in time_patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                delta = delta_fn(match.group(1) if match.lastindex else None)
                due = (datetime.now() + delta).isoformat()
                clean_text = re.sub(pattern, "", text, flags=re.IGNORECASE).strip()
                break

        for prefix in [
            "remind me to ", "remind me ", "set a reminder to ",
            "set reminder ", "add task ", "add a task ",
            "add todo ", "add a todo ", "to ",
        ]:
            if clean_text.lower().startswith(prefix):
                clean_text = clean_text[len(prefix):]
                break

        return clean_text.strip(), due
