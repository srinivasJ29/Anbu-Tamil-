# Dataset Sources, Provenance & Acquisition Plan

**Project:** TamilVision AI  
**Phase:** Phase 2 (Dataset Research and Registry)  
**Storage Architecture:** Primary physical destination redirected to `D:\TamilVision-AI-Data\` to safeguard Drive `C:` (which has only 3.2 GB available).  

---

## 1. OCR Datasets & Models

### 1.1 Tamil OCR Benchmark (LTG-UoJ)
* **Official URL:** https://github.com/LTG-UoJ/Tamil-OCR-Benchmark
* **Repository Size:** ~1.14 GB (1,144,936 KB).
* **Modality:** Real-world printed book pages, newspapers, magazines across historical and modern typography.
* **Key Subsets:**
  * `DiversePageFormats_Dataset`: Multi-column, scanned, and noisy printed pages for layout testing.
  * `LineSegmentation_Dataset`: Document images with segment boundaries and ground-truth text.
  * `BoundingBox_Dataset`: Character- and word-level coordinate annotations.
* **License:** CC-BY-4.0 (Creative Commons Attribution).
* **Usage:** Document layout analysis, line segmentation testing, and complete document OCR evaluation.

### 1.2 Tesseract Indic OCR Baseline (`tam.traineddata`)
* **Official URL:** https://github.com/tesseract-ocr/tessdata_best
* **Direct File URL:** https://github.com/tesseract-ocr/tessdata_best/raw/main/tam.traineddata
* **Size:** 6,023,201 bytes (~6.02 MB). Verified HTTP 200.
* **Modality:** High-accuracy LSTM neural network trained weights for Tamil printed text.
* **License:** Apache License 2.0.
* **Usage:** Quantitative baseline benchmark for CER (Character Error Rate) and WER (Word Error Rate).

### 1.3 OCR-Bench1000-Tamil & Tamil Synthetic OCR (Hugging Face)
* **Official URLs:**
  * https://huggingface.co/datasets/meharuhanzz/OCR-Bench1000-Tamil
  * https://huggingface.co/datasets/mvbalaji/tamil-ocr-benchmark
* **Modality:** 1,000 clean text-line crops with ground truth across multiple modern and traditional Tamil fonts.
* **License:** MIT / CC-BY-4.0.
* **Usage:** Immediate, lightweight training and evaluation for the CRNN text-line sequence recognizer without requiring multi-gigabyte raw image downloads.

### 1.4 uTHCD / HP Labs Tamil Handwritten Character Dataset
* **Official URL:** https://lipitk.sourceforge.net/datasets/tamilchardata.htm
* **Status / Access Audit:**
  * The SourceForge direct link is protected by Cloudflare Turnstile anti-bot challenges (HTTP 403 when accessed programmatically).
  * In compliance with safety guidelines, no attempt is made to bypass this gate.
  * **Acquisition Solution:** The user can either download the archive manually from the browser or use a Kaggle API key (`kaggle competitions download -c tamil-hwcr`).
* **Modality:** 90,950 isolated handwritten characters across 156 Tamil character classes.
* **License:** Non-commercial Research Use Only (HP Labs / LipiTk).
* **Usage:** Experiment A (Handwritten character classification CNN).

---

## 2. Translation Datasets & Models

### 2.1 BPCC (Bharat Parallel Corpus Collection)
* **Official URL:** https://huggingface.co/datasets/ai4bharat/BPCC
* **Modality:** Curated, human-translated and human-audited Tamil-English parallel sentence pairs.
* **Verified Volume:** ~150,000+ high-quality pairs.
* **License:** CC-BY-4.0.
* **Usage:** Validation benchmark and domain-adaptation fine-tuning dataset.

### 2.2 Samanantar (Stratified Clean Subset)
* **Official URL:** https://huggingface.co/datasets/ai4bharat/samanantar
* **Total Corpus:** 5.3 million Tamil-English pairs (~2.5 GB).
* **Storage Guardrail Strategy:** Downloading 5.3 million pairs would quickly consume RAM and disk space. In Phase 3, we extract a **stratified, quality-filtered subset of 50,000 sentence pairs** spanning news, general knowledge, formal government texts, and conversational dialogues.
* **License:** CC-BY-NC-4.0 (Non-commercial research).

### 2.3 IndicTrans2 Distilled 200M Model
* **Official URL:** https://huggingface.co/ai4bharat/indictrans2-indic-en-dist-200M
* **Verified Repository:** 15 files, including PyTorch safetensors, SentencePiece tokenizers, and configuration.
* **Model Size:** ~800 MB.
* **License:** MIT License.
* **Usage:** Pretrained translation baseline and base architecture for fine-tuning.

---

## 3. Dedicated Literary Knowledge Base: Thirukkural

### 3.1 Complete 1,330 Couplets Knowledge Base
* **Verified Raw Endpoint:** https://raw.githubusercontent.com/tk120404/thirukkural/master/thirukkural.json
* **Size:** ~1.4 MB JSON. Verified HTTP 200.
* **Content Verified:**
  * All 1,330 couplets (133 Athikarams, 3 Paals: Aram, Porul, Inbam).
  * Original Tamil couplets (Line 1 & Line 2).
  * Transliterations in English.
  * Classical English poetic translations (Rev. G.U. Pope).
  * Detailed English prose explanations.
  * Three renowned classical Tamil commentaries:
    * Dr. Mu. Varadarajanar (`mv`)
    * Solomon Pappaiah (`sp`)
    * Kalaignar M. Karunanidhi (`mk`)
* **License:** Public Domain / Educational Open Access.
* **Usage:** Deterministic retrieval module and literary translation benchmark.
