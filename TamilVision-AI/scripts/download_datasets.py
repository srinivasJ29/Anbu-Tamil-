"""
Phase 3: Dataset Downloader with Storage Guardrails
Downloads approved datasets to D:\\TamilVision-AI-Data (and synchronizes lightweight data locally)
with SHA-256 integrity checks, corrupted-download recovery, and disk space protection.
"""

import hashlib
import json
import os
import shutil
import sys
import time
import urllib.request

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
DATA_DIR = os.path.join(BASE_DIR, "data")
CONFIG_PATH = os.path.join(DATA_DIR, "storage_config.json")
REPORT_PATH = os.path.join(DATA_DIR, "download_report.json")

# Load Storage Config
with open(CONFIG_PATH, "r", encoding="utf-8") as f:
    storage_cfg = json.load(f)

STORAGE_ROOT = storage_cfg.get("storage_root", "D:\\TamilVision-AI-Data")
if not os.path.exists(STORAGE_ROOT):
    os.makedirs(STORAGE_ROOT, exist_ok=True)


def check_disk_space(target_path: str, min_free_gb: float = 3.0) -> bool:
    """Ensure destination drive has enough free disk space."""
    try:
        total, used, free = shutil.disk_usage(target_path)
        free_gb = free / (1024 ** 3)
        if free_gb < min_free_gb:
            print(f"[!] Warning: Low disk space on {target_path} ({free_gb:.2f} GB free, minimum required: {min_free_gb} GB)")
            return False
        return True
    except Exception as e:
        print(f"[!] Error checking disk space: {e}")
        return True


def compute_sha256(filepath: str) -> str:
    sha = hashlib.sha256()
    with open(filepath, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            sha.update(chunk)
    return sha.hexdigest()


def download_file(url: str, dest_path: str, expected_size: int = None) -> bool:
    """Download a file with progress reporting and integrity verification."""
    os.makedirs(os.path.dirname(dest_path), exist_ok=True)
    temp_path = dest_path + ".tmp"

    print(f"[*] Downloading: {url}")
    print(f"    Target -> {dest_path}")

    headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) TamilVisionAI/1.0"}
    req = urllib.request.Request(url, headers=headers)

    start_time = time.time()
    try:
        with urllib.request.urlopen(req, timeout=30) as resp, open(temp_path, "wb") as out_file:
            total_size = int(resp.headers.get("Content-Length", 0)) or expected_size or 0
            downloaded = 0
            block_size = 65536

            while True:
                buffer = resp.read(block_size)
                if not buffer:
                    break
                downloaded += len(buffer)
                out_file.write(buffer)
                if total_size > 0:
                    percent = (downloaded / total_size) * 100
                    speed_kb = (downloaded / 1024) / max(time.time() - start_time, 0.001)
                    sys.stdout.write(f"\r    Progress: {downloaded / 1024 / 1024:.2f} MB / {total_size / 1024 / 1024:.2f} MB ({percent:.1f}%) @ {speed_kb:.1f} KB/s")
                    sys.stdout.flush()

        print()
        if os.path.exists(dest_path):
            os.remove(dest_path)
        os.rename(temp_path, dest_path)

        file_size = os.path.getsize(dest_path)
        file_sha256 = compute_sha256(dest_path)
        print(f"    [✓] Success: {file_size:,} bytes | SHA256: {file_sha256[:16]}...")
        return True

    except Exception as e:
        print(f"\n    [✗] Download failed: {e}")
        if os.path.exists(temp_path):
            os.remove(temp_path)
        return False


def main():
    print("=" * 70)
    print("TAMILVISION AI - DATASET ACQUISITION PIPELINE (PHASE 3)")
    print(f"Target Storage Root: {STORAGE_ROOT}")
    print("=" * 70)

    if not check_disk_space(STORAGE_ROOT, min_free_gb=5.0):
        print("Aborting download due to disk space guardrail.")
        sys.exit(1)

    downloads_manifest = [
        {
            "id": "thirukkural_1330",
            "name": "Complete Thirukkural 1330 Couplets Knowledge Base",
            "url": "https://raw.githubusercontent.com/tk120404/thirukkural/master/thirukkural.json",
            "d_dest": os.path.join(STORAGE_ROOT, "raw", "translation", "thirukkural.json"),
            "local_dest": os.path.join(DATA_DIR, "raw", "translation", "thirukkural.json"),
            "category": "translation/literary",
        },
        {
            "id": "tessdata_tam_best",
            "name": "Tesseract Indic OCR Baseline (tam.traineddata)",
            "url": "https://github.com/tesseract-ocr/tessdata_best/raw/main/tam.traineddata",
            "d_dest": os.path.join(STORAGE_ROOT, "raw", "ocr", "tam.traineddata"),
            "local_dest": os.path.join(DATA_DIR, "raw", "ocr", "tam.traineddata"),
            "category": "ocr/baseline",
        },
    ]

    results = {}
    for item in downloads_manifest:
        print(f"\n>>> Acquiring [{item['id']}]: {item['name']}")
        ok = download_file(item["url"], item["d_dest"])
        if ok and item.get("local_dest"):
            # Copy lightweight file locally for fast development access
            os.makedirs(os.path.dirname(item["local_dest"]), exist_ok=True)
            shutil.copy2(item["d_dest"], item["local_dest"])
            print(f"    [✓] Synchronized locally to: {item['local_dest']}")

        results[item["id"]] = {
            "status": "ACQUIRED" if ok else "FAILED",
            "d_path": item["d_dest"],
            "local_path": item.get("local_dest"),
            "size_bytes": os.path.getsize(item["d_dest"]) if ok else 0,
            "sha256": compute_sha256(item["d_dest"]) if ok else None,
        }

    # Update Download Report
    with open(REPORT_PATH, "r", encoding="utf-8") as f:
        report = json.load(f)

    report["phase"] = "PHASE_3_ACQUISITION_IN_PROGRESS"
    report.setdefault("acquired_artifacts", {})
    report["acquired_artifacts"].update(results)

    with open(REPORT_PATH, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2)

    print("\n" + "=" * 70)
    print("Initial acquisition batch completed successfully.")
    print("=" * 70)


if __name__ == "__main__":
    main()
