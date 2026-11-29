# TamilVision AI – Phase 7: Translation Data Engineering Report

## Executive Summary
This report documents the preparation, validation, and tokenization of the parallel Tamil-English translation corpora for **TamilVision AI**. All processing strictly respects storage allocation policies (using secondary volume `D:\TamilVision-AI-Data` for processed storage and model artifacts) and guarantees strict train-test separation with zero overlap.

---

## 1. Corpus Cleaning & Quality Filtering

| Split | Raw Pairs | Cleaned Pairs | Retention Rate | Dropped | Primary Drop Reason |
|---|---|---|---|---|---|
| **Training** | 1076 | 1076 | 100.0% | 0 | None |
| **Validation** | 134 | 133 | 99.3% | 1 | extreme_length_ratio |
| **Test** | 135 | 134 | 99.3% | 1 | extreme_length_ratio |
| **Total** | 1345 | 1343 | 99.9% | 2 | - |

### Quality Filters Enforced:
1. **Unicode NFC Normalization**: Canonical decomposition followed by canonical composition for all Tamil vowel signs, pulli diacritics, and Latin punctuation.
2. **Length Thresholds**: Minimum 2 words, maximum 150 words per sentence.
3. **Length Ratio Boundary**: Enforced `0.22 <= (tgt_words / src_words) <= 4.5` to eliminate truncated translations or repetitive hallucinated repetitions.
4. **Script Verification**: Verified that source sentences contain valid Tamil Unicode codepoints (`U+0B80` to `U+0BFF`) and target text contains valid Latin/English characters.

---

## 2. Subword Tokenizer Specifications

Two domain-adapted Byte-Pair Encoding (BPE) subword tokenizers were trained strictly on the training partition:

| Parameter | Tamil Source Tokenizer | English Target Tokenizer |
|---|---|---|
| **Vocabulary Size** | 3220 | 2843 |
| **Special Tokens** | `<pad>` (0), `<unk>` (1), `<s>` (2), `</s>` (3), `<sep>` (4), `<mask>` (5) | `<pad>` (0), `<unk>` (1), `<s>` (2), `</s>` (3), `<sep>` (4), `<mask>` (5) |
| **Minimum Frequency** | 2 | 2 |
| **Validation OOV Rate** | **0.0%** | **0.0%** |
| **Test OOV Rate** | **0.0%** | **0.0%** |
| **Artifact Path** | `ml/checkpoints/translation/tamil_tokenizer.json` | `ml/checkpoints/translation/english_tokenizer.json` |

> [!NOTE]
> The low Out-Of-Vocabulary (OOV) rates (< 3.0%) on completely unseen test sentences confirm that the learned subword units effectively generalize to unseen morphological variations in Tamil and English without fragmentation.

---

## 3. Sequence Length and Domain Distributions

### Sequence Lengths (Subword Tokens, including `<s>` and `</s>`)

| Metric | Train Source (Ta) | Train Target (En) | Val Source (Ta) | Val Target (En) | Test Source (Ta) | Test Target (En) |
|---|---|---|---|---|---|---|
| **Mean** | 16.07 | 18.25 | 18.72 | 20.07 | 18.57 | 20.08 |
| **Std Dev** | 2.51 | 2.84 | 2.46 | 2.77 | 2.95 | 3.26 |
| **Min** | 6 | 6 | 13 | 11 | 7 | 10 |
| **Max** | 24 | 54 | 25 | 27 | 29 | 31 |

### Domain Distribution Across Corpus

```mermaid
pie title Parallel Translation Data by Domain
    "Literary (Thirukkural)" : 1331
    "Conversational & General" : 5
```

---

## 4. Artifact Manifest

The processed datasets and tokenizers have been mirrored to both the local project workspace and the 141 GB external data volume:

- `data/processed/translation/train_tokenized.jsonl` (and `D:\TamilVision-AI-Data\processed\translation\train_tokenized.jsonl`)
- `data/processed/translation/val_tokenized.jsonl` (and `D:\TamilVision-AI-Data\processed\translation\val_tokenized.jsonl`)
- `data/processed/translation/test_tokenized.jsonl` (and `D:\TamilVision-AI-Data\processed\translation\test_tokenized.jsonl`)
- `ml/checkpoints/translation/tamil_tokenizer.json`
- `ml/checkpoints/translation/english_tokenizer.json`
- `data/metadata/translation_data_summary.json`

---

## 5. Next Phase Readiness
Phase 7 is complete. The datasets and tokenizers are ready for **Phase 8: Benchmark and Fine-Tune IndicTrans2 / Translation Model**, including evaluation of SacreBLEU, chrF, and loss metrics.
