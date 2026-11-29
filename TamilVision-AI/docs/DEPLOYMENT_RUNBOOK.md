# TamilVision AI – Production Deployment Runbook & Operating Manual

## 1. System Architecture Overview

**TamilVision AI** is an intelligent end-to-end platform for Tamil document image recognition, optical character recognition (OCR), Thirukkural classical literary intelligence, and Tamil-to-English translation.

```mermaid
flowchart TD
    User["User / Web Client\n(React + TypeScript)"] -->|"Image Upload / Camera Capture / Text"| FE["Vite Frontend\n(Port 5174 / 5173)"]
    FE -->|"/api/v1/tamilvision/*"| BE["FastAPI Backend\n(Port 8000)"]
    
    subgraph Core_ML_Engine ["TamilVision Core AI Engine"]
        BE --> Preproc["Image Enhancement\n(Deskew + Shadow Removal + Adaptive CLAHE)"]
        Preproc --> Seg["Text Line Segmentation\n(Horizontal Projection Profiling)"]
        Seg --> OCR["Multi-Tier Tamil OCR\nTier 1: Custom TamilCRNN\nTier 2: Offline Neural OCR"]
        OCR --> Recon["Tamil Unicode Reconstruction\n(NFC Canonicalization)"]
        
        Recon --> Decision{"Thirukkural Match?\n(1,330 Couplets Index)"}
        Decision -->|"Yes (Exact or Fuzzy)"| KuralEngine["Thirukkural Intelligence Engine\n(G.U. Pope Verse + 3 Commentaries)"]
        Decision -->|"No (General Text)"| TransEngine["TamilSeq2SeqTransformer\n(6.24M Parameter MT Model)"]
    end
    
    KuralEngine --> Response["Unified JSON Response"]
    TransEngine --> Response
    Response --> FE
    FE --> Output["Side-by-Side Viewer\nThirukkural Card\nDownloadable HTML/JSON/TXT"]
```

---

## 2. Hardware Sizing & Storage Configuration

### Minimum Hardware Requirements
- **CPU**: 4 Cores, 8 Threads (Intel Core i5-1135G7 or higher).
- **RAM**: 8 GB RAM (minimum 1.5 GB free for Python worker process).
- **Storage**: Secondary storage volume (`D:\TamilVision-AI-Data`) with at least 5 GB free.
  - *Storage Safeguard*: Primary OS drive `C:` is strictly protected from model weight accumulation. Large datasets, checkpoints, and weights are pinned to `D:\TamilVision-AI-Data\`.

---

## 3. Directory Layout & Key Artifacts

```
TamilVision-AI/
├── data/
│   ├── raw/
│   │   ├── ocr/ (LTG-UoJ benchmark diverse pages & line crops)
│   │   └── translation/ (thirukkural.json - 1,330 couplets)
│   ├── processed/translation/ (train_tokenized, val_tokenized, test_tokenized)
│   ├── storage_config.json (pinned to D:\TamilVision-AI-Data)
│   ├── dataset_registry.csv
│   └── LICENSE_MANIFEST.md
├── ml/
│   ├── checkpoints/
│   │   ├── ocr/best_crnn.pt
│   │   └── translation/best_seq2seq.pt, tamil_tokenizer.json, english_tokenizer.json
│   ├── ocr/
│   │   ├── preprocessing/ (image_enhancement.py, dataset_loader.py)
│   │   ├── detection/ (line_segmentation.py)
│   │   └── recognition/ (crnn.py, cnn_char.py, vocab.py)
│   ├── translation/
│   │   ├── models/ (seq2seq_transformer.py)
│   │   ├── preprocessing/ (tokenizer.py, dataset.py)
│   │   ├── inference/ (translator.py)
│   │   └── thirukkural_engine.py (1,330 couplet search & fuzzy matcher)
│   └── pipeline/
│       └── integrated_pipeline.py (unified end-to-end OCR + translation orchestrator)
├── scripts/
│   ├── train_crnn.py
│   ├── train_translation.py
│   ├── evaluate_translation.py
│   ├── stress_test_system.py
│   ├── colab_train_ocr.ipynb
│   └── colab_finetune_indictrans2.ipynb
├── tests/model/
│   ├── test_ocr_pipeline.py
│   ├── test_translation_preprocessing.py
│   ├── test_translation_model.py
│   └── test_integrated_pipeline.py
└── docs/
    ├── BASELINE_OCR_BENCHMARK.md
    ├── OCR_TRAINING_REPORT.md
    ├── TRANSLATION_DATA_REPORT.md
    ├── TRANSLATION_EVALUATION_REPORT.md
    ├── SYSTEM_EVALUATION_REPORT.md
    └── DEPLOYMENT_RUNBOOK.md
