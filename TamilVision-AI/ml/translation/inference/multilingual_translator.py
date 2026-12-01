"""
TamilVision AI - Joint 20-Language Hybrid Translation Inference Engine
Combines:
  1. Indexed Multilingual SQLite Translation Memory (multilingual_tm.db) across
     OPUS-100, AI4Bharat Samanantar, Tatoeba, NCERT, TED Talks, and Bhasaflow Khasi.
  2. Trained Joint 20-Language SentencePiece + TamilSeq2SeqTransformer checkpoint
     (best_multilingual_seq2seq.pt) for offline neural translation across all 20 languages.
  3. Thread-safe OrderedDict LRU cache (2048 entries) for sub-millisecond repeated hits.
"""

from collections import OrderedDict
import os
import re
import sqlite3
import sys
import threading
import time
import unicodedata
from typing import Dict, Optional, Tuple

import sentencepiece as spm
import torch

current_dir = os.path.dirname(os.path.abspath(__file__))
ml_dir = os.path.dirname(os.path.dirname(current_dir))
if ml_dir not in sys.path:
    sys.path.insert(0, ml_dir)

from ml.translation.models.seq2seq_transformer import TamilSeq2SeqTransformer

DEFAULT_MULTI_TM_DB = r"D:\TamilVision-AI-Data\multilingual\processed\multilingual_tm.db"
DEFAULT_MULTI_MODEL_DIR = r"D:\TamilVision-AI-Data\models\multilingual_seq2seq"
_PUNCT_RE = re.compile(r"[\"'`.,!?;:()\[\]{}<>/\\|@#$%^&*_+=~-]+")
_WS_RE = re.compile(r"\s+")


def _norm_key(text: str) -> str:
    s = unicodedata.normalize("NFC", text).lower().strip()
    s = _PUNCT_RE.sub(" ", s)
    return _WS_RE.sub(" ", s).strip()


