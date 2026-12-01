"""
TamilVision AI - Multi-Source Multilingual Dataset Acquisition, Cleaning & TM Builder
Downloads, cleans, deduplicates, splits (train/val/test), and indexes parallel datasets
for ALL 20 supported languages (19 non-English languages paired with English) onto D:\\TamilVision-AI-Data.
"""

import csv
from collections import Counter, defaultdict
from datetime import datetime
import gzip
import hashlib
import json
import os
import random
import re
import shutil
import sqlite3
import sys
import unicodedata
from typing import Dict, List, Optional, Tuple

os.environ["HF_HOME"] = r"D:\TamilVision-AI-Data\hf_cache"
os.environ["HF_HUB_DISABLE_SYMLINKS_WARNING"] = "1"
os.environ["HF_HUB_DOWNLOAD_TIMEOUT"] = "30"

from huggingface_hub import HfApi, HfFileSystem, hf_hub_download
import pandas as pd
import pyarrow.parquet as pq

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(line_buffering=True)

_HF_FS = HfFileSystem()

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
KHASI_RAW_DIR = r"D:\TamilVision-AI-Data\khasi\raw"
KHASI_PROCESSED_DIR = r"D:\TamilVision-AI-Data\khasi\processed"
MULTI_ROOT = r"D:\TamilVision-AI-Data\multilingual"
MULTI_RAW_DIR = os.path.join(MULTI_ROOT, "raw")
MULTI_PROCESSED_DIR = os.path.join(MULTI_ROOT, "processed")
MULTI_TM_DB = os.path.join(MULTI_PROCESSED_DIR, "multilingual_tm.db")
REPORT_MD = os.path.join(PROJECT_ROOT, "docs", "MULTILINGUAL_DATASET_REPORT.md")
STATS_JSON = os.path.join(PROJECT_ROOT, "data", "metadata", "multilingual_dataset_stats.json")

TARGET_LANGS = [
    "ta", "hi", "te", "ml", "kn", "bn", "mr", "gu", "pa", "ur",
    "fr", "de", "es", "ar", "ja", "ko", "zh", "ru", "kha",
]

TATOEBA_MTEB_MAP = {
    "ta": "test/tam-eng.jsonl.gz",
    "hi": "test/hin-eng.jsonl.gz",
    "te": "test/tel-eng.jsonl.gz",
    "ml": "test/mal-eng.jsonl.gz",
    "bn": "test/ben-eng.jsonl.gz",
    "mr": "test/mar-eng.jsonl.gz",
    "ur": "test/urd-eng.jsonl.gz",
    "fr": "test/fra-eng.jsonl.gz",
    "de": "test/deu-eng.jsonl.gz",
    "es": "test/spa-eng.jsonl.gz",
    "ar": "test/ara-eng.jsonl.gz",
    "ja": "test/jpn-eng.jsonl.gz",
    "ko": "test/kor-eng.jsonl.gz",
    "zh": "test/cmn-eng.jsonl.gz",
    "ru": "test/rus-eng.jsonl.gz",
}

ST_TATOEBA_LANGS = {"hi", "mr", "gu", "ur", "fr", "de", "es", "ar", "ja", "ko", "zh", "ru"}
ST_TALKS_LANGS = {"hi", "mr", "gu", "ur", "fr", "de", "es", "ar", "ja", "ko", "ru"}
NCERT_LANGS = {"ar", "bn", "gu", "hi", "kn", "ml", "mr", "pa", "ta", "te", "ur"}

URL_RE = re.compile(r"https?://\S+|www\.\S+|<[^>]+>", re.IGNORECASE)
WHITESPACE_RE = re.compile(r"\s+")
NORM_PUNCT_RE = re.compile(r"[\"'`.,!?;:()\[\]{}<>/\\|@#$%^&*_+=~-]+")


def clean_text(text: str) -> str:
    if not isinstance(text, str):
        return ""
    s = unicodedata.normalize("NFC", text).strip()
    s = URL_RE.sub(" ", s)
    return WHITESPACE_RE.sub(" ", s).strip()


def norm_key(text: str) -> str:
    s = unicodedata.normalize("NFC", text).lower().strip()
    s = NORM_PUNCT_RE.sub(" ", s)
    return WHITESPACE_RE.sub(" ", s).strip()


