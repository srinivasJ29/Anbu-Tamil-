# Legal Compliance & License Manifest

**Project:** TamilVision AI  
**Audit Date:** 2026-11-28  
**Compliance Standard:** Strict adherence to dataset author terms, academic attribution requirements, and commercial/non-commercial boundaries.

---

## 1. Dataset License Summary

| Resource ID | Resource Name | License Type | Commercial Use Permitted? | Attribution Required? | Primary Requirement |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `ltg_uoj_ocr` | Tamil OCR Benchmark | CC-BY-4.0 | Yes (Conditional) | **Yes** | Must cite LTG-UoJ academic publications and preserve copyright notices. |
| `tessdata_tam_best` | Tesseract tam.traineddata | Apache 2.0 | **Yes** | **Yes** | Include Apache 2.0 license notice and disclaimer. |
| `hf_tamil_ocr_bench` | Tamil OCR Benchmark v1 | CC-BY-4.0 | Yes (Conditional) | **Yes** | Credit original authors and benchmarks. |
| `hf_ocr_bench_1000` | OCR-Bench1000-Tamil | MIT | **Yes** | **Yes** | Include MIT license text in software distributions. |
| `uthcd_hwcr` | uTHCD / HP Labs HWCR | Research-Only | **NO** | **Yes** | Research, evaluation, and educational use only. Prohibited from proprietary commercial training. |
| `bpcc_ta_en` | BPCC ta-en subset | CC-BY-4.0 | Yes (Conditional) | **Yes** | Must cite AI4Bharat BPCC research paper. |
| `samanantar_ta_en` | Samanantar ta-en subset | CC-BY-NC-4.0 | **NO** | **Yes** | strictly non-commercial research; must cite Ramesh et al., 2022. |
| `indictrans2_200m` | IndicTrans2 Weights | MIT | **Yes** | **Yes** | Permissive open-source license. |
| `thirukkural_1330` | Complete 1330 Kurals | Public Domain / CC0 | **Yes** | **Yes** (Ethical) | Classical heritage work (1st-5th century CE); G.U. Pope translation in public domain. |

---

## 2. Commercial vs. Non-Commercial Deployment Policy

1. **Academic & Research Artifacts**:
   - Models trained with `samanantar_ta_en` or `uthcd_hwcr` inherit **Non-Commercial Research (CC-BY-NC / Research-Only)** status.
2. **Commercial Deployment Ready Pipeline**:
   - If a commercial-use deployment is required in the future:
     - OCR: Train exclusively on `hf_ocr_bench_1000` (MIT), `ltg_uoj_ocr` (CC-BY), and synthetically generated font data (CC0/Apache 2.0).
     - Translation: Fine-tune `indictrans2_200m` (MIT) exclusively on `bpcc_ta_en` (CC-BY) and public domain literary texts (CC0).
     - This guarantees 100% commercial compliance.
