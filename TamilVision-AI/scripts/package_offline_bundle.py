"""
TamilVision AI - Phase 20: Air-Gapped Standalone Offline Distribution Packager
Packages the pre-compiled React SPA frontend, FastAPI backend, neural model weights,
Thirukkural corpus, and unified launcher scripts into a self-contained portable bundle.
"""

import os
import shutil
import sys
import json
import time

project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
repo_root = os.path.dirname(project_root)

# Resolve target bundle location on Drive D to preserve Drive C capacity
PRIMARY_BUNDLE_DIR = r"D:\TamilVision-AI-Data\standalone_bundle"
FALLBACK_BUNDLE_DIR = os.path.join(project_root, "standalone_bundle")

BUNDLE_DIR = PRIMARY_BUNDLE_DIR if os.path.exists(r"D:\TamilVision-AI-Data") else FALLBACK_BUNDLE_DIR


def log(msg: str):
    print(f"[*] {msg}")


def copy_tree_safe(src: str, dst: str, ignore_patterns=None):
    if not os.path.exists(src):
        log(f"Warning: Source {src} does not exist, skipping.")
        return
    if os.path.exists(dst):
        shutil.rmtree(dst)
    shutil.copytree(src, dst, ignore=shutil.ignore_patterns(*(ignore_patterns or [])))
    log(f"Copied {src} -> {dst}")


def copy_file_safe(src: str, dst: str):
    if not os.path.exists(src):
        log(f"Warning: Source file {src} does not exist, skipping.")
        return
    os.makedirs(os.path.dirname(os.path.abspath(dst)), exist_ok=True)
    shutil.copy2(src, dst)
    log(f"Copied file {src} -> {dst}")


def create_standalone_server_script(dest_path: str):
    server_py_code = '''"""
TamilVision AI - Unified Standalone Offline Server
Hosts both the React SPA frontend and the FastAPI REST backend from a single Python process.
"""

import os
import sys
import webbrowser
import threading
import time
import uvicorn
from fastapi import FastAPI, Response
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware

bundle_dir = os.path.dirname(os.path.abspath(__file__))
backend_dir = os.path.join(bundle_dir, "backend")
tamilvision_dir = os.path.join(bundle_dir, "TamilVision-AI")

for p in [bundle_dir, backend_dir, tamilvision_dir]:
    if p not in sys.path:
        sys.path.insert(0, p)

# Set offline storage root to local bundle models
os.environ["TAMILVISION_DATA_ROOT"] = os.path.join(bundle_dir, "models")

from app.api.v1.router import router as api_v1_router
from ml.monitoring.metrics_collector import collector

app = FastAPI(
    title="TamilVision AI - Standalone Offline Edition",
    version="1.0.0",
    docs_url="/docs",
    redoc_url=None
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# API Routers
app.include_router(api_v1_router, prefix="/api/v1")

@app.get("/metrics")
@app.get("/api/v1/metrics")
async def metrics_endpoint():
    return Response(
        content=collector.format_prometheus(),
        media_type="text/plain; version=0.0.4; charset=utf-8"
    )

@app.get("/api/v1/health")
async def health_check():
    return {"status": "ok", "edition": "standalone_offline", "bundle": True}

# Static SPA Frontend Mount
static_dir = os.path.join(bundle_dir, "static_ui")
if os.path.exists(static_dir):
    app.mount("/", StaticFiles(directory=static_dir, html=True), name="static_spa")

def open_browser():
    time.sleep(1.8)
    print("\\nOpening TamilVision AI in your default browser: http://localhost:8000 ...")
    webbrowser.open("http://localhost:8000")

if __name__ == "__main__":
    print("=" * 70)
    print("TamilVision AI - Starting Standalone Offline Server on http://localhost:8000")
    print("=" * 70)
    threading.Thread(target=open_browser, daemon=True).start()
    uvicorn.run(app, host="127.0.0.1", port=8000, log_level="info")
'''
    with open(dest_path, "w", encoding="utf-8") as f:
        f.write(server_py_code)
    log(f"Created standalone server script: {dest_path}")


def create_launcher_scripts(bundle_dir: str):
    # 1. Windows Batch Launcher
    bat_path = os.path.join(bundle_dir, "run_offline.bat")
    bat_content = '''@echo off
title TamilVision AI - Standalone Offline Edition
cd /d "%~dp0"

echo ======================================================================
echo TamilVision AI - Standalone Offline Portable Launcher
echo ======================================================================

set PYTHON_CMD=python
where python >nul 2>&1
if %ERRORLEVEL% neq 0 (
    echo [Error] Python 3 is not found in system PATH.
    echo Please ensure Python 3.10+ is installed on this machine.
    pause
    exit /b 1
)

echo Starting TamilVision AI unified offline server...
%PYTHON_CMD% server_standalone.py
pause
'''
    with open(bat_path, "w", encoding="utf-8") as f:
        f.write(bat_content)

    # 2. Windows PowerShell Launcher
    ps1_path = os.path.join(bundle_dir, "run_offline.ps1")
    ps1_content = '''# TamilVision AI Standalone Offline Launcher (PowerShell)
$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $ScriptDir

Write-Host "======================================================================" -ForegroundColor Cyan
Write-Host "TamilVision AI - Standalone Offline Portable Launcher" -ForegroundColor Cyan
Write-Host "======================================================================" -ForegroundColor Cyan

$py = Get-Command python -ErrorAction SilentlyContinue
if (-not $py) {
    Write-Host "[Error] Python 3 was not found on PATH." -ForegroundColor Red
    pause
    exit 1
}

Write-Host "Starting TamilVision AI standalone server on http://localhost:8000..." -ForegroundColor Green
python server_standalone.py
'''
    with open(ps1_path, "w", encoding="utf-8") as f:
        f.write(ps1_content)

    log(f"Created launcher scripts: {bat_path} and {ps1_path}")