def is_valid_pair(en: str, tgt: str, lang: str) -> bool:
    if not en or not tgt:
        return False
    if len(en) < 2 or len(tgt) < 1 or len(en) > 260 or len(tgt) > 260:
        return False
    if en.lower() == tgt.lower() and lang != "kha" and len(en) > 12:
        return False
    # Reject lines that are mostly digits/symbols
    en_alpha = sum(1 for c in en if c.isalpha())
    tgt_alpha = sum(1 for c in tgt if c.isalpha())
    if en_alpha < 2 or tgt_alpha < 1:
        return False
    # Use char length ratio so CJK/Indic spacing differences don't drop good pairs
    char_ratio = len(tgt) / max(1, len(en))
    if char_ratio > 4.5 or char_ratio < 0.15:
        return False
    return True


def stream_parquet_rows(repo: str, fname: str, max_rows: int) -> List[Dict]:
    path = f"datasets/{repo}/{fname}"
    for attempt in range(2):
        try:
            with _HF_FS.open(path, "rb") as f:
                pf = pq.ParquetFile(f)
                out: List[Dict] = []
                for batch in pf.iter_batches(batch_size=min(2048, max_rows)):
                    out.extend(batch.to_pylist())
                    if len(out) >= max_rows:
                        break
                return out[:max_rows]
        except Exception as exc:
            if attempt == 1:
                print(f"  [stream:{repo}/{fname}] skip ({exc})")
    return []


def iter_parquet_rows(path: str, max_rows: int) -> List[Dict]:
    pf = pq.ParquetFile(path)
    out: List[Dict] = []
    for batch in pf.iter_batches(batch_size=2048):
        out.extend(batch.to_pylist())
        if len(out) >= max_rows:
            break
    return out[:max_rows]


def fetch_opus100(lang: str, max_rows: int = 7000) -> List[Tuple[str, str, str, int]]:
    pair = f"{min(lang, 'en')}-{max(lang, 'en')}"
    records: List[Tuple[str, str, str, int]] = []
    for split in ("test", "validation", "train"):
        if len(records) >= max_rows:
            break
        fname = f"{pair}/{split}-00000-of-00001.parquet"
        rows = stream_parquet_rows("Helsinki-NLP/opus-100", fname, max_rows - len(records))
        for r in rows:
            tr = r.get("translation") or {}
            en = tr.get("en", "")
            tgt = tr.get(lang, "")
            if en and tgt:
                records.append((en, tgt, "opus-100", 2))
    return records


def fetch_samanantar(lang: str, saman_files: List[str], max_rows: int = 7000) -> List[Tuple[str, str, str, int]]:
    hits = sorted(f for f in saman_files if f.startswith(f"{lang}/"))
    if not hits:
        return []
    rows = stream_parquet_rows("ai4bharat/samanantar", hits[0], max_rows)
    out = []
    for r in rows:
        en = r.get("src", "")
        tgt = r.get("tgt", "")
        if en and tgt:
            out.append((en, tgt, "ai4bharat/samanantar", 2))
    return out


