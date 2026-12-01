# Multilingual Multi-Dataset Acquisition Report (All 20 Languages)

- **Generated:** 2026-12-01T18:41:27.136599
- **Languages Covered:** All 20 supported languages (`en` + 19 paired languages)
- **Total Clean Deduplicated Pairs:** `313,038`
- **Unified SQLite TM:** `D:\TamilVision-AI-Data\multilingual\processed\multilingual_tm.db` (`308,288` rows, `169.16 MB`)
- **Joint Bidirectional Training Rows:** `228,000` train / `4,560` val / `3,040` test
- **New Khasi Bhasaflow Rows Added to `khasi_tm.db`:** `33`

## Per-Language Multi-Dataset Breakdown

| Language | Clean Pairs | Train | Val | Test | Datasets Combined |
| :--- | ---: | ---: | ---: | ---: | :--- |
| `ta` | 13,616 | 13,066 | 300 | 250 | opus-100 (5,300), ai4bharat/samanantar (6,796), ncert-indic (1,214), mteb/tatoeba (306) |
| `hi` | 24,981 | 24,431 | 300 | 250 | ai4bharat/samanantar (6,703), st/tatoeba (4,577), st/talks (4,883), opus-100 (6,257), ncert-indic (1,567), mteb/tatoeba (994) |
| `te` | 13,667 | 13,117 | 300 | 250 | ai4bharat/samanantar (6,935), opus-100 (5,277), ncert-indic (1,231), mteb/tatoeba (224) |
| `ml` | 15,409 | 14,859 | 300 | 250 | ncert-indic (1,223), ai4bharat/samanantar (6,904), opus-100 (6,602), mteb/tatoeba (680) |
| `kn` | 14,104 | 13,554 | 300 | 250 | ai4bharat/samanantar (6,932), opus-100 (5,943), ncert-indic (1,229) |
| `bn` | 15,622 | 15,072 | 300 | 250 | ai4bharat/samanantar (6,846), opus-100 (6,543), ncert-indic (1,236), mteb/tatoeba (997) |
| `mr` | 24,864 | 24,314 | 300 | 250 | ai4bharat/samanantar (6,903), opus-100 (6,572), st/tatoeba (4,427), st/talks (4,863), mteb/tatoeba (923), ncert-indic (1,176) |
| `gu` | 18,762 | 18,212 | 300 | 250 | ncert-indic (1,227), opus-100 (5,622), ai4bharat/samanantar (6,908), st/talks (4,854), st/tatoeba (151) |
| `pa` | 12,765 | 12,215 | 300 | 250 | ncert-indic (1,231), ai4bharat/samanantar (6,780), opus-100 (4,754) |
| `ur` | 13,918 | 13,368 | 300 | 250 | ncert-indic (1,235), opus-100 (6,013), st/talks (4,842), st/tatoeba (860), mteb/tatoeba (968) |
| `fr` | 16,675 | 16,125 | 300 | 250 | opus-100 (6,161), mteb/tatoeba (996), st/talks (4,793), st/tatoeba (4,725) |
| `de` | 16,053 | 15,503 | 300 | 250 | mteb/tatoeba (998), st/tatoeba (4,177), st/talks (4,809), opus-100 (6,069) |
| `es` | 17,267 | 16,717 | 300 | 250 | st/talks (4,854), opus-100 (6,444), st/tatoeba (4,970), mteb/tatoeba (999) |
| `ar` | 18,439 | 17,889 | 300 | 250 | opus-100 (6,637), st/talks (4,867), mteb/tatoeba (1,000), st/tatoeba (4,722), ncert-indic (1,213) |
| `ja` | 17,082 | 16,532 | 300 | 250 | st/talks (4,866), opus-100 (6,740), st/tatoeba (4,476), mteb/tatoeba (1,000) |
| `ko` | 16,797 | 16,247 | 300 | 250 | st/tatoeba (4,271), mteb/tatoeba (996), st/talks (4,878), opus-100 (6,652) |
| `zh` | 12,011 | 11,461 | 300 | 250 | st/tatoeba (4,864), opus-100 (6,152), mteb/tatoeba (995) |
| `ru` | 17,055 | 16,505 | 300 | 250 | st/tatoeba (4,928), opus-100 (6,288), st/talks (4,839), mteb/tatoeba (1,000) |
| `kha` | 13,951 | 13,401 | 300 | 250 | bhasaflow-corpus-v1 (199), bhasaflow-sample-v1 (61), khasi-hf (13,691) |
