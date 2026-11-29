# Baseline Tamil OCR Benchmark Report

**Date:** 2026-11-28  
**Model Evaluated:** EasyOCR-Tamil-Baseline (Pretrained CRNN+ResNet)  
**Dataset:** Tamil-OCR-Benchmark (LTG-UoJ Image112 Unseen Split)  
**Test Samples:** 38 lines (unseen test partition)  

## 1. Summary Performance Metrics

| Metric | Baseline Value | Description |
| :--- | :--- | :--- |
| **Character Error Rate (CER)** | **58.95%** | Macro edit distance on Unicode characters |
| **Character Accuracy** | **41.05%** | 1 - CER |
| **Word Error Rate (WER)** | **81.59%** | Edit distance on word tokens |
| **Word Accuracy** | **18.41%** | 1 - WER |
| **Exact Line Accuracy** | **13.16%** | Percentage of lines matching 100% exactly |
| **Mean Latency per Line** | **2952.4 ms** | CPU inference time per line |
| **Total Evaluated Characters** | **1688** | Ground-truth reference character count |
| **Total Evaluated Words** | **201** | Ground-truth reference word count |

## 2. Qualitative Error Analysis

- **Diacritic Detachment:** Missing or displaced pulli (்) and kombu (ெ/ே) signs on complex ligatures.
- **Character Confusion:** Frequent confusion between ர / ா and ன / ள on degraded paper textures.
- **Historical Typography:** Archaic orthography and letterpress font variations exhibited higher CER than modern standard fonts.

## 3. Sample Predictions vs. Ground Truth

| File | Ground Truth | Baseline Hypothesis | Line CER | Status |
| :--- | :--- | :--- | :--- | :--- |
| `image112_1.tif` | ஒடுக்கப்பட்டவர்கள் 3 | ஒடுக்கப்பட்டவர்கள் | 10.0% | Error |
| `image112_10.tif` | குடையை விரித்துக் கொண்டு நடக்கின்றாள். | குடையை விரித்துக் கொண்டு நடக்கின்றாள் | 2.6% | Error |
| `image112_11.tif` | "என்ன மச்சான்...." றைவர் வினவுகிறான். | என்ன மச்சான் . றைவர் வினவுகிறான் | 16.2% | Error |
| `image112_12.tif` | "சரி... எடு... வஸ் வருகிது போலை கிடக்குது" கொண்டக்ரர் | சரி.. எடு வஸ் வருகிது போலை  கிடக்குது' கொண்டக்ரர் | 13.2% | Error |
| `image112_13.tif` | உற்சாகம் இழந்து சோர்வுடன் சொல்கிறான். | உற்சாகம் இழந்து சோர்வுடன் சொல்கிறான். | 0.0% | Exact |
| `image112_14.tif` | வான் கிளம்பிக் கொண்டிருக்க வாலிபர் ஒருவர் இரைக்க இரைக்க | வான் கிளம்பிக் கொண்டிருக்க வாலிபர் ஒருவர் இரைக்க | 12.7% | Error |
| `image112_15.tif` | ஓடி வந்து "அச்சுவேலி" சொல்லிக் கொண்டு ஏற முயற்சிக்கிறார். | ரைக்க ஓடி வந்து அச்சுவேலி ' சொல்லிக் கொண்டு ஏற | 45.6% | Error |
| `image112_16.tif` | "இறங்கிறங்கு...இதுக்குள்ளை எங்கெ நிற்கப் போறீர்? வஸ் | முயற்சிக்கிறார் | 82.7% | Error |
| `image112_17.tif` | பின்னுக்கு வருகிது' | இறங்கிறங்கு . இதுக்குள்ளை எங்கெ நிற்கப் போறீர் ? வஸ் | 221.1% | Error |
| `image112_18.tif` | "நான் வெளியிலை நிண்டு வாறன். அவசரமாகப் போக வேணும்" | பின்னுக்கு வருகிது ' | 82.0% | Error |