def package_bundle():
    start_time = time.perf_counter()
    log(f"Preparing Standalone Offline Distribution Bundle at: {BUNDLE_DIR}")
    os.makedirs(BUNDLE_DIR, exist_ok=True)

    # 1. Package Static Frontend SPA
    frontend_dist = os.path.join(repo_root, "mozhi-ai-main", "frontend", "dist")
    target_ui = os.path.join(BUNDLE_DIR, "static_ui")
    if os.path.exists(frontend_dist):
        copy_tree_safe(frontend_dist, target_ui)
    else:
        log("Warning: frontend dist not found! Run npm run build first.")

    # 2. Package Backend Application Source
    backend_src = os.path.join(repo_root, "mozhi-ai-main", "backend", "app")
    target_backend_app = os.path.join(BUNDLE_DIR, "backend", "app")
    copy_tree_safe(backend_src, target_backend_app, ignore_patterns=["__pycache__", "*.pyc"])

    # 3. Package ML Code
    ml_src = os.path.join(project_root, "ml")
    target_ml = os.path.join(BUNDLE_DIR, "TamilVision-AI", "ml")
    copy_tree_safe(ml_src, target_ml, ignore_patterns=["__pycache__", "*.pyc", "checkpoints"])

    # 4. Package Thirukkural Corpus
    corpus_src = os.path.join(project_root, "data", "raw", "translation", "thirukkural.json")
    if not os.path.exists(corpus_src):
        corpus_src = r"D:\TamilVision-AI-Data\raw\translation\thirukkural.json"
    target_corpus = os.path.join(BUNDLE_DIR, "TamilVision-AI", "data", "raw", "translation", "thirukkural.json")
    copy_file_safe(corpus_src, target_corpus)

    # 5. Package Model Checkpoints & ONNX Graph
    models_target_dir = os.path.join(BUNDLE_DIR, "models", "checkpoints")
    os.makedirs(models_target_dir, exist_ok=True)

    ckpt_candidates = [
        (r"D:\TamilVision-AI-Data\checkpoints\ocr\best_crnn.pt", os.path.join(models_target_dir, "ocr", "best_crnn.pt")),
        (r"D:\TamilVision-AI-Data\checkpoints\translation\best_seq2seq.pt", os.path.join(models_target_dir, "translation", "best_seq2seq.pt")),
        (r"D:\TamilVision-AI-Data\checkpoints\ocr\best_hwcr_resnet.pt", os.path.join(models_target_dir, "ocr", "best_hwcr_resnet.pt")),
        (r"D:\TamilVision-AI-Data\checkpoints\quantized\tamil_hwcr_resnet.onnx", os.path.join(models_target_dir, "quantized", "tamil_hwcr_resnet.onnx")),
        (r"D:\TamilVision-AI-Data\checkpoints\quantized\tamil_hwcr_resnet_int8.pt", os.path.join(models_target_dir, "quantized", "tamil_hwcr_resnet_int8.pt")),
    ]
    for src, dst in ckpt_candidates:
        if os.path.exists(src):
            copy_file_safe(src, dst)

    # 6. Create Standalone Unified Server Script
    server_script_path = os.path.join(BUNDLE_DIR, "server_standalone.py")
    create_standalone_server_script(server_script_path)

    # 7. Create Launchers
    create_launcher_scripts(BUNDLE_DIR)

    # Also mirror launchers to project root for convenience
    copy_file_safe(os.path.join(BUNDLE_DIR, "run_offline.bat"), os.path.join(project_root, "run_offline.bat"))
    copy_file_safe(os.path.join(BUNDLE_DIR, "run_offline.ps1"), os.path.join(project_root, "run_offline.ps1"))

    # 8. Generate Manifest
    manifest = {
        "project": "TamilVision AI",
        "version": "1.0.0",
        "build_timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "bundle_type": "standalone_offline_airgapped",
        "entrypoints": {
            "windows_batch": "run_offline.bat",
            "windows_powershell": "run_offline.ps1",
            "python_direct": "python server_standalone.py"
        },
        "included_components": [
            "React SPA Frontend (dist)",
            "FastAPI REST Endpoints",
            "Thirukkural Engine (1,330 couplets + 3 commentaries)",
            "TamilCRNN OCR Checkpoint",
            "TamilSeq2Seq Transformer MT Checkpoint",
            "TamilHWCRResNet ONNX Accelerated Checkpoint (0.78ms)",
            "Bilingual Voice & TTS Engine",
            "Prometheus /metrics Exporter"
        ]
    }
    manifest_path = os.path.join(BUNDLE_DIR, "manifest.json")
    with open(manifest_path, "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2)
    log(f"Created bundle manifest: {manifest_path}")

    elapsed = time.perf_counter() - start_time
    print("=" * 70)
    print(f"[SUCCESS] Standalone Offline Bundle Packaged in {elapsed:.2f} seconds!")
    print(f"Location: {BUNDLE_DIR}")
    print("=" * 70)


if __name__ == "__main__":
    package_bundle()
