"""
TamilVision AI - Khasi Multi-Dataset Analyzer
Analyzes multiple Khasi parallel and monolingual datasets (schema, noise, duplicates,
diacritics, length distributions, and vocabulary overlap) without modifying any deployed
Tamil/English artifacts.
"""

import json
import os
import re
import unicodedata
from collections import Counter
from typing import Any, Dict, List

import pandas as pd
import pyarrow.parquet as pq

RAW_DIR = r"D:\TamilVision-AI-Data\khasi\raw"
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REPORT_JSON = os.path.join(PROJECT_ROOT, "data", "metadata", "khasi_dataset_analysis.json")
REPORT_MD = os.path.join(PROJECT_ROOT, "docs", "KHASI_DATASET_ANALYSIS.md")


def load_dataframe(fpath: str) -> pd.DataFrame:
    if fpath.endswith(".parquet"):
        return pq.read_table(fpath).to_pandas()
    return pd.read_csv(fpath)


def analyze_parallel_df(df: pd.DataFrame, name: str) -> Dict[str, Any]:
    total = len(df)
    nulls = {k: int(v) for k, v in df.isna().sum().to_dict().items()}
    df_clean = df.dropna(subset=["en", "kha"]).copy()
    df_clean["en"] = df_clean["en"].astype(str).map(lambda s: unicodedata.normalize("NFC", s.strip()))
    df_clean["kha"] = df_clean["kha"].astype(str).map(lambda s: unicodedata.normalize("NFC", s.strip()))

    empty_mask = (df_clean["en"] == "") | (df_clean["kha"] == "")
    identical_mask = df_clean["en"].str.lower() == df_clean["kha"].str.lower()
    punct_mask = df_clean["en"].str.match(r"^[\W\d_]+$") | df_clean["kha"].str.match(r"^[\W\d_]+$")
    exact_dups = int(df_clean.duplicated(subset=["en", "kha"]).sum())

    en_words = df_clean["en"].str.split().str.len()
    kha_words = df_clean["kha"].str.split().str.len()
    ratio = kha_words / en_words.clip(lower=1)

    has_i_dia = int(df_clean["kha"].str.contains(r"[ïÏ]", regex=True).sum())
    has_n_tilde = int(df_clean["kha"].str.contains(r"[ñÑ]", regex=True).sum())

    valid_mask = (
        ~empty_mask
        & ~identical_mask
        & ~punct_mask
        & (en_words >= 2)
        & (kha_words >= 2)
        & (en_words <= 120)
        & (kha_words <= 120)
        & (ratio >= 0.25)
        & (ratio <= 4.0)
    )
    valid_df = df_clean[valid_mask].drop_duplicates(subset=["en", "kha"])

    # Compute top Khasi words from valid pairs
    kha_counter: Counter = Counter()
    for s in valid_df["kha"].head(50000):
        kha_counter.update(re.findall(r"[a-zA-Z\u00C0-\u024F']+", s.lower()))

    samples = [
        {"en": r["en"], "kha": r["kha"]}
        for _, r in valid_df.head(5).iterrows()
    ]

    return {
        "file": name,
        "type": "parallel_en_kha",
        "total_rows": int(total),
        "nulls": nulls,
        "empty_rows": int(empty_mask.sum()),
        "identical_en_kha_rows": int(identical_mask.sum()),
        "punct_or_digit_only_rows": int(punct_mask.sum()),
        "exact_duplicate_rows": exact_dups,
        "clean_unique_valid_pairs": int(len(valid_df)),
        "clean_yield_pct": round(len(valid_df) / max(1, total) * 100, 2),
        "en_words_stats": {
            "mean": round(float(en_words.mean()), 2),
            "p50": float(en_words.median()),
            "p95": float(en_words.quantile(0.95)),
        },
        "kha_words_stats": {
            "mean": round(float(kha_words.mean()), 2),
            "p50": float(kha_words.median()),
            "p95": float(kha_words.quantile(0.95)),
        },
        "khasi_diacritics": {
            "rows_with_i_diaeresis": has_i_dia,
            "pct_with_i_diaeresis": round(has_i_dia / max(1, len(df_clean)) * 100, 2),
            "rows_with_n_tilde": has_n_tilde,
            "pct_with_n_tilde": round(has_n_tilde / max(1, len(df_clean)) * 100, 2),
        },
        "top_20_khasi_tokens": kha_counter.most_common(20),
        "clean_samples": samples,
    }


