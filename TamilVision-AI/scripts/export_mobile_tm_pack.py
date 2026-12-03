"""
TamilVision AI - Mobile Offline Bundle Exporter
Exports a compact, clean, high-frequency multilingual & Khasi Translation Memory JSON
pack (`public/data/mobile_tm_pack.json`) directly from our verified datasets on D:
so the Android APK translates reliably even when standalone or offline.
"""

from datetime import datetime
import json
import os
import re
import sqlite3
import unicodedata

KHASI_DB = r"D:\TamilVision-AI-Data\khasi\processed\khasi_tm.db"
MULTI_DB = r"D:\TamilVision-AI-Data\multilingual\processed\multilingual_tm.db"
OUT_JSON = os.path.join(
    os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),
    "mozhi-ai-main",
    "frontend",
    "public",
    "data",
    "mobile_tm_pack.json",
)

BAD_RE = re.compile(r'("""|\'\'|""|%\d|%\w|https?://|<[^>]+>|\{|\}|\[|\])')


def clean_str(s: str) -> str:
    return re.sub(r"\s+", " ", unicodedata.normalize("NFC", str(s or ""))).strip()


def norm_key(s: str) -> str:
    s = clean_str(s).lower()
    s = re.sub(r"[\"'`.,!?;:()\[\]{}<>/\\|@#$%^&*_+=~-]+", " ", s)
    return re.sub(r"\s+", " ", s).strip()


def is_clean(a: str, b: str) -> bool:
    if not a or not b or len(a) > 95 or len(b) > 95:
        return False
    if BAD_RE.search(a) or BAD_RE.search(b):
        return False
    if a.count('"') % 2 != 0 or b.count('"') % 2 != 0:
        return False
    if a.lower() == b.lower():
        return False
    return True


def main():
    os.makedirs(os.path.dirname(OUT_JSON), exist_ok=True)
    khasi_pairs = []
    seen_kh = set()

    if os.path.exists(KHASI_DB):
        conn = sqlite3.connect(KHASI_DB)
        # Prioritize short, clean conversational/daily pairs (length 4..72 chars)
        rows = conn.execute(
            """
            SELECT en, kha, en_norm, kha_norm
            FROM pairs
            WHERE length(en) BETWEEN 4 AND 72 AND length(kha) BETWEEN 4 AND 80
            ORDER BY length(en) ASC
            LIMIT 25000
            """
        ).fetchall()
        conn.close()
        for en, kha, en_n, kha_n in rows:
            en_c = clean_str(en)
            kh_c = clean_str(kha)
            if not is_clean(en_c, kh_c):
                continue
            k = (en_n, kha_n)
            if k in seen_kh:
                continue
            seen_kh.add(k)
            khasi_pairs.append([en_c, kh_c])
            if len(khasi_pairs) >= 5000:
                break

    multi_pairs = {}
    if os.path.exists(MULTI_DB):
        conn = sqlite3.connect(MULTI_DB)
        langs = [r[0] for r in conn.execute("SELECT DISTINCT lang FROM tm_pairs").fetchall()]
        for lang in langs:
            if lang == "kha":
                continue
            rows = conn.execute(
                """
                SELECT en_text, tgt_text, en_norm, tgt_norm
                FROM tm_pairs
                WHERE lang = ? AND length(en_text) BETWEEN 3 AND 68 AND length(tgt_text) BETWEEN 1 AND 85
                ORDER BY priority ASC, length(en_text) ASC
                LIMIT 1200
                """,
                (lang,),
            ).fetchall()
            bucket = []
            seen_l = set()
            for en_t, tgt_t, en_n, tgt_n in rows:
                e_c = clean_str(en_t)
                t_c = clean_str(tgt_t)
                if not is_clean(e_c, t_c):
                    continue
                if (en_n, tgt_n) in seen_l:
                    continue
                seen_l.add((en_n, tgt_n))
                bucket.append([e_c, t_c])
                if len(bucket) >= 220:
                    break
            multi_pairs[lang] = bucket
        conn.close()

    payload = {
        "generated_at": datetime.now().isoformat(),
        "khasi_count": len(khasi_pairs),
        "languages_count": len(multi_pairs) + 1,
        "khasi": khasi_pairs,
        "multilingual": multi_pairs,
    }
    with open(OUT_JSON, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, separators=(",", ":"))

    kb = round(os.path.getsize(OUT_JSON) / 1024, 1)
    print(f"Exported mobile TM pack -> {OUT_JSON} ({kb} KB | khasi={len(khasi_pairs)} | langs={len(multi_pairs)})")


if __name__ == "__main__":
    main()