def fetch_mteb_tatoeba(lang: str, max_rows: int = 5000) -> List[Tuple[str, str, str, int]]:
    fname = TATOEBA_MTEB_MAP.get(lang)
    if not fname:
        return []
    try:
        local = hf_hub_download("mteb/tatoeba-bitext-mining", fname, repo_type="dataset")
    except Exception as exc:
        print(f"  [tatoeba:{lang}] skip ({exc})")
        return []
    out = []
    with gzip.open(local, "rt", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            item = json.loads(line)
            tgt = item.get("sentence1", "")
            en = item.get("sentence2", "")
            if en and tgt:
                out.append((en, tgt, "mteb/tatoeba", 1))
            if len(out) >= max_rows:
                break
    return out


def fetch_st_parallel(repo: str, lang: str, max_rows: int = 5000) -> List[Tuple[str, str, str, int]]:
    out: List[Tuple[str, str, str, int]] = []
    tag = "st/tatoeba" if "tatoeba" in repo else "st/talks"
    prio = 1 if "tatoeba" in repo else 2
    for split in ("dev", "train"):
        if len(out) >= max_rows:
            break
        fname = f"en-{lang}/{split}-00000-of-00001.parquet"
        rows = stream_parquet_rows(repo, fname, max_rows - len(out))
        for r in rows:
            en = r.get("english", "")
            tgt = r.get("non_english", "")
            if en and tgt:
                out.append((en, tgt, tag, prio))
    return out


def fetch_ncert(lang: str, ncert_files: List[str], max_rows: int = 5000) -> List[Tuple[str, str, str, int]]:
    hits = sorted(f for f in ncert_files if f.startswith(f"{lang}/"))
    out: List[Tuple[str, str, str, int]] = []
    for fname in hits[:4]:
        if len(out) >= max_rows:
            break
        rows = stream_parquet_rows("oss-codes/NCERT-Parallel-Dataset-Indic", fname, max_rows - len(out))
        for r in rows:
            en = r.get("en", "")
            tgt = r.get("translation", "")
            if en and tgt:
                out.append((en, tgt, "ncert-indic", 1))
    return out


def fetch_khasi_all(max_rows: int = 16000) -> Tuple[List[Tuple[str, str, str, int]], int]:
    """Downloads new Bhasaflow Khasi corpora and combines with existing clean Khasi splits."""
    os.makedirs(KHASI_RAW_DIR, exist_ok=True)
    new_pairs: List[Tuple[str, str, str, int]] = []

    bhasaflow_specs = [
        (
            "MEDHARVIX-SYSTEMS/bhasaflow-khasi-english-parallel-corpus-v1",
            "data/bhasaflow-khasi-english-parallel-corpus-v1.csv",
            "bhasaflow_corpus_v1.csv",
            "bhasaflow-corpus-v1",
        ),
        (
            "1infinity0/bhasaflow-khasi-english-parallel-sample-v1",
            "data/metadata.csv",
            "bhasaflow_sample_v1.csv",
            "bhasaflow-sample-v1",
        ),
    ]
    for repo, remote_file, local_name, tag in bhasaflow_specs:
        try:
            dl = hf_hub_download(repo, remote_file, repo_type="dataset")
            dst = os.path.join(KHASI_RAW_DIR, local_name)
            shutil.copy2(dl, dst)
            df = pd.read_csv(dst)
            for _, row in df.iterrows():
                en = str(row.get("english_text", "") or "")
                kh = str(row.get("khasi_text", "") or "")
                if en and kh:
                    new_pairs.append((en, kh, tag, 1))
        except Exception as exc:
            print(f"  [khasi:{repo}] error: {exc}")

    # Load existing cleaned Khasi processed splits if available
    existing_pairs: List[Tuple[str, str, str, int]] = []
    for split_name in ("khasi_train.jsonl", "khasi_val.jsonl", "khasi_test.jsonl"):
        p = os.path.join(KHASI_PROCESSED_DIR, split_name)
        if os.path.exists(p):
            with open(p, "r", encoding="utf-8") as f:
                for line in f:
                    if not line.strip():
                        continue
                    obj = json.loads(line)
                    if obj.get("direction") == "en->kha":
                        existing_pairs.append((obj["source_text"], obj["target_text"], obj.get("source_dataset", "khasi-hf"), 2))

    # Also read full user10383 parquet if we want balanced diversity
    user_train = os.path.join(KHASI_RAW_DIR, "user10383_small_train.parquet")
    if len(existing_pairs) < max_rows and os.path.exists(user_train):
        for r in iter_parquet_rows(user_train, max_rows):
            en = r.get("en", "")
            kh = r.get("kha", "")
            if en and kh:
                existing_pairs.append((en, kh, "user10383-khasi", 2))

    # Append new Bhasaflow pairs into khasi_tm.db (`pairs` + FTS5) cleanly without duplicates
    khasi_tm = os.path.join(KHASI_PROCESSED_DIR, "khasi_tm.db")
    added_to_khasi_tm = 0
    if os.path.exists(khasi_tm) and new_pairs:
        conn = sqlite3.connect(khasi_tm)
        cur = conn.cursor()
        for en_raw, kh_raw, src_tag, _ in new_pairs:
            en_c = clean_text(en_raw)
            kh_c = clean_text(kh_raw)
            if not is_valid_pair(en_c, kh_c, "kha"):
                continue
            en_n = norm_key(en_c)
            kh_n = norm_key(kh_c)
            if not en_n or not kh_n:
                continue
            exists = cur.execute(
                "SELECT 1 FROM pairs WHERE en_norm = ? AND kha_norm = ? LIMIT 1",
                (en_n, kh_n),
            ).fetchone()
            if not exists:
                cur.execute(
                    "INSERT INTO pairs (en, kha, en_norm, kha_norm) VALUES (?, ?, ?, ?)",
                    (en_c, kh_c, en_n, kh_n),
                )
                added_to_khasi_tm += 1
        if added_to_khasi_tm > 0:
            cur.execute("INSERT INTO pairs_fts(pairs_fts) VALUES('rebuild');")
        conn.commit()
        conn.close()

    combined = new_pairs + existing_pairs
    return combined[:max_rows], added_to_khasi_tm


def build_multilingual_tm(all_tm_rows: List[Tuple[str, str, str, str, str, str, int]]) -> int:
    os.makedirs(MULTI_PROCESSED_DIR, exist_ok=True)
    if os.path.exists(MULTI_TM_DB):
        os.remove(MULTI_TM_DB)
    conn = sqlite3.connect(MULTI_TM_DB)
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE tm_pairs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            lang TEXT NOT NULL,
            en_norm TEXT NOT NULL,
            tgt_norm TEXT NOT NULL,
            en_text TEXT NOT NULL,
            tgt_text TEXT NOT NULL,
            source TEXT NOT NULL,
            priority INTEGER NOT NULL DEFAULT 2
        )
        """
    )
    cur.executemany(
        "INSERT INTO tm_pairs (lang, en_norm, tgt_norm, en_text, tgt_text, source, priority) VALUES (?, ?, ?, ?, ?, ?, ?)",
        all_tm_rows,
    )
    cur.execute("CREATE INDEX idx_tm_en ON tm_pairs(lang, en_norm, priority)")
    cur.execute("CREATE INDEX idx_tm_tgt ON tm_pairs(lang, tgt_norm, priority)")
    conn.commit()
    total = cur.execute("SELECT COUNT(*) FROM tm_pairs").fetchone()[0]
    conn.close()
    return int(total)


def main():
    print("=" * 72)
    print("TamilVision AI - Multi-Source Dataset Acquisition (All 20 Languages)")
    print("=" * 72)

    os.makedirs(MULTI_RAW_DIR, exist_ok=True)
    os.makedirs(MULTI_PROCESSED_DIR, exist_ok=True)
    os.makedirs(os.path.dirname(REPORT_MD), exist_ok=True)
    os.makedirs(os.path.dirname(STATS_JSON), exist_ok=True)

    api = HfApi()
    print("Indexing HuggingFace dataset manifests...")
    saman_files = [
        s.rfilename for s in api.dataset_info("ai4bharat/samanantar").siblings if s.rfilename.endswith(".parquet")
    ]
    ncert_files = [
        s.rfilename
        for s in api.dataset_info("oss-codes/NCERT-Parallel-Dataset-Indic").siblings
        if s.rfilename.endswith(".parquet")
    ]

    rng = random.Random(42)
    summary_stats: Dict[str, Dict] = {}
    all_train_bidir: List[Dict] = []
    all_val_bidir: List[Dict] = []
    all_test_bidir: List[Dict] = []
    all_tm_rows: List[Tuple[str, str, str, str, str, str, int]] = []
    khasi_added = 0

    for lang in TARGET_LANGS:
        lang_dir = os.path.join(MULTI_PROCESSED_DIR, lang)
        cached_paths = [os.path.join(lang_dir, f"{s}.jsonl") for s in ("train", "val", "test")]
        if lang != "kha" and all(os.path.exists(p) and os.path.getsize(p) > 0 for p in cached_paths):
            def _load_split(p):
                out = []
                with open(p, "r", encoding="utf-8") as fh:
                    for ln in fh:
                        if ln.strip():
                            obj = json.loads(ln)
                            src_d = obj.get("source_dataset", "cached")
                            prio = 1 if ("tatoeba" in src_d or "ncert" in src_d or "bhasaflow" in src_d) else 2
                            out.append({
                                "lang": lang,
                                "en": obj["en"],
                                "tgt": obj["tgt"],
                                "en_norm": norm_key(obj["en"]),
                                "tgt_norm": norm_key(obj["tgt"]),
                                "source_dataset": src_d,
                                "priority": prio,
                            })
                return out

            train_items = _load_split(cached_paths[0])
            val_items = _load_split(cached_paths[1])
            test_items = _load_split(cached_paths[2])
            source_counts = Counter(it["source_dataset"] for it in train_items + val_items + test_items)
            n_total = len(train_items) + len(val_items) + len(test_items)
            print(f"[{lang}] loaded cached splits ({n_total:,} pairs)")
        else:
            print(f"\n[{lang}] Acquiring multiple datasets...")
            raw_records: List[Tuple[str, str, str, int]] = []

            if lang == "kha":
                raw_records, khasi_added = fetch_khasi_all(max_rows=14000)
                print(f"  [kha] gathered {len(raw_records):,} pairs (added {khasi_added} new Bhasaflow rows to khasi_tm.db)")
            else:
                raw_records.extend(fetch_opus100(lang, max_rows=7000))
                if lang in {"bn", "gu", "hi", "kn", "ml", "mr", "pa", "ta", "te"}:
                    raw_records.extend(fetch_samanantar(lang, saman_files, max_rows=7000))
                if lang in TATOEBA_MTEB_MAP:
                    raw_records.extend(fetch_mteb_tatoeba(lang, max_rows=5000))
                if lang in ST_TATOEBA_LANGS:
                    raw_records.extend(fetch_st_parallel("sentence-transformers/parallel-sentences-tatoeba", lang, max_rows=5000))
                if lang in ST_TALKS_LANGS:
                    raw_records.extend(fetch_st_parallel("sentence-transformers/parallel-sentences-talks", lang, max_rows=5000))
                if lang in NCERT_LANGS:
                    raw_records.extend(fetch_ncert(lang, ncert_files, max_rows=5000))

            # Clean & strict deduplication
            seen_keys = set()
            cleaned: List[Dict] = []
            source_counts = Counter()
            for en_raw, tgt_raw, src_name, prio in raw_records:
                en = clean_text(en_raw)
                tgt = clean_text(tgt_raw)
                if not is_valid_pair(en, tgt, lang):
                    continue
                en_n = norm_key(en)
                tgt_n = norm_key(tgt)
                if not en_n or not tgt_n:
                    continue
                key = hashlib.md5(f"{lang}|{en_n}|{tgt_n}".encode("utf-8")).hexdigest()
                if key in seen_keys:
                    continue
                seen_keys.add(key)
                cleaned.append(
                    {
                        "lang": lang,
                        "en": en,
                        "tgt": tgt,
                        "en_norm": en_n,
                        "tgt_norm": tgt_n,
                        "source_dataset": src_name,
                        "priority": prio,
                    }
                )
                source_counts[src_name] += 1

            # Separate Tatoeba / high-priority samples into TM + balanced train/val/test
            # Keep train/val/test strictly disjoint (test EXCLUDED from TM!)
            rng.shuffle(cleaned)
            n_total = len(cleaned)
            n_test = min(250, max(50, int(n_total * 0.03)))
            n_val = min(300, max(50, int(n_total * 0.04)))

            test_items = cleaned[:n_test]
            val_items = cleaned[n_test : n_test + n_val]
            train_items = cleaned[n_test + n_val :]

            os.makedirs(lang_dir, exist_ok=True)
            for split_name, items in (("train", train_items), ("val", val_items), ("test", test_items)):
                with open(os.path.join(lang_dir, f"{split_name}.jsonl"), "w", encoding="utf-8") as f:
                    for it in items:
                        f.write(
                            json.dumps(
                                {
                                    "lang": lang,
                                    "en": it["en"],
                                    "tgt": it["tgt"],
                                    "source_dataset": it["source_dataset"],
                                },
                                ensure_ascii=False,
                            )
                            + "\n"
                        )

        # Index TRAIN+VAL into multilingual TM (test strictly excluded for honest generalization benchmark!)
        for it in train_items + val_items:
            all_tm_rows.append(
                (lang, it["en_norm"], it["tgt_norm"], it["en"], it["tgt"], it["source_dataset"], it["priority"])
            )

        # Balanced sample for joint multilingual neural training (cap per language for CPU balance)
        train_cap = train_items[:6000]
        val_cap = val_items[:120]
        test_cap = test_items[:80]

        for idx, it in enumerate(train_cap):
            all_train_bidir.append({"id": f"{lang}_tr_f_{idx}", "src_lang": lang, "tgt_lang": "en", "source": it["tgt"], "target": it["en"]})
            all_train_bidir.append({"id": f"{lang}_tr_r_{idx}", "src_lang": "en", "tgt_lang": lang, "source": it["en"], "target": it["tgt"]})
        for idx, it in enumerate(val_cap):
            all_val_bidir.append({"id": f"{lang}_va_f_{idx}", "src_lang": lang, "tgt_lang": "en", "source": it["tgt"], "target": it["en"]})
            all_val_bidir.append({"id": f"{lang}_va_r_{idx}", "src_lang": "en", "tgt_lang": lang, "source": it["en"], "target": it["tgt"]})
        for idx, it in enumerate(test_cap):
            all_test_bidir.append({"id": f"{lang}_te_f_{idx}", "src_lang": lang, "tgt_lang": "en", "source": it["tgt"], "target": it["en"]})
            all_test_bidir.append({"id": f"{lang}_te_r_{idx}", "src_lang": "en", "tgt_lang": lang, "source": it["en"], "target": it["tgt"]})

        summary_stats[lang] = {
            "clean_unique_pairs": n_total,
            "train_pairs": len(train_items),
            "val_pairs": len(val_items),
            "test_pairs": len(test_items),
            "sources": dict(source_counts),
        }
        print(f"  [{lang}] clean={n_total:,} | train={len(train_items):,} | val={len(val_items)} | test={len(test_items)} | sources={dict(source_counts)}")

    rng.shuffle(all_train_bidir)
    for split_name, rows in (
        ("multilingual_train.jsonl", all_train_bidir),
        ("multilingual_val.jsonl", all_val_bidir),
        ("multilingual_test.jsonl", all_test_bidir),
    ):
        with open(os.path.join(MULTI_PROCESSED_DIR, split_name), "w", encoding="utf-8") as f:
            for r in rows:
                f.write(json.dumps(r, ensure_ascii=False) + "\n")

    print("\nBuilding unified Multilingual SQLite Translation Memory...")
    tm_count = build_multilingual_tm(all_tm_rows)
    tm_size_mb = round(os.path.getsize(MULTI_TM_DB) / (1024 * 1024), 2)

    total_clean = sum(v["clean_unique_pairs"] for v in summary_stats.values())
    payload = {
        "generated_at": datetime.now().isoformat(),
        "languages_covered": 20,
        "total_clean_unique_pairs": total_clean,
        "multilingual_tm_rows": tm_count,
        "multilingual_tm_size_mb": tm_size_mb,
        "khasi_new_bhasaflow_added_to_khasi_tm": khasi_added,
        "joint_train_bidir_rows": len(all_train_bidir),
        "joint_val_bidir_rows": len(all_val_bidir),
        "joint_test_bidir_rows": len(all_test_bidir),
        "per_language": summary_stats,
    }
    with open(STATS_JSON, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)

    lines = [
        "# Multilingual Multi-Dataset Acquisition Report (All 20 Languages)",
        "",
        f"- **Generated:** {payload['generated_at']}",
        f"- **Languages Covered:** All 20 supported languages (`en` + 19 paired languages)",
        f"- **Total Clean Deduplicated Pairs:** `{total_clean:,}`",
        f"- **Unified SQLite TM:** `{MULTI_TM_DB}` (`{tm_count:,}` rows, `{tm_size_mb} MB`)",
        f"- **Joint Bidirectional Training Rows:** `{len(all_train_bidir):,}` train / `{len(all_val_bidir):,}` val / `{len(all_test_bidir):,}` test",
        f"- **New Khasi Bhasaflow Rows Added to `khasi_tm.db`:** `{khasi_added}`",
        "",
        "## Per-Language Multi-Dataset Breakdown",
        "",
        "| Language | Clean Pairs | Train | Val | Test | Datasets Combined |",
        "| :--- | ---: | ---: | ---: | ---: | :--- |",
    ]
    for lang in TARGET_LANGS:
        st = summary_stats[lang]
        srcs = ", ".join(f"{k} ({v:,})" for k, v in st["sources"].items())
        lines.append(
            f"| `{lang}` | {st['clean_unique_pairs']:,} | {st['train_pairs']:,} | {st['val_pairs']} | {st['test_pairs']} | {srcs} |"
        )

    with open(REPORT_MD, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")

    print("\n" + "=" * 72)
    print(f"Acquisition complete! Total clean pairs: {total_clean:,} | TM: {tm_count:,} rows ({tm_size_mb} MB)")
    print(f"Report written to {REPORT_MD}")


if __name__ == "__main__":
    main()
