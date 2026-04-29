"""
Eva AI - Robust Model Downloader
Handles downloading AI models with retry logic, progress bars, and fallbacks.
"""

import os
import sys
import time
import zipfile
import hashlib
import urllib.request
import urllib.error
from pathlib import Path

BASE_DIR = Path(__file__).parent.parent.resolve()
MODELS_DIR = BASE_DIR / "models"

MODELS = {
    "vosk": {
        "name": "Vosk Speech Recognition (small)",
        "urls": [
            "https://alphacephei.com/vosk/models/vosk-model-small-en-us-0.15.zip",
            "https://github.com/alphacep/vosk-api/releases/download/v0.3.45/vosk-model-small-en-us-0.15.zip",
        ],
        "extract_dir": "vosk-model-small-en-us-0.15",
        "size_mb": 40,
        "required": True,
        "type": "zip",
    },
    "tinyllama": {
        "name": "TinyLlama 1.1B Chat (GGUF Q4_K_M)",
        "urls": [
            "https://huggingface.co/TheBloke/TinyLlama-1.1B-Chat-v1.0-GGUF/resolve/main/tinyllama-1.1b-chat-v1.0.Q4_K_M.gguf",
        ],
        "filename": "tinyllama-1.1b-chat-v1.0.Q4_K_M.gguf",
        "size_mb": 670,
        "required": False,
        "type": "file",
    },
}

WHISPER_NOTE = """
Note: The Whisper-tiny model (~150MB) is downloaded automatically by
faster-whisper on first use. No manual download needed.
"""


def _progress_bar(current, total, bar_length=40):
    if total <= 0:
        return
    fraction = current / total
    filled = int(bar_length * fraction)
    bar = "#" * filled + "-" * (bar_length - filled)
    mb_done = current / (1024 * 1024)
    mb_total = total / (1024 * 1024)
    sys.stdout.write(f"\r  [{bar}] {mb_done:.1f}/{mb_total:.1f} MB ({fraction*100:.0f}%)")
    sys.stdout.flush()


def download_file(url, dest_path, max_retries=3, timeout=60):
    """Download a file with retry logic and progress display."""
    dest_path = Path(dest_path)
    dest_path.parent.mkdir(parents=True, exist_ok=True)
    temp_path = dest_path.with_suffix(dest_path.suffix + ".part")

    for attempt in range(1, max_retries + 1):
        try:
            print(f"  Attempt {attempt}/{max_retries}: {url}")

            req = urllib.request.Request(url, headers={"User-Agent": "Eva-AI/1.0"})
            resume_pos = 0
            if temp_path.exists():
                resume_pos = temp_path.stat().st_size
                req.add_header("Range", f"bytes={resume_pos}-")
                print(f"  Resuming from {resume_pos / (1024*1024):.1f} MB...")

            response = urllib.request.urlopen(req, timeout=timeout)

            content_range = response.headers.get("Content-Range")
            if content_range:
                total_size = int(content_range.split("/")[-1])
            else:
                total_size = int(response.headers.get("Content-Length", 0))
                if resume_pos > 0 and response.status != 206:
                    resume_pos = 0
                    total_size = int(response.headers.get("Content-Length", 0))

            mode = "ab" if resume_pos > 0 and response.status == 206 else "wb"
            downloaded = resume_pos if mode == "ab" else 0
            full_total = total_size if mode == "wb" else total_size

            with open(temp_path, mode) as f:
                while True:
                    chunk = response.read(8192)
                    if not chunk:
                        break
                    f.write(chunk)
                    downloaded += len(chunk)
                    if full_total > 0:
                        _progress_bar(downloaded, full_total)

            print()
            if dest_path.exists():
                os.remove(dest_path)
            os.rename(temp_path, dest_path)
            print(f"  Downloaded: {dest_path}")
            return True

        except (urllib.error.URLError, urllib.error.HTTPError, OSError, TimeoutError) as e:
            print(f"\n  Error: {e}")
            if attempt < max_retries:
                wait = 2 ** attempt
                print(f"  Retrying in {wait}s...")
                time.sleep(wait)
            else:
                print(f"  All {max_retries} attempts failed.")
                return False

    return False


