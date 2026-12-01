# Multilingual 20-Language Translation Evaluation Report

- **Generated:** 2026-12-01T19:15:05.468284
- **Held-Out Test Directions Evaluated:** `228` across all 19 non-English languages <-> `en` (all 20 languages)
- **Joint Trained Seq2Seq Overall:** chrF++ `7.67` | SacreBLEU `0.18` | Mean Latency `218.2ms`
- **Hybrid Neural Stack Overall (NLLB-200 / Khasi CT2 INT8):** chrF++ `49.29` | SacreBLEU `28.11` | Token F1 `46.77%` | Mean Latency `1359.59ms`

## Per-Language Held-Out Test Metrics

| Language | Pairs Tested | Trained Seq2Seq chrF++ | Hybrid Stack chrF++ | Hybrid SacreBLEU | Hybrid Mean Latency |
| :--- | ---: | ---: | ---: | ---: | ---: |
| `ta` | 12 | 8.86 | 50.53 | 26.55 | 1899.0ms |
| `hi` | 12 | 8.08 | 39.59 | 12.31 | 1846.7ms |
| `te` | 12 | 7.35 | 52.17 | 25.42 | 1738.7ms |
| `ml` | 12 | 8.13 | 43.53 | 18.44 | 1284.5ms |
| `kn` | 12 | 6.44 | 50.33 | 11.14 | 1415.8ms |
| `bn` | 12 | 7.85 | 37.88 | 12.16 | 1410.9ms |
| `mr` | 12 | 8.78 | 38.55 | 16.19 | 880.9ms |
| `gu` | 12 | 6.33 | 45.63 | 21.30 | 1277.1ms |
| `pa` | 12 | 5.48 | 30.66 | 6.19 | 890.5ms |
| `ur` | 12 | 8.63 | 48.64 | 21.97 | 2459.6ms |
| `fr` | 12 | 7.44 | 67.07 | 51.71 | 1788.2ms |
| `de` | 12 | 8.64 | 56.12 | 31.58 | 1355.2ms |
| `es` | 12 | 9.09 | 70.69 | 62.89 | 1141.6ms |
| `ar` | 12 | 6.83 | 49.53 | 31.14 | 1486.7ms |
| `ja` | 12 | 6.67 | 33.59 | 18.89 | 1198.7ms |
| `ko` | 12 | 6.15 | 23.81 | 5.45 | 979.1ms |
| `zh` | 12 | 6.10 | 42.41 | 24.16 | 1010.7ms |
| `ru` | 12 | 8.87 | 52.54 | 37.35 | 856.1ms |
| `kha` | 12 | 8.86 | 97.24 | 93.54 | 912.3ms |