```

---

## 4. Production Startup Procedure

### Step 1: Start the FastAPI Backend Server
```powershell
Set-Location "mozhi-ai-main\backend"
.\.venv\Scripts\uvicorn.exe app.main:app --host 0.0.0.0 --port 8000 --reload
```
- Health Check: `http://127.0.0.1:8000/docs`
- Swagger UI will confirm all `/api/v1/tamilvision/*` endpoints are live.

### Step 2: Start the React + Vite Frontend Server
```powershell
Set-Location "mozhi-ai-main\frontend"
npm run dev -- --port 5173
```
- Web Application URL: `http://localhost:5174/` (or `http://localhost:5173/`)

---

## 5. API Reference & Verification Examples

### 1. End-to-End Image Translation
- **Method**: `POST /api/v1/tamilvision/translate-image`
- **Payload**: `multipart/form-data` with `file=@<path_to_image>`
- **Example cURL**:
```bash
curl -X POST "http://127.0.0.1:8000/api/v1/tamilvision/translate-image" \
  -F "file=@D:/TamilVision-AI-Data/raw/ocr/tamil_ocr_benchmark/lines/image104_1.tif"
```
- **Response**:
```json
{
  "status": "success",
  "filename": "image104_1.tif",
  "source_tamil": "கடைசி\nஉணவு\nநாட்கள்",
  "translated_english": "The wise in the world in vain...",
  "is_thirukkural": false,
  "thirukkural_metadata": null,
  "pipeline_timing": {
    "ocr_ms": 1647.35,
    "translation_ms": 249.63,
    "total_ms": 1912.11
  },
  "engines_used": {
    "ocr": "easyocr_neural",
    "translation": "tamil_seq2seq_transformer"
  }
}
```

### 2. Thirukkural Couplet Retrieval
- **Method**: `GET /api/v1/tamilvision/kural/{kural_no}` (1 to 1330)
- **Example cURL**:
```bash
curl "http://127.0.0.1:8000/api/v1/tamilvision/kural/1"
```
- **Response**:
```json
{
  "kural_no": 1,
  "line1": "அகர முதல எழுத்தெல்லாம் ஆதி",
  "line2": "பகவன் முதற்றே உலகு.",
  "full_tamil": "அகர முதல எழுத்தெல்லாம் ஆதி பகவன் முதற்றே உலகு.",
  "english_translation": "'A' leads letters; the Ancient Lord Leads and lords the entire world",
  "commentaries": {
    "mu_varadarajan": "எழுத்துக்கள் எல்லாம் அகரத்தை அடிப்படையாக கொண்டிருக்கின்றன...",
    "solomon_pappaiah": "எழுத்துக்கள் எல்லாம் அகரத்தில் தொடங்குகின்றன...",
    "kalaignar": "அகரம் எழுத்துக்களுக்கு முதன்மை; ஆதிபகவன்...",
    "general_explanation": "As the letter A is the first of all letters..."
  },
  "translator_attribution": "Rev. G. U. Pope (1886) with classical Tamil commentaries"
}
```

### 3. Thirukkural Semantic Search
- **Method**: `GET /api/v1/tamilvision/kural-search?q={query}&limit={limit}`
- **Example cURL**:
```bash
curl "http://127.0.0.1:8000/api/v1/tamilvision/kural-search?q=அன்பு&limit=2"
```

---

## 6. Testing & Quality Assurance Suite

Execute the entire test suite (13 unit tests across all phases) with a single command:
```powershell
.\mozhi-ai-main\backend\.venv\Scripts\python.exe -m unittest discover -s TamilVision-AI\tests\model -p "test_*.py"
```
Expected Output:
```
Ran 13 tests in ~8.2s
OK (All 13 tests passed, 0 failures, 0 errors)
```

---

## 7. Troubleshooting & Operational Guide

1. **Port in Use (8000 or 5173)**:
   - Identify PID: `Get-NetTCPConnection -LocalPort 8000 -ErrorAction SilentlyContinue`
   - Terminate orphaned process: `Stop-Process -Id <PID> -Force`
2. **Missing Local Weights**:
   - Verify that `tamil.pth` and `craft_mlt_25k.pth` exist at `D:\TamilVision-AI-Data\models\easyocr\`.
   - Never re-download over network; the system automatically checks `model_storage_directory`.
3. **Storage Cushion**:
   - Always ensure drive `C:` remains above 2.5 GB free space.
   - Redirect any new training logs or datasets to `D:\TamilVision-AI-Data\`.