def analyze_monolingual_df(df: pd.DataFrame, name: str) -> Dict[str, Any]:
    total = len(df)
    nulls = {k: int(v) for k, v in df.isna().sum().to_dict().items()}
    cols = list(df.columns)
    samples = []
    for _, row in df.head(3).iterrows():
        samples.append({str(k): str(v)[:140] for k, v in row.items()})
    return {
        "file": name,
        "type": "monolingual_or_custom",
        "columns": cols,
        "total_rows": int(total),
        "nulls": nulls,
        "samples": samples,
    }


def main():
    if not os.path.isdir(RAW_DIR):
        raise FileNotFoundError(f"Raw Khasi directory not found: {RAW_DIR}")

    results: List[Dict[str, Any]] = []
    for fname in sorted(os.listdir(RAW_DIR)):
        fpath = os.path.join(RAW_DIR, fname)
        if not (fname.endswith(".parquet") or fname.endswith(".csv")):
            continue
        df = load_dataframe(fpath)
        if "en" in df.columns and "kha" in df.columns:
            res = analyze_parallel_df(df, fname)
        else:
            res = analyze_monolingual_df(df, fname)
        results.append(res)
        print(json.dumps(res, indent=2, ensure_ascii=False))

    os.makedirs(os.path.dirname(REPORT_JSON), exist_ok=True)
    with open(REPORT_JSON, "w", encoding="utf-8") as f:
        json.dump({"datasets": results}, f, indent=2, ensure_ascii=False)

    # Generate concise markdown report
    lines = [
        "# Khasi Multi-Dataset Analysis Report",
        "",
        "Automated audit of public Khasi parallel & monolingual corpora downloaded to `D:\\TamilVision-AI-Data\\khasi\\raw\\`.",
        "",
        "## Dataset Summary",
        "",
        "| File | Type | Total Rows | Clean Unique Pairs | Clean Yield | Avg Words (EN / KHA) | Khasi `ï` % |",
        "| :--- | :--- | ---: | ---: | ---: | :---: | ---: |",
    ]
    for r in results:
        if r["type"] == "parallel_en_kha":
            lines.append(
                f"| `{r['file']}` | Parallel EN-KHA | {r['total_rows']:,} | {r['clean_unique_valid_pairs']:,} | "
                f"{r['clean_yield_pct']}% | {r['en_words_stats']['mean']} / {r['kha_words_stats']['mean']} | "
                f"{r['khasi_diacritics']['pct_with_i_diaeresis']}% |"
            )
        else:
            lines.append(
                f"| `{r['file']}` | Monolingual/Other (`{', '.join(r['columns'])}`) | {r['total_rows']:,} | — | — | — | — |"
            )

    lines.extend(["", "## Key Findings", ""])
    for r in results:
        if r["type"] == "parallel_en_kha":
            lines.append(
                f"- **`{r['file']}`**: {r['identical_en_kha_rows']:,} identical EN=KHA rows, "
                f"{r['punct_or_digit_only_rows']:,} punctuation/digit-only rows, "
                f"{r['exact_duplicate_rows']:,} exact duplicates -> **{r['clean_unique_valid_pairs']:,} clean unique pairs**."
            )
        else:
            lines.append(f"- **`{r['file']}`**: Columns `{r['columns']}`, {r['total_rows']:,} rows.")

    os.makedirs(os.path.dirname(REPORT_MD), exist_ok=True)
    with open(REPORT_MD, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    print(f"\nSaved JSON report -> {REPORT_JSON}")
    print(f"Saved Markdown report -> {REPORT_MD}")


if __name__ == "__main__":
    main()
