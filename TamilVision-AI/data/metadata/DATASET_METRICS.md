# Dataset Validation & Quality Audit Report

**Audit Timestamp:** 2026-11-28T21:05:00+05:30  
**Phase:** Phase 3 Validation  

## 1. OCR Line Benchmark Statistics

- **Total Validated Line Images:** 163
- **Train Lines (Document Stratified):** 87 (['Image94', 'Image12', 'Image37'])
- **Validation Lines:** 38 (['Image104'])
- **Independent Test Lines (Unseen Document):** 38 (['Image112'])
- **Mean Image Dimensions:** 917.6 x 57.1 px

## 2. Parallel Translation Corpus Statistics

- **Total Deduplicated Pairs:** 1,345
- **Train Pairs (80%):** 1,076
- **Validation Pairs (10%):** 134
- **Test Pairs (10%):** 135
- **Domain Distribution:** {'literary': 1333, 'conversational': 4, 'formal': 3, 'technical': 2, 'news': 2, 'general': 1}
- **Mean Word Counts:** Tamil = 7.0 words, English = 12.5 words

## 3. Data Integrity & Leakage Prevention

- All Tamil text normalized using standard **NFC Unicode** decomposition-recomposition.
- **Zero Data Leakage:** OCR test split is strictly partitioned by unseen document ID (`Image112`), ensuring the model is evaluated on unfamiliar document layouts.
- MD5 content hashing applied to all image lines and text pairs to eliminate duplicate pairs.
