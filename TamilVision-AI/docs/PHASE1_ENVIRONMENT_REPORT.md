# Phase 1: Machine & Environment Inspection Report

**Date:** 2026-11-28  
**Project:** TamilVision AI – Intelligent Tamil Image Recognition and English Translation Platform  
**Status:** Completed  

---

## 1. System Hardware Specifications

| Component | Detected Specification | Engineering Assessment |
| :--- | :--- | :--- |
| **Operating System** | Windows 11 Home Single Language (64-bit, Build 26300) | Fully compatible with PyTorch, OpenCV, Node, and Python workflows. |
| **CPU** | 11th Gen Intel(R) Core(TM) i5-1135G7 @ 2.40GHz (4 physical cores, 8 logical processors) | Capable of data preprocessing, image transformation, feature extraction, and lightweight CPU model inference/training. |
| **System RAM** | **Total: 7.79 GB**, Available: **~0.8 GB - 1.5 GB** | Constrained system memory. Multi-gigabyte model weights (e.g., IndicTrans2-1B) and large unbatched tensors cannot fit in local RAM simultaneously without severe paging. |
| **GPU / Acceleration** | **Intel(R) Iris(R) Xe Graphics** (Integrated, 128 MB VRAM). No discrete NVIDIA GPU detected (`nvidia-smi` unavailable). | No CUDA hardware available locally. Local PyTorch operates in CPU mode (`torch 2.14.1+cpu`, `CUDA: False`). |
| **Primary Disk (C:)** | Total: 166.48 GB, **Free: 3.23 GB** | **CRITICAL STORAGE WARNING**: Drive C: is nearly full (only 3.2 GB free). Raw datasets, image archives, and checkpoint weights must NOT be stored on C:. |
| **Secondary Disk (D:)** | Total: 158.24 GB, **Free: 141.02 GB** | **Recommended Data & Model Storage Root**: Ample space for raw datasets, image archives, tokenizers, and checkpoints. |
| **Tertiary Disk (E:)** | Total: 150.00 GB, **Free: 149.23 GB** | Available secondary high-capacity storage. |

---

## 2. Software & Tooling Audit

| Tool | Status / Version | Notes & Action Required |
| :--- | :--- | :--- |
| **Python** | `Python 3.13.5` (64-bit) | Installed globally. |
| **Node.js** | `v26.5.1` | Modern LTS/Current runtime available for React frontend. |
| **npm** | `11.17.0` | Package manager ready. |
| **Git** | `git version 2.54.0.windows.1` | Installed and operational. |
| **Docker** | Not detected in system PATH | Local container builds will be prepared via Dockerfiles and Docker Compose files for cloud/staging deployment. |
| **Tesseract CLI** | Not installed in system PATH | Pytesseract wrapper is installed, but native Tesseract binary (`tesseract.exe`) and Tamil traineddata (`tam.traineddata`) need configuration or baseline benchmark setup. |
| **PyTorch (Base)** | `torch 2.14.1+cpu` (CPU-only) | Base Python has CPU torch installed. |
| **Backend Environment** | Virtual environment at `mozhi-ai-main\backend\.venv` | Contains PIL, FastAPI, etc. Missing ML packages: `torchvision`, `transformers`, `opencv-python`, `datasets`, `sacrebleu`. |

---

## 3. High-Performance ML Strategy (Local vs. Cloud Execution)

Given the hardware profile (**CPU-only, ~8 GB RAM, 3.2 GB free on C:**):

1. **Storage Redirection**:
   - All dataset downloads, raw extraction caches, and model weight checkpoints will be directed to `D:\TamilVision-AI-Data\` with transparent path configuration in `TamilVision-AI/data/`.
2. **Model Training & Experimentation Hierarchy**:
   - **Local Training (CPU)**:
     - Dataset cleaning, normalization, tokenization, and pipeline validation.
     - Experiment A: Isolated character CNN / compact classifier for Tamil character recognition.
     - Experiment B: Lightweight CRNN + CTC model with small batch size (16) on synthetic and real line crops.
     - Thirukkural exact-match and semantic retrieval intelligence engine.
     - Baseline benchmark evaluations (Tesseract Indic OCR vs. custom CRNN).
   - **Cloud GPU Workflows (Google Colab / Kaggle GPU / Cloud Instance)**:
     - Heavy training: Deep CRNN with Attention, Vision Transformer OCR, and IndicTrans2 (200M/1B) translation fine-tuning.
     - Production-ready, modular training scripts (`scripts/train_crnn.py`, `scripts/finetune_translation.py`) with automatic `cuda`/`mps`/`cpu` device selection, gradient accumulation, mixed precision (`fp16`/`bf16`), and checkpoint export.
     - Exported checkpoints will be converted to optimized ONNX / quantized format for local, responsive inference in the FastAPI backend.
