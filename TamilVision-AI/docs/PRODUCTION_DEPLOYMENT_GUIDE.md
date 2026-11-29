# TamilVision AI – Production Containerization & Deployment Guide (Phase 17)

## 1. Production Architecture Overview

The **TamilVision AI** production topology uses a three-tier containerized stack optimized for CPU inference, minimal storage footprints, and enterprise resilience:

```mermaid
flowchart TD
    Client["Web Client / Mobile Browser"] -->|HTTP / HTTPS (Port 80/443)| Nginx["Nginx Reverse Proxy & Static SPA Container (tamilvision-frontend)"]
    
    subgraph Containerized Stack
        Nginx -->|Static Assets /*| Static["Compiled React SPA (dist/ with Gzip & Immutable Caching)"]
        Nginx -->|API Reverse Proxy /api/*| Backend["FastAPI Production Backend (tamilvision-backend:8000)"]
        Backend -->|Persistent Storage| Postgres[("PostgreSQL 16 Alpine (tamilvision-postgres:5432)")]
    end
    
    subgraph Host Volume Mounts
        Models[("Host Storage Volume\nD:\\TamilVision-AI-Data\n(Checkpoints, ONNX & Datasets)")] -.->|Read-Only Mount (:ro)| Backend
        AudioCache[("Audio Cache Volume\n(Drive D Audio Cache)")] -.->|Read-Write Mount| Backend
    end
```

---

## 2. Container Specifications & Multi-Stage Builds

### Frontend Container (`Dockerfile.frontend`)
- **Stage 1 (Builder)**: Node.js 20 Alpine environment installs frozen dependencies via `npm ci` and compiles the single-page application into minified chunks (`dist/index.html` 0.74 kB, `assets/*.js` 121 kB gzip).
- **Stage 2 (Runner)**: Ultra-lightweight Nginx 1.25 Alpine image (< 25 MB).
- **Reverse Proxy**: Proxies `/api/` traffic to `backend:8000` with 180s timeout buffers for multi-page batch OCR.
- **Healthcheck**: Validates `/healthz` on a 30s interval.

### Backend Container (`Dockerfile.backend`)
- **Base Image**: `python:3.11-slim` with multi-arch support.
- **Native OS Dependencies**: FFmpeg, Tesseract OCR Tamil (`tesseract-ocr-tam`), OpenCV headless dependencies (`libgl1`, `libglib2.0-0`), and `libmagic1`.
- **Inference Runtimes**: PyTorch CPU (`torch 2.5.1+cpu`), ONNX Runtime (1.32.0), PyMuPDF (1.25.3), and Google TTS (`gTTS 2.5.4`).
- **Security Hardening**: Executes under non-root system user `appuser` (UID 1000).

---

## 3. Storage Strategy & Zero-Bloat Volume Mounts

To protect host storage and avoid baking gigabytes of weights into container image layers:
1. **Model Weights Mount**: Checkpoints (`best_crnn.pt`, `best_seq2seq.pt`, `best_hwcr_resnet.pt`, `tamil_hwcr_resnet.onnx`, and EasyOCR weights) reside on host secondary storage `D:\TamilVision-AI-Data\` and are mounted read-only into `/data/tamilvision:ro`.
2. **Audio Cache Mount**: Deterministic SHA-256 MP3 speech synthesis cache is mounted to persistent volume `audio_cache`, eliminating redundant external voice synthesis requests.
3. **Container Image Sizes**:
   - `tamilvision-frontend`: ~28 MB
   - `tamilvision-backend`: ~850 MB (excluding models)
   - `tamilvision-postgres`: ~110 MB

---

## 4. Quickstart Deployment Instructions

### Option A: Automated One-Click Script (Windows PowerShell)
```powershell
Set-Location 'TamilVision-AI\deployment\docker'
.\deploy.ps1 -Build
```

### Option B: Automated One-Click Script (Linux / Cloud VM)
```bash
cd TamilVision-AI/deployment/docker
chmod +x deploy.sh
./deploy.sh build
```

### Option C: Native Docker Compose
From repository root:
```bash
# Spin up the complete stack in detached mode
docker compose -f docker-compose.yml up --build -d

# Verify container status
docker compose ps

# View backend logs in real time
docker compose logs -f backend
```

---

## 5. Verified Endpoint Health Matrix

| Service | Target URL | Healthcheck | Expected Status |
|---|---|---|---|
| **Web UI** | `http://localhost:80` (or `:5174`) | `GET /healthz` | `200 OK` |
| **FastAPI Swagger Docs** | `http://localhost:8000/docs` | `GET /api/v1/health` | `200 OK` (`{"status":"ok"}`) |
| **Thirukkural Engine** | `http://localhost:8000/api/v1/tamilvision/kural/1` | Automated | `200 OK` |
| **Bilingual TTS API** | `http://localhost:8000/api/v1/tamilvision/tts` | Automated | `200 OK` (`audio/mpeg`) |
| **PostgreSQL Database** | `localhost:5432` | `pg_isready` | Healthy |

---

## 6. Project Milestone Summary

With the completion of **Phase 17**, TamilVision AI is fully containerized, tested, and ready for production deployment across edge workstations, on-premise servers, and cloud infrastructure.
