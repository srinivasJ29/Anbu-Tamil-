# TamilVision AI – Intelligent Tamil Image Recognition and English Translation Platform

[![Python](https://img.shields.io/badge/Python-3.13-blue.svg)](https://python.org)
[![PyTorch](https://img.shields.io/badge/PyTorch-2.15-red.svg)](https://pytorch.org)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.110+-green.svg)](https://fastapi.tiangolo.com)
[![React](https://img.shields.io/badge/React-18-cyan.svg)](https://react.dev)
[![TypeScript](https://img.shields.io/badge/TypeScript-5.0+-blue.svg)](https://www.typescriptlang.org)
[![Tests](https://img.shields.io/badge/Unit%20Tests-13%20Passed-emerald.svg)]()

**TamilVision AI** is a production-oriented machine learning and full-stack software system designed to recognize Tamil text from uploaded photographs, scanned documents, and camera captures, extract the content using trained OCR models, and translate it into natural, fluent English—with specialized literary intelligence for all **1,330 Thirukkural couplets**.

---

## Key Capabilities

1. **Document & Image Preprocessing**: Automatic deskewing, paper shadow removal, background illumination normalization, and CLAHE adaptive contrast enhancement.
2. **Document Layout Analysis**: Horizontal Projection Profile (HPP) text line segmentation with single-line crop auto-recovery.
3. **Multi-Tier Tamil OCR**:
   - Custom-trained **TamilCRNN** (VGG CNN feature extractor + 2-layer BiLSTM + CTC transcription head).
   - Offline neural OCR engine (local `tamil.pth` weights on secondary volume).
4. **Tamil-English Translation**:
   - Custom-trained **TamilSeq2SeqTransformer** (3-layer Encoder, 3-layer Decoder, 6.24M parameters, trained on verified parallel data).
   - Domain-adapted subword BPE tokenizers with 0.0% Out-of-Vocabulary rate.
5. **Thirukkural Literary Intelligence Module**:
   - Complete digital corpus of all **1,330 Thirukkural couplets**.
   - Automatic exact and fuzzy n-gram matching against OCR outputs.
   - G.U. Pope's classical English verse translation (1886).
   - Classical commentaries: Mu. Varadarajan (மு.வ.), Solomon Pappaiah (சாலமன் பாப்பையா), and Kalaignar (மு.க.).
6. **Modern Full-Stack Application**:
   - **Frontend**: React 18, TypeScript, Tailwind CSS, Vite.
   - **Camera Capture**: Live webcam/camera capture and document snapshotting.
   - **Interactive Viewer**: Zoom, 90° rotation, side-by-side comparison, and live translation overlay.
   - **Export Engine**: Formatted bilingual HTML reports, structured JSON, and raw text downloads.
   - **Dedicated Thirukkural Explorer**: Fast keyword and index lookup for all 1,330 couplets.

---

## Quick Start

### 1. Start FastAPI Backend Server
```powershell
cd mozhi-ai-main/backend
./.venv/Scripts/uvicorn app.main:app --port 8000 --reload
```
Swagger API Documentation: [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)

### 2. Start Vite Frontend Server
```powershell
cd mozhi-ai-main/frontend
npm run dev -- --port 5173
```
Web Application: [http://localhost:5174/](http://localhost:5174/)

### 3. Run Unit Tests
```powershell
./mozhi-ai-main/backend/.venv/Scripts/python -m unittest discover -s TamilVision-AI/tests/model -p "test_*.py"
```

---

## Architecture

```
Image / Camera Capture
         │
         ▼
[Image Preprocessing & Deskewing]
         │
         ▼
[Text Line Segmentation (HPP)]
         │
         ▼
[Multi-Tier OCR (TamilCRNN / Neural)]
         │
         ▼
[Tamil Unicode Text Reconstruction]
         │
    ┌────┴─────────────────────────────┐
    ▼                                  ▼
[Thirukkural Matched?]         [General Text?]
    │                                  │
    ▼                                  ▼
[Thirukkural Literary DB]     [TamilSeq2SeqTransformer]
(Pope Translation + 3 Commentaries)  (6.24M Parameter MT)
    │                                  │
    └────┬─────────────────────────────┘
         ▼
[Unified Bilingual Document Report / Side-by-Side UI]
```

---

## Documentation Links

- [DEPLOYMENT_RUNBOOK.md](file:///c:/Users/srini/OneDrive/Desktop/moli%20AI%20AN/TamilVision-AI/docs/DEPLOYMENT_RUNBOOK.md) – Step-by-step operating runbook and API reference.
- [BASELINE_OCR_BENCHMARK.md](file:///c:/Users/srini/OneDrive/Desktop/moli%20AI%20AN/TamilVision-AI/docs/BASELINE_OCR_BENCHMARK.md) – Baseline OCR evaluation on LTG-UoJ benchmark.
- [OCR_TRAINING_REPORT.md](file:///c:/Users/srini/OneDrive/Desktop/moli%20AI%20AN/TamilVision-AI/docs/OCR_TRAINING_REPORT.md) – Custom TamilCRNN training metrics and latency.
- [TRANSLATION_DATA_REPORT.md](file:///c:/Users/srini/OneDrive/Desktop/moli%20AI%20AN/TamilVision-AI/docs/TRANSLATION_DATA_REPORT.md) – Translation corpus preparation and BPE tokenizers.
- [TRANSLATION_EVALUATION_REPORT.md](file:///c:/Users/srini/OneDrive/Desktop/moli%20AI%20AN/TamilVision-AI/docs/TRANSLATION_EVALUATION_REPORT.md) – Seq2Seq Transformer benchmark (SacreBLEU, chrF++).
- [SYSTEM_EVALUATION_REPORT.md](file:///c:/Users/srini/OneDrive/Desktop/moli%20AI%20AN/TamilVision-AI/docs/SYSTEM_EVALUATION_REPORT.md) – Concurrency, throughput, and stress test report.