class MultilingualTranslator:
    """Thread-safe 20-language TM + trained Seq2Seq Transformer translator."""

    def __init__(
        self,
        model_dir: Optional[str] = None,
        tm_db_path: Optional[str] = None,
        device: str = "cpu",
    ):
        self.model_dir = model_dir or os.environ.get("MULTILINGUAL_MODEL_DIR", DEFAULT_MULTI_MODEL_DIR)
        self.tm_db_path = tm_db_path or os.environ.get("MULTILINGUAL_TM_DB", DEFAULT_MULTI_TM_DB)
        self.device = torch.device(device)
        self._model: Optional[TamilSeq2SeqTransformer] = None
        self._sp: Optional[spm.SentencePieceProcessor] = None
        self._lock = threading.Lock()
        self._local = threading.local()
        self._cache: "OrderedDict[Tuple[str, str, str], Dict]" = OrderedDict()
        self._cache_max = 2048

    def _tm_available(self) -> bool:
        return bool(self.tm_db_path and os.path.exists(self.tm_db_path))

    def _get_tm_conn(self) -> Optional[sqlite3.Connection]:
        if not self._tm_available():
            return None
        conn = getattr(self._local, "tm_conn", None)
        if conn is not None:
            return conn
        try:
            conn = sqlite3.connect(f"file:{self.tm_db_path}?mode=ro", uri=True, timeout=2.0)
        except sqlite3.Error:
            conn = sqlite3.connect(self.tm_db_path, timeout=2.0)
        try:
            conn.execute("PRAGMA mmap_size=67108864;")
            conn.execute("PRAGMA cache_size=-16000;")
            conn.execute("PRAGMA temp_store=MEMORY;")
        except sqlite3.Error:
            pass
        self._local.tm_conn = conn
        return conn

    def _ensure_neural(self) -> bool:
        if self._model is not None and self._sp is not None:
            return True
        with self._lock:
            if self._model is not None and self._sp is not None:
                return True
            ckpt_path = os.path.join(self.model_dir, "best_multilingual_seq2seq.pt")
            spm_path = os.path.join(self.model_dir, "multilingual_spm.model")
            if not (os.path.exists(ckpt_path) and os.path.exists(spm_path)):
                return False
            sp = spm.SentencePieceProcessor()
            sp.load(spm_path)
            ckpt = torch.load(ckpt_path, map_location=self.device, weights_only=True)
            cfg = ckpt["model_config"]
            model = TamilSeq2SeqTransformer(
                src_vocab_size=cfg["src_vocab_size"],
                tgt_vocab_size=cfg["tgt_vocab_size"],
                d_model=cfg["d_model"],
                nhead=cfg["nhead"],
                num_encoder_layers=cfg["num_encoder_layers"],
                num_decoder_layers=cfg["num_decoder_layers"],
                dim_feedforward=cfg["dim_feedforward"],
                dropout=0.0,
                pad_idx=sp.pad_id(),
            ).to(self.device)
            model.load_state_dict(ckpt["model_state_dict"])
            model.eval()
            self._sp = sp
            self._model = model
            return True

    def is_ready(self) -> bool:
        ckpt_path = os.path.join(self.model_dir, "best_multilingual_seq2seq.pt")
        return self._tm_available() or os.path.exists(ckpt_path)

    def _query_tm_pair(
        self, text: str, src_lang: str, tgt_lang: str, max_priority: int = 2
    ) -> Optional[Tuple[str, str]]:
        conn = self._get_tm_conn()
        if conn is None:
            return None
        key = _norm_key(text)
        if not key:
            return None
        cur = conn.cursor()
        if src_lang == "en" and tgt_lang != "en":
            row = cur.execute(
                "SELECT tgt_text, source FROM tm_pairs WHERE lang = ? AND en_norm = ? AND priority <= ? ORDER BY priority ASC, id ASC LIMIT 1",
                (tgt_lang, key, max_priority),
            ).fetchone()
            return (row[0], row[1]) if row else None
        if tgt_lang == "en" and src_lang != "en":
            row = cur.execute(
                "SELECT en_text, source FROM tm_pairs WHERE lang = ? AND tgt_norm = ? AND priority <= ? ORDER BY priority ASC, id ASC LIMIT 1",
                (src_lang, key, max_priority),
            ).fetchone()
            return (row[0], row[1]) if row else None
        return None

    def lookup_tm(
        self, text: str, source_lang: str, target_lang: str, high_precision_only: bool = True
    ) -> Optional[Tuple[str, str]]:
        if not text.strip() or source_lang == target_lang:
            return None
        max_prio = 1 if high_precision_only else 2
        if source_lang == "en" or target_lang == "en":
            return self._query_tm_pair(text, source_lang, target_lang, max_priority=max_prio)
        # Direct two-hop exact TM lookup for non-English -> non-English
        hop1 = self._query_tm_pair(text, source_lang, "en", max_priority=max_prio)
        if not hop1:
            return None
        hop2 = self._query_tm_pair(hop1[0], "en", target_lang, max_priority=max_prio)
        if not hop2:
            return None
        return (hop2[0], f"{hop1[1]}+{hop2[1]}")

    @torch.no_grad()
    def _neural_one_hop(self, text: str, tgt_lang: str, max_length: int = 44) -> str:
        assert self._model is not None and self._sp is not None
        tagged = f"<2{tgt_lang}> {unicodedata.normalize('NFC', text.strip())}"
        ids = [self._sp.bos_id()] + self._sp.encode(tagged, out_type=int)[: max_length - 2] + [self._sp.eos_id()]
        src_tensor = torch.tensor([ids], dtype=torch.long, device=self.device)
        out_ids = self._model.greedy_decode(
            src_tensor,
            max_len=max_length,
            bos_idx=self._sp.bos_id(),
            eos_idx=self._sp.eos_id(),
        )[0].tolist()
        cleaned = [tid for tid in out_ids if tid not in (self._sp.pad_id(), self._sp.bos_id(), self._sp.eos_id())]
        return self._sp.decode(cleaned).strip()

    def translate(
        self,
        text: str,
        source_lang: str,
        target_lang: str,
        max_length: int = 44,
        use_tm: bool = True,
    ) -> Dict:
        t0 = time.perf_counter()
        raw = (text or "").strip()
        if not raw or source_lang == target_lang:
            return {
                "translated_text": raw,
                "engine": "passthrough",
                "latency_ms": round((time.perf_counter() - t0) * 1000, 2),
                "cached": False,
            }

        cache_key = (source_lang, target_lang, raw)
        with self._lock:
            cached = self._cache.get(cache_key)
            if cached is not None:
                self._cache.move_to_end(cache_key)
                return {**cached, "cached": True, "latency_ms": round((time.perf_counter() - t0) * 1000, 2)}

        translated = ""
        engine = "multilingual_seq2seq"
        if use_tm:
            tm_hit = self.lookup_tm(raw, source_lang, target_lang, high_precision_only=False)
            if tm_hit:
                translated, src_tag = tm_hit
                engine = f"multilingual_tm:{src_tag}"

        if not translated:
            if not self._ensure_neural():
                raise RuntimeError("Multilingual Seq2Seq checkpoint not found.")
            if source_lang == "en" or target_lang == "en":
                translated = self._neural_one_hop(raw, target_lang, max_length=max_length)
            else:
                en_mid = self._neural_one_hop(raw, "en", max_length=max_length)
                translated = self._neural_one_hop(en_mid, target_lang, max_length=max_length)

        result = {
            "translated_text": translated or raw,
            "engine": engine,
            "latency_ms": round((time.perf_counter() - t0) * 1000, 2),
            "cached": False,
        }
        with self._lock:
            self._cache[cache_key] = result
            if len(self._cache) > self._cache_max:
                self._cache.popitem(last=False)
        return result
