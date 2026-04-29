"""
Eva AI - File Operations Plugin
Create, delete, rename, list, and manage files/folders.
"""

import os
import shutil
import logging
from pathlib import Path

logger = logging.getLogger("eva.plugins.file_ops")


class FileOpsPlugin:
    """File and folder management."""

    def create_file(self, filepath, content=""):
        try:
            path = Path(filepath)
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content, encoding="utf-8")
            return f"Created file: {path}"
        except Exception as e:
            return f"Failed to create file: {e}"

    def create_folder(self, folderpath):
        try:
            path = Path(folderpath)
            path.mkdir(parents=True, exist_ok=True)
            return f"Created folder: {path}"
        except Exception as e:
            return f"Failed to create folder: {e}"

    def delete(self, filepath):
        try:
            path = Path(filepath)
            if path.is_file():
                path.unlink()
                return f"Deleted file: {path}"
            elif path.is_dir():
                shutil.rmtree(path)
                return f"Deleted folder: {path}"
            return f"Not found: {path}"
        except Exception as e:
            return f"Failed to delete: {e}"

    def rename(self, old_path, new_path):
        try:
            Path(old_path).rename(new_path)
            return f"Renamed: {old_path} -> {new_path}"
        except Exception as e:
            return f"Failed to rename: {e}"

    def move(self, src, dst):
        try:
            shutil.move(str(src), str(dst))
            return f"Moved: {src} -> {dst}"
        except Exception as e:
            return f"Failed to move: {e}"

    def copy(self, src, dst):
        try:
            src_path = Path(src)
            if src_path.is_file():
                shutil.copy2(str(src), str(dst))
            elif src_path.is_dir():
                shutil.copytree(str(src), str(dst))
            return f"Copied: {src} -> {dst}"
        except Exception as e:
            return f"Failed to copy: {e}"

    def list_dir(self, dirpath="."):
        try:
            path = Path(dirpath)
            if not path.exists():
                return f"Directory not found: {path}"
            items = []
            for item in sorted(path.iterdir()):
                prefix = "[DIR]" if item.is_dir() else "[FILE]"
                size = ""
                if item.is_file():
                    size_bytes = item.stat().st_size
                    if size_bytes > 1024 * 1024:
                        size = f" ({size_bytes / (1024*1024):.1f} MB)"
                    elif size_bytes > 1024:
                        size = f" ({size_bytes / 1024:.1f} KB)"
                    else:
                        size = f" ({size_bytes} B)"
                items.append(f"  {prefix} {item.name}{size}")
            if items:
                return f"Contents of {path}:\n" + "\n".join(items)
            return f"Directory is empty: {path}"
        except Exception as e:
            return f"Failed to list directory: {e}"

    def read_file(self, filepath, max_chars=5000):
        try:
            path = Path(filepath)
            if not path.exists():
                return f"File not found: {path}"
            text = path.read_text(encoding="utf-8")
            if len(text) > max_chars:
                return text[:max_chars] + f"\n... (truncated, {len(text)} total chars)"
            return text
        except Exception as e:
            return f"Failed to read file: {e}"

    def search_files(self, directory, pattern):
        try:
            path = Path(directory)
            matches = list(path.rglob(pattern))
            if matches:
                results = [f"  {m}" for m in matches[:20]]
                text = f"Found {len(matches)} matches:\n" + "\n".join(results)
                if len(matches) > 20:
                    text += f"\n  ... and {len(matches) - 20} more"
                return text
            return f"No files matching '{pattern}' in {directory}"
        except Exception as e:
            return f"Search failed: {e}"
