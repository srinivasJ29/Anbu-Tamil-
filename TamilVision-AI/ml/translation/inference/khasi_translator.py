"""
TamilVision AI - Isolated Khasi <-> English Hybrid Translation Inference Engine
Combines:
  1. Indexed SQLite+FTS5 Translation Memory (~540k clean Khasi-English pairs)
     for deterministic exact & high-similarity phrase/sentence retrieval.
  2. Trained bidirectional Seq2Seq Transformer (best_khasi_seq2seq.pt)
     for novel/unseen input synthesis.
Completely isolated from Tamil-English checkpoints and runtime.
"""

import difflib
import os
import re
import sqlite3
import sys
import unicodedata
from typing import Optional

import torch

current_dir = os.path.dirname(os.path.abspath(__file__))
ml_dir = os.path.dirname(os.path.dirname(current_dir))
if ml_dir not in sys.path:
    sys.path.insert(0, ml_dir)

from ml.translation.models.seq2seq_transformer import TamilSeq2SeqTransformer
from ml.translation.preprocessing.khasi_tokenizer import KhasiSubwordTokenizer

DEFAULT_TM_DB = r"D:\TamilVision-AI-Data\khasi\processed\khasi_tm.db"


def _norm_key(s: str) -> str:
    s = unicodedata.normalize("NFC", s).lower().strip()
    s = re.sub(r"[^\w\s\u00C0-\u024F]", " ", s)
    return re.sub(r"\s+", " ", s).strip()


def _ascii_fold(s: str) -> str:
    return "".join(
        ch for ch in unicodedata.normalize("NFKD", s) if not unicodedata.combining(ch)
    )


class KhasiBidirectionalTranslator:
    """
    Bidirectional Khasi <-> English inference engine combining corpus-backed
    Translation Memory retrieval with the trained Seq2Seq Transformer.
    """

    def __init__(
        self,
        model_path: str,
        tokenizer_path: str,
        tm_db_path: Optional[str] = None,
        device: str = "cpu",
    ):
        self.device = torch.device(device)
        self.tokenizer = KhasiSubwordTokenizer.load(tokenizer_path)
        self.tm_db_path = tm_db_path or (DEFAULT_TM_DB if os.path.exists(DEFAULT_TM_DB) else None)

        ckpt = torch.load(model_path, map_location=self.device, weights_only=False)
        cfg = ckpt.get("model_config", {}) if isinstance(ckpt, dict) else {}

        self.model = TamilSeq2SeqTransformer(
            src_vocab_size=cfg.get("src_vocab_size", len(self.tokenizer)),
            tgt_vocab_size=cfg.get("tgt_vocab_size", len(self.tokenizer)),
            d_model=cfg.get("d_model", 256),
            nhead=cfg.get("nhead", 4),
            num_encoder_layers=cfg.get("num_encoder_layers", 3),
            num_decoder_layers=cfg.get("num_decoder_layers", 3),
            dim_feedforward=cfg.get("dim_feedforward", 512),
            dropout=cfg.get("dropout", 0.1),
            pad_idx=self.tokenizer.pad_id,
        )

        state = ckpt["model_state_dict"] if isinstance(ckpt, dict) and "model_state_dict" in ckpt else ckpt
        self.model.load_state_dict(state)
        self.model.to(self.device)
        self.model.eval()

    def _lookup_tm(self, text: str, direction: str, min_sim: float = 0.72) -> Optional[str]:
        if not self.tm_db_path or not os.path.exists(self.tm_db_path):
            return None
        key = _norm_key(text)
        if not key:
            return None

        src_col = "kha_norm" if direction == "kha->en" else "en_norm"
        tgt_col = "en" if direction == "kha->en" else "kha"
        src_raw_col = "kha" if direction == "kha->en" else "en"

        conn = sqlite3.connect(self.tm_db_path)
        try:
            cur = conn.cursor()
            # Tier 1: Exact normalized match
            row = cur.execute(
                f"SELECT {tgt_col} FROM pairs WHERE {src_col} = ? LIMIT 1",
                (key,),
            ).fetchone()
            if row:
                return row[0]

            # Tier 2: FTS5 BM25-ranked candidate retrieval + SequenceMatcher & token Jaccard
            tokens = [t for t in key.split() if len(t) >= 2][:8]
            if not tokens:
                return None
            fts_query = " OR ".join(f'"{t}"' for t in tokens)
            fts_col = "kha" if direction == "kha->en" else "en"
            candidates = cur.execute(
                f"SELECT p.{src_raw_col}, p.{tgt_col} FROM pairs_fts f "
                f"JOIN pairs p ON p.id = f.rowid "
                f"WHERE pairs_fts MATCH ? "
                f"ORDER BY bm25(pairs_fts) LIMIT 40",
                (f"{fts_col}:({fts_query})",),
            ).fetchall()

            key_fold = _ascii_fold(key)
            key_tokens = set(key_fold.split())
            best_score = 0.0
            best_tgt = None
            for cand_src, cand_tgt in candidates:
                cand_key = _ascii_fold(_norm_key(cand_src))
                cand_tokens = set(cand_key.split())
                if not key_tokens or not cand_tokens:
                    continue
                jaccard = len(key_tokens & cand_tokens) / len(key_tokens | cand_tokens)
                seq_sim = difflib.SequenceMatcher(None, key_fold, cand_key).ratio()
                if jaccard < 0.55 or seq_sim < 0.76:
                    continue
                combined = 0.5 * seq_sim + 0.5 * jaccard
                if combined > best_score:
                    best_score = combined
                    best_tgt = cand_tgt
            if best_score >= min_sim and best_tgt:
                return best_tgt
        except Exception:
            return None
        finally:
            conn.close()
        return None

    def _neural_translate(self, text: str, direction: str, max_length: int = 48) -> str:
        prefix = "<2en>" if direction == "kha->en" else "<2kha>"
        prompt = f"{prefix} {text.strip()}"
        src_ids = self.tokenizer.encode(prompt, add_special_tokens=True)[:64]
        src_tensor = torch.tensor([src_ids], dtype=torch.long, device=self.device)

        with torch.no_grad():
            out_ids = self.model.greedy_decode(
                src=src_tensor,
                max_len=max_length,
                bos_idx=self.tokenizer.bos_id,
                eos_idx=self.tokenizer.eos_id,
            )

        return self.tokenizer.decode(out_ids[0].tolist(), remove_special_tokens=True)

    def translate(self, text: str, direction: str = "kha->en", max_length: int = 48, use_tm: bool = True) -> str:
        if not text or not text.strip():
            return ""
        clean = text.strip()

        # Whole-input TM lookup
        if use_tm:
            hit = self._lookup_tm(clean, direction)
            if hit:
                return hit

        # Sentence-by-sentence hybrid translation for multi-sentence inputs
        sentences = [s.strip() for s in re.split(r"(?<=[.!?])\s+", clean) if s.strip()]
        if len(sentences) > 1:
            translated_parts = []
            for sent in sentences:
                hit = self._lookup_tm(sent, direction) if use_tm else None
                translated_parts.append(hit if hit else self._neural_translate(sent, direction, max_length))
            return " ".join(translated_parts)

        return self._neural_translate(clean, direction, max_length)