def extract_zip(zip_path, extract_to):
    """Extract a zip file with error handling."""
    try:
        print(f"  Extracting {zip_path}...")
        with zipfile.ZipFile(zip_path, "r") as zf:
            zf.extractall(extract_to)
        os.remove(zip_path)
        print(f"  Extracted to {extract_to}")
        return True
    except (zipfile.BadZipFile, OSError) as e:
        print(f"  Extraction error: {e}")
        return False


def download_model(model_key):
    """Download a single model with fallback URLs."""
    model = MODELS.get(model_key)
    if not model:
        print(f"  Unknown model: {model_key}")
        return False

    MODELS_DIR.mkdir(parents=True, exist_ok=True)
    print(f"\n{'='*50}")
    print(f"  Downloading: {model['name']}")
    print(f"  Size: ~{model['size_mb']} MB")
    print(f"{'='*50}")

    if model["type"] == "zip":
        target_dir = MODELS_DIR / model["extract_dir"]
        if target_dir.exists() and any(target_dir.iterdir()):
            print(f"  Already exists: {target_dir}")
            return True
        zip_name = model["urls"][0].split("/")[-1]
        zip_path = MODELS_DIR / zip_name
    else:
        target_file = MODELS_DIR / model["filename"]
        if target_file.exists() and target_file.stat().st_size > 1024:
            print(f"  Already exists: {target_file}")
            return True

    for url in model["urls"]:
        if model["type"] == "zip":
            dest = zip_path
        else:
            dest = MODELS_DIR / model["filename"]

        success = download_file(url, dest)
        if success:
            if model["type"] == "zip":
                return extract_zip(dest, MODELS_DIR)
            return True
        print(f"  Trying next URL...")

    print(f"\n  [FAILED] Could not download {model['name']}.")
    print(f"  Please download manually from:")
    for url in model["urls"]:
        print(f"    {url}")
    if model["type"] == "zip":
        print(f"  Extract to: {MODELS_DIR}")
    else:
        print(f"  Place in: {MODELS_DIR}")
    return False


def download_all_models():
    """Download all required models."""
    print("\n" + "=" * 60)
    print("  Eva AI - Model Downloader")
    print("=" * 60)
    print(WHISPER_NOTE)

    results = {}
    for key, model in MODELS.items():
        success = download_model(key)
        results[key] = success
        if not success and model["required"]:
            print(f"\n  [WARNING] Required model '{model['name']}' failed to download.")
            print(f"  Eva may not function correctly without it.")

    print("\n" + "=" * 60)
    print("  Download Summary:")
    for key, success in results.items():
        status = "OK" if success else "FAILED"
        name = MODELS[key]["name"]
        req = " (required)" if MODELS[key]["required"] else " (optional)"
        print(f"    [{status}] {name}{req}")
    print("=" * 60)

    all_required = all(
        results.get(k, False) for k, m in MODELS.items() if m["required"]
    )
    if not all_required:
        print("\n  Some required models failed. Eva will try to download them on first run.")
        print("  If downloads keep failing, check your internet connection or download manually.")
    return all_required


def ensure_model(model_key):
    """Ensure a model is available, downloading if needed. Returns path or None."""
    model = MODELS.get(model_key)
    if not model:
        return None

    if model["type"] == "zip":
        target = MODELS_DIR / model["extract_dir"]
        if target.exists() and any(target.iterdir()):
            return str(target)
    else:
        target = MODELS_DIR / model["filename"]
        if target.exists() and target.stat().st_size > 1024:
            return str(target)

    print(f"\n  Model '{model['name']}' not found. Downloading...")
    success = download_model(model_key)
    if success:
        if model["type"] == "zip":
            return str(MODELS_DIR / model["extract_dir"])
        return str(MODELS_DIR / model["filename"])

    return None


if __name__ == "__main__":
    download_all_models()
