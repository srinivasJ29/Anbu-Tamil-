"""
TamilVision AI - Khasi-English Translation Memory (SQLite + FTS5) Builder
Indexes ~540k clean parallel Khasi-English pairs from analyzed HuggingFace corpora
into D:\\TamilVision-AI-Data\\khasi\\processed\\khasi_tm.db for fast, deterministic
exact and fuzzy retrieval alongside the trained Seq2Seq model.
"""

import os
import re
import sqlite3
import time
import unicodedata

import pyarrow.parquet as pq

RAW_DIR = r"D:\TamilVision-AI-Data\khasi\raw"
DB_PATH = r"D:\TamilVision-AI-Data\khasi\processed\khasi_tm.db"

NOISE_RE = re.compile(r"(%\d|%\w|https?://|<[^>]+>|\{|\}|\[|\])")


def norm_display(s: str) -> str:
    return re.sub(r"\s+", " ", unicodedata.normalize("NFC", str(s))).strip()


def norm_key(s: str) -> str:
    s = norm_display(s).lower()
    s = re.sub(r"[^\w\s\u00C0-\u024F]", " ", s)
    return re.sub(r"\s+", " ", s).strip()


def main():
    t0 = time.perf_counter()
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    if os.path.exists(DB_PATH):
        os.remove(DB_PATH)

    files = [
        os.path.join(RAW_DIR, "user10383_large_test.parquet"),
        os.path.join(RAW_DIR, "user10383_small_train.parquet"),
        os.path.join(RAW_DIR, "user10383_small_test.parquet"),
    ]

    rows = []
    seen = set()

    def _add_pair(en_raw, kha_raw):
        if en_raw is None or kha_raw is None:
            return
        en = norm_display(en_raw)
        kha = norm_display(kha_raw)
        if not en or not kha or en.lower() == kha.lower():
            return
        if NOISE_RE.search(en) or NOISE_RE.search(kha):
            return
        ek = norm_key(en)
        kk = norm_key(kha)
        if not ek or not kk:
            return
        pair_key = (ek, kk)
        if pair_key in seen:
            return
        seen.add(pair_key)
        rows.append((en, kha, ek, kk))

    for fpath in files:
        if not os.path.exists(fpath):
            continue
        table = pq.read_table(fpath, columns=["en", "kha"])
        for en_raw, kha_raw in zip(table["en"].to_pylist(), table["kha"].to_pylist()):
            _add_pair(en_raw, kha_raw)

    import csv
    for csv_name in ("bhasaflow_corpus_v1.csv", "bhasaflow_sample_v1.csv"):
        cpath = os.path.join(RAW_DIR, csv_name)
        if not os.path.exists(cpath):
            continue
        with open(cpath, "r", encoding="utf-8", errors="ignore") as f:
            for rec in csv.DictReader(f):
                _add_pair(rec.get("english_text"), rec.get("khasi_text"))

    print(f"Collected {len(rows):,} clean unique Khasi-English pairs in {time.perf_counter() - t0:.1f}s")

    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("PRAGMA journal_mode=OFF;")
    cur.execute("PRAGMA synchronous=OFF;")
    cur.execute(
        """
        CREATE TABLE pairs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            en TEXT NOT NULL,
            kha TEXT NOT NULL,
            en_norm TEXT NOT NULL,
            kha_norm TEXT NOT NULL
        );
        """
    )
    cur.executemany(
        "INSERT INTO pairs (en, kha, en_norm, kha_norm) VALUES (?, ?, ?, ?)",
        rows,
    )
    cur.execute("CREATE INDEX idx_en_norm ON pairs(en_norm);")
    cur.execute("CREATE INDEX idx_kha_norm ON pairs(kha_norm);")
    cur.execute("CREATE VIRTUAL TABLE pairs_fts USING fts5(en, kha, content='pairs', content_rowid='id');")
    cur.execute("INSERT INTO pairs_fts(pairs_fts) VALUES('rebuild');")
    conn.commit()
    conn.close()

    size_mb = os.path.getsize(DB_PATH) / (1024 * 1024)
    print(f"Built SQLite+FTS5 Translation Memory -> {DB_PATH} ({size_mb:.2f} MB) in {time.perf_counter() - t0:.1f}s")


if __name__ == "__main__":
    main()
