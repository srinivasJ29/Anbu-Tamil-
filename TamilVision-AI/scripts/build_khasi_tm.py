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

    seen = set()
    rows = []
    for fpath in files:
        if not os.path.exists(fpath):
            continue
        table = pq.read_table(fpath, columns=["en", "kha"])
        en_col = table["en"].to_pylist()
        kha_col = table["kha"].to_pylist()
        for en_raw, kha_raw in zip(en_col, kha_col):
            if en_raw is None or kha_raw is None:
                continue
            en = norm_display(en_raw)
            kha = norm_display(kha_raw)
            if not en or not kha or en.lower() == kha.lower():
                continue
            if NOISE_RE.search(en) or NOISE_RE.search(kha):
                continue
            ek = norm_key(en)
            kk = norm_key(kha)
            if not ek or not kk:
                continue
            pair_key = (ek, kk)
            if pair_key in seen:
                continue
            seen.add(pair_key)
            rows.append((en, kha, ek, kk))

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
