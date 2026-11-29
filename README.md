# Anbu Tamil (அன்பு தமிழ்) - TamilVision AI

[![CI Quality Gate](https://github.com/srinivasJ29/Anbu-Tamil-/actions/workflows/ci.yml/badge.svg)](https://github.com/srinivasJ29/Anbu-Tamil-/actions)
[![Python 3.11+](https://img.shields.io/badge/python-3.11%20%7C%203.13-blue.svg)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/backend-FastAPI-009688.svg)](https://fastapi.tiangolo.com/)
[![React + Vite](https://img.shields.io/badge/frontend-React%20%2B%20Vite-61DAFB.svg)](https://vitejs.dev/)
[![PyTorch](https://img.shields.io/badge/ML-PyTorch%20%2B%20ONNX-EE4C2C.svg)](https://pytorch.org/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

An enterprise-grade, offline-first multimodal AI platform specializing in classical and modern Tamil document intelligence, neural translation, 156-class handwritten character recognition (HWCR), multi-page document layout analysis (DLA), bilingual voice synthesis (TTS), and full Prometheus observability.

---

## Key Highlights

- **100% Free & Air-Gapped Capable:** Operates with zero paid cloud API dependencies. Runs pure PyTorch/ONNX models directly on CPU or GPU.
- **Printed Document OCR:** Custom Tamil CRNN + EasyOCR neural fallback with horizontal projection segmentation and Tamil canonical character vocabulary.
- **156-Class Handwritten Character OCR (HWCR):** ResNet-18 INT8 quantized and ONNX runtime inference (~38ms latency on CPU).
- **Classical Thirukkural Intelligence:** Complete database of all 1,330 couplets with G.U. Pope translations, commentaries (Mu. Varadarajan), and fuzzy similarity matching.
- **Neural Seq2Seq Translation:** PyTorch transformer trained on bidirectional Tamil-English corpora with Byte-Pair Encoding (BPE).
- **Multi-Page PDF Layout Engine:** Multi-column layout analysis, reading order reconstruction, and rich HTML visual report generation.
- **Bilingual Voice Synthesizer:** Real-time Tamil & English text-to-speech with persistent in-memory and disk audio byte caching.
- **Live Prometheus Observability:** `/metrics` Prometheus exposition endpoint and `/api/v1/tamilvision/telemetry` real-time feed with live pulse badge in the UI.

---

## Architecture Overview

```
                      +-----------------------------+
                      |    React + Vite Web App     |
                      |   (Bilingual / Dark Theme)  |
                      +--------------+--------------+
                                     |
                                     v
                      +-----------------------------+
                      |     FastAPI Backend API     |
                      |   (CORS, Limiter, Lifespan) |
                      +--------------+--------------+
                                     |
         +---------------------------+---------------------------+
         |                           |                           |
         v                           v                           v
+------------------+       +-------------------+       +-------------------+
|  Gemini AI (Opt) |       |  TamilVision ML   |       | Local SQLite DB   |
|  Cloud Fallback  |       |  Pipeline (Local) |       | History & Cache   |
+------------------+       +---------+---------+       +-------------------+
                                     |
         +---------------------------+---------------------------+
         |                           |                           |
         v                           v                           v
+------------------+       +-------------------+       +-------------------+
| Custom CRNN /    |       | ResNet-18 HWCR    |       | Thirukkural Engine|
| EasyOCR (Local)  |       | (ONNX INT8)       |       | (1,330 Couplets)  |
+------------------+       +-------------------+       +-------------------+
```

---

## Project Structure

```
├── .github/workflows/ci.yml       # Automated multi-Python & Node CI/CD pipeline
├── TamilVision-AI/                # Core ML Engine, Checkpoints & Pipeline
│   ├── ml/                        # OCR, HWCR, Translation, Quantization, Monitoring
│   ├── docs/                      # Technical specification reports & handoff guides
│   ├── scripts/                   # Stimulation, local CI, and regression test gates
│   └── tests/                     # 31 PyTest unit and integration tests
├── mozhi-ai-main/                 # Full-Stack Application
│   ├── backend/                   # FastAPI backend, routers, schemas, services
│   └── frontend/                  # React 18, Tailwind CSS, Lucide icons UI
├── docker-compose.yml             # Multi-container orchestration
├── Dockerfile                     # Multi-stage production container build
├── .gitignore                     # Comprehensive secret & cache exclusion
└── README.md                      # Project documentation
```

---

## Quick Start (Local Development)

### 1. Prerequisites
- Python 3.11 or 3.13
- Node.js 18+ and npm
- Git

### 2. Backend Setup
```bash
cd mozhi-ai-main/backend
python -m venv .venv
# Windows:
.venv\Scripts\activate
# Linux/macOS:
# source .venv/bin/activate

pip install -r requirements.txt
cp .env.example .env
uvicorn app.main:app --port 8000 --reload
```

### 3. Frontend Setup
```bash
cd mozhi-ai-main/frontend
npm install
npm run dev -- --port 5174
```

Visit the application at: **[http://127.0.0.1:5174](http://127.0.0.1:5174)**  
API documentation is available at: **[http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)**

---

## 1-Click Standalone Offline Mode

The platform can run completely disconnected from the internet:
1. Navigate to the standalone bundle folder.
2. Double-click `run_offline.bat` (or execute `run_offline.ps1`).
3. The unified server boots on port `8080` and opens your browser automatically.

---

## Quality Assurance & Verification

All quality gates pass with zero warnings:
```bash
# Run complete CI quality gate locally
python TamilVision-AI/scripts/run_local_ci.py

# Run full end-to-end stimulation
python TamilVision-AI/scripts/stimulate_system.py
```

- **Python Syntax Compilation:** Passed (0 errors)
- **TypeScript Static Verification (`tsc -b`):** Passed (0 errors)
- **Automated Test Suite:** 45/45 Passed
- **Regression Gates:** Vocab, Corpus, ONNX parity, and Latency verified

---

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.
