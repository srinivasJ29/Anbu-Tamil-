"""
TamilVision AI - Khasi Multi-Dataset Cleaning, Deduplication & Tokenizer Preparation
Builds leak-free bidirectional Khasi <-> English train/val/test JSONL splits
and trains Khasi BPE tokenizers in isolated directories.
"""

import json
import os
import re
import sys
import unicodedata
from collections import Counter

import pandas as pd
import pyarrow.parquet as pq

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from ml.translation.preprocessing.khasi_tokenizer import KhasiSubwordTokenizer

RAW_DIR = r"D:\TamilVision-AI-Data\khasi\raw"
PROCESSED_DIR = r"D:\TamilVision-AI-Data\khasi\processed"
CKPT_DIR = os.path.join(PROJECT_ROOT, "ml", "checkpoints", "translation", "khasi")

NOISE_PATTERN = re.compile(r"(%\d|%\w|https?://|<[^>]+>|\{|\}|\[|\])")


def normalize_text(text: str) -> str:
    return re.sub(r"\s+", " ", unicodedata.normalize("NFC", str(text))).strip()


def is_clean_pair(en: str, kha: str, min_words: int = 2, max_words: int = 35) -> bool:
    if not en or not kha:
        return False
    if en.lower() == kha.lower():
        return False
    if NOISE_PATTERN.search(en) or NOISE_PATTERN.search(kha):
        return False
    if re.match(r"^[\W\d_]+$", en) or re.match(r"^[\W\d_]+$", kha):
        return False
    en_w = en.split()
    kha_w = kha.split()
    if len(en_w) < min_words or len(kha_w) < min_words:
        return False
    if len(en_w) > max_words or len(kha_w) > max_words:
        return False
    ratio = len(kha_w) / max(1, len(en_w))
    if ratio < 0.35 or ratio > 3.5:
        return False
    return True


def extract_clean_pairs(parquet_path: str, source_tag: str, max_rows: int) -> list:
    df = pq.read_table(parquet_path, columns=["en", "kha"]).to_pandas()
    df = df.dropna(subset=["en", "kha"])
    pairs = []
    for en_raw, kha_raw in zip(df["en"], df["kha"]):
        en = normalize_text(en_raw)
        kha = normalize_text(kha_raw)
        if is_clean_pair(en, kha):
            pairs.append({"en": en, "kha": kha, "source": source_tag})
            if len(pairs) >= max_rows:
                break
    return pairs


def save_jsonl(rows: list, path: str) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        for row in rows:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")


def main():
    print("=" * 70)
    print("TamilVision AI - Khasi Multi-Dataset Cleaning & Preparation")
    print("=" * 70)

    small_train_path = os.path.join(RAW_DIR, "user10383_small_train.parquet")
    small_test_path = os.path.join(RAW_DIR, "user10383_small_test.parquet")
    large_test_path = os.path.join(RAW_DIR, "user10383_large_test.parquet")
    essays_path = os.path.join(RAW_DIR, "damerajee_khasi_essays.csv")

    # Collect stratified clean pairs from short conversational + long full-sentence corpora
    short_pairs = extract_clean_pairs(small_train_path, "user10383_small_train", max_rows=14000)
    long_pool = extract_clean_pairs(large_test_path, "user10383_large_test", max_rows=10000)
    small_eval_pool = extract_clean_pairs(small_test_path, "user10383_small_test", max_rows=4000)

    # Deduplicate globally by normalized (en.lower(), kha.lower()) to prevent train/val/test leakage
    seen = set()
    train_pairs, val_pairs, test_pairs = [], [], []

    def add_unique(pool: list, target: list, limit: int) -> None:
        for item in pool:
            key = (item["en"].lower(), item["kha"].lower())
            if key in seen:
                continue
            seen.add(key)
            target.append(item)
            if len(target) >= limit:
                break

    # Train: 12,000 short + 6,000 full-sentence pairs = 18,000 parallel pairs (36,000 bidirectional examples)
    add_unique(short_pairs, train_pairs, 12000)
    add_unique(long_pool[:7000], train_pairs, 18000)

    # Val: 1,000 short + 1,000 long = 2,000 parallel pairs
    add_unique(small_eval_pool[:1500], val_pairs, 1000)
    add_unique(long_pool[7000:8500], val_pairs, 2000)

    # Test: 1,000 short + 1,000 long = 2,000 parallel pairs
    add_unique(small_eval_pool[1500:], test_pairs, 1000)
    add_unique(long_pool[8500:], test_pairs, 2000)

    # Build bidirectional JSONL rows
    def make_bidirectional(pairs: list, split_name: str) -> list:
        out = []
        for idx, p in enumerate(pairs):
            out.append({
                "id": f"kha_{split_name}_{idx}_k2e",
                "direction": "kha->en",
                "source_text": f"<2en> {p['kha']}",
                "target_text": p["en"],
                "raw_source": p["kha"],
                "source_corpus": p["source"],
            })
            out.append({
                "id": f"kha_{split_name}_{idx}_e2k",
                "direction": "en->kha",
                "source_text": f"<2kha> {p['en']}",
                "target_text": p["kha"],
                "raw_source": p["en"],
                "source_corpus": p["source"],
            })
        return out

    train_bi = make_bidirectional(train_pairs, "train")
    val_bi = make_bidirectional(val_pairs, "val")
    test_bi = make_bidirectional(test_pairs, "test")

    save_jsonl(train_bi, os.path.join(PROCESSED_DIR, "khasi_train.jsonl"))
    save_jsonl(val_bi, os.path.join(PROCESSED_DIR, "khasi_val.jsonl"))
    save_jsonl(test_bi, os.path.join(PROCESSED_DIR, "khasi_test.jsonl"))

    # Also incorporate monolingual Khasi essays/prose into shared tokenizer vocabulary for strong Khasi coverage
    mono_texts = []
    if os.path.exists(essays_path):
        df_essays = pd.read_csv(essays_path).dropna()
        mono_texts.extend([normalize_text(t) for t in df_essays["text"].head(1500)])

    all_texts = (
        [p["kha"] for p in train_pairs[:6000]]
        + [p["en"] for p in train_pairs[:6000]]
        + mono_texts[:1500]
    )

    print(f"Training shared Khasi-English BPE tokenizer on {len(all_texts):,} sequences...")
    shared_tok = KhasiSubwordTokenizer(vocab_size=3200, min_freq=5)
    shared_tok.train(all_texts)

    os.makedirs(CKPT_DIR, exist_ok=True)
    tok_path = os.path.join(CKPT_DIR, "khasi_bpe_tokenizer.json")
    shared_tok.save(tok_path)

    summary = {
        "train_parallel_pairs": len(train_pairs),
        "train_bidirectional_examples": len(train_bi),
        "val_parallel_pairs": len(val_pairs),
        "test_parallel_pairs": len(test_pairs),
        "tokenizer_vocab_size": len(shared_tok),
        "tokenizer_path": tok_path,
        "processed_dir": PROCESSED_DIR,
    }
    with open(os.path.join(PROJECT_ROOT, "data", "metadata", "khasi_prep_summary.json"), "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2)

    print("Preparation Summary:")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
