"""
Eva AI - Failure Reporting System
Logs failures, generates reports, and tracks issues for self-improvement.
"""

import json
import logging
from datetime import datetime
from pathlib import Path

logger = logging.getLogger("eva.upgrade.failure_report")

REPORTS_DIR = Path(__file__).parent.parent / "data" / "reports"


class FailureReporter:
    """Tracks and reports task failures for self-improvement."""

    def __init__(self):
        REPORTS_DIR.mkdir(parents=True, exist_ok=True)
        self._reports = []
        self._load()

    def _load(self):
        report_file = REPORTS_DIR / "failures.json"
        if report_file.exists():
            try:
                with open(report_file, "r") as f:
                    self._reports = json.load(f)
            except (json.JSONDecodeError, IOError):
                self._reports = []

    def _save(self):
        report_file = REPORTS_DIR / "failures.json"
        with open(report_file, "w") as f:
            json.dump(self._reports[-100:], f, indent=2, default=str)

    def report(self, task, error, context=None):
        """Log a failure for a task."""
        report = {
            "id": len(self._reports) + 1,
            "timestamp": datetime.now().isoformat(),
            "task": task,
            "error": str(error),
            "context": context or {},
            "resolved": False,
            "resolution": None,
        }
        self._reports.append(report)
        self._save()
        logger.warning(f"Failure #{report['id']}: {task} - {error}")

        report_text = self._generate_report_text(report)
        report_path = REPORTS_DIR / f"failure_{report['id']}_{datetime.now():%Y%m%d_%H%M%S}.txt"
        report_path.write_text(report_text, encoding="utf-8")

        return report

    def _generate_report_text(self, report):
        return (
            f"Eva AI - Failure Report #{report['id']}\n"
            f"{'=' * 50}\n"
            f"Timestamp: {report['timestamp']}\n"
            f"Task: {report['task']}\n"
            f"Error: {report['error']}\n"
            f"Context: {json.dumps(report.get('context', {}), indent=2)}\n"
            f"{'=' * 50}\n\n"
            f"Suggested Fix Prompt:\n"
            f"Write Python code to handle the following task that Eva AI failed to perform:\n"
            f"Task: {report['task']}\n"
            f"Error encountered: {report['error']}\n"
            f"The code should be a standalone function that can be added as a plugin.\n"
            f"It should handle errors gracefully and return a string result.\n"
        )

    def get_upgrade_prompt(self, report):
        """Generate a prompt for self-upgrade based on a failure."""
        return (
            f"Write a Python plugin for Eva AI assistant to handle this task:\n"
            f"Task: {report['task']}\n"
            f"Previous error: {report['error']}\n\n"
            f"Requirements:\n"
            f"- Create a class with an 'execute' method that takes a string argument\n"
            f"- Handle errors gracefully with try/except\n"
            f"- Return a string result\n"
            f"- Use only standard library or common packages\n"
            f"- The class should have a 'name' and 'description' attribute\n\n"
            f"Return only the Python code, no explanations.\n"
        )

    def mark_resolved(self, report_id, resolution="auto"):
        for r in self._reports:
            if r["id"] == report_id:
                r["resolved"] = True
                r["resolution"] = resolution
                self._save()
                return True
        return False

    def get_unresolved(self):
        return [r for r in self._reports if not r["resolved"]]

    def get_recent(self, n=5):
        return self._reports[-n:]

    def get_stats(self):
        total = len(self._reports)
        resolved = sum(1 for r in self._reports if r["resolved"])
        return {
            "total_failures": total,
            "resolved": resolved,
            "unresolved": total - resolved,
        }
