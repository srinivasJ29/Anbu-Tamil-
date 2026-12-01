# Khasi Multi-Dataset Analysis Report

Automated audit of public Khasi parallel & monolingual corpora downloaded to `D:\TamilVision-AI-Data\khasi\raw\`.

## Dataset Summary

| File | Type | Total Rows | Clean Unique Pairs | Clean Yield | Avg Words (EN / KHA) | Khasi `ï` % |
| :--- | :--- | ---: | ---: | ---: | :---: | ---: |
| `damerajee_khasi_datasets.csv` | Monolingual/Other (`id, text`) | 8,393 | — | — | — | — |
| `damerajee_khasi_essays.csv` | Monolingual/Other (`text`) | 3,539 | — | — | — | — |
| `user10383_large_test.parquet` | Parallel EN-KHA | 101,838 | 101,550 | 99.72% | 13.22 / 18.14 | 4.09% |
| `user10383_small_test.parquet` | Parallel EN-KHA | 35,241 | 33,214 | 94.25% | 3.29 / 5.05 | 0.18% |
| `user10383_small_train.parquet` | Parallel EN-KHA | 431,337 | 405,888 | 94.1% | 3.26 / 5.04 | 0.23% |

## Key Findings

- **`damerajee_khasi_datasets.csv`**: Columns `['id', 'text']`, 8,393 rows.
- **`damerajee_khasi_essays.csv`**: Columns `['text']`, 3,539 rows.
- **`user10383_large_test.parquet`**: 10 identical EN=KHA rows, 11 punctuation/digit-only rows, 0 exact duplicates -> **101,550 clean unique pairs**.
- **`user10383_small_test.parquet`**: 547 identical EN=KHA rows, 21 punctuation/digit-only rows, 0 exact duplicates -> **33,214 clean unique pairs**.
- **`user10383_small_train.parquet`**: 8,468 identical EN=KHA rows, 270 punctuation/digit-only rows, 0 exact duplicates -> **405,888 clean unique pairs**.
