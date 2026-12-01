"""
TamilVision AI - Isolated Khasi <-> English Hybrid Translation Inference Engine
Combines:
  0. Verified Core Khasi Conversational Pairs (exact normalized match)
  1. Indexed SQLite+FTS5 Translation Memory (~524k clean Khasi-English pairs)
     for deterministic exact normalized match (<1ms).
  2. Fine-tuned NLLB-600M Khasi CTranslate2 model (loaded in INT8 on
     D:\\TamilVision-AI-Data\\models\\khasi_nllb_ct2) for high-accuracy batched
     neural translation on all unseen sentences.
  3. Compact bidirectional Seq2Seq Transformer (best_khasi_seq2seq.pt) + strict
     FTS5 fuzzy TM fallback when Drive D NLLB weights are absent.
Includes an LRU translation cache for sub-millisecond repeated lookups.
"""

from collections import OrderedDict
import difflib
import os
import re
import sqlite3
import sys
import threading
import unicodedata
from typing import Dict, List, Optional, Tuple

import torch

current_dir = os.path.dirname(os.path.abspath(__file__))
ml_dir = os.path.dirname(os.path.dirname(current_dir))
if ml_dir not in sys.path:
    sys.path.insert(0, ml_dir)

from ml.translation.models.seq2seq_transformer import TamilSeq2SeqTransformer
from ml.translation.preprocessing.khasi_tokenizer import KhasiSubwordTokenizer

DEFAULT_TM_DB = r"D:\TamilVision-AI-Data\khasi\processed\khasi_tm.db"
DEFAULT_KHASI_NLLB_DIR = r"D:\TamilVision-AI-Data\models\khasi_nllb_ct2"

_CORE_KHA_TO_EN: Dict[str, str] = {
    "kumno phi long": "How are you?",
    "phi long kumno": "How are you?",
    "phi long kumno mynta": "How are you today?",
    "shano phi leit": "Where are you going?",
    "phi leit shano": "Where are you going?",
    "nga long bha": "I am fine.",
    "nga sngew bha": "I feel good.",
    "nga kwah ban bam ja": "I want to eat.",
    "kaei ka kyrteng jong phi": "What is your name?",
    "kyrteng jong phi dei uei": "What is your name?",
    "ka kyrteng jong nga ka dei": "My name is",
    "khublei": "Thank you.",
    "khublei shibun": "Thank you very much.",
    "sngewbha ai um ia nga": "Please give me water.",
    "ai um ia nga": "Give me water.",
    "phi lah ban iarap ia nga": "Can you help me?",
    "nga ieit ia ka ri jong nga": "I love my country.",
    "nga leit sha iing": "I am going home.",
    "nga leit sha skul": "I am going to school.",
    "phi tip": "Do you know?",
    "ngam tip": "I do not know.",
    "hooid": "Yes.",
    "em": "No.",
    "wan shane": "Come here.",
    "shong hangne": "Sit here.",
}

_CORE_EN_TO_KHA: Dict[str, str] = {
    "how are you": "Kumno phi long?",
    "how are you doing": "Phi long kumno?",
    "how are you today": "Phi long kumno mynta ka sngi?",
    "where are you going": "Shano phi leit?",
    "hello": "Khublei!",
    "hello how are you": "Khublei, kumno phi long?",
    "i am fine": "Nga long bha.",
    "i want to eat": "Nga kwah ban bam ja.",
    "i want to eat food": "Nga kwah ban bam jingbam.",
    "what is your name": "Kaei ka kyrteng jong phi?",
    "thank you": "Khublei.",
    "thank you very much": "Khublei shibun.",
    "please give me water": "Sngewbha ai um ïa nga.",
    "give me water": "Ai um ïa nga.",
    "can you help me": "Phi lah ban ïarap ïa nga?",
    "i love my country": "Nga ieit ïa ka ri jong nga.",
    "i am going home": "Nga leit sha ïing.",
    "i am going to school": "Nga leit sha skul.",
    "good morning": "Khublei step ba bha.",
    "good night": "Miet ba suk.",
    "do you know": "Phi tip?",
    "i do not know": "Ngam tip.",
    "yes": "Hooid.",
    "no": "Em.",
    "come here": "Wan shane.",
    "welcome": "Pdiang sngewbha.",
}


def _is_clean_tm_result(candidate: str) -> bool:
    if not candidate or not candidate.strip():
        return False
    if '"""' in candidate or "''" in candidate or '""' in candidate:
        return False
    if re.search(r"%\d|%\w|https?://|<[^>]+>", candidate):
        return False
    # Reject unbalanced single or double CSV quote garbage
    if candidate.count('"') % 2 != 0:
        return False
    return True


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
    High-accuracy bidirectional Khasi <-> English engine with LRU caching,
    core conversational lookup, 524k-pair exact TM, and NLLB-600M Khasi CT2 INT8.
    """

    def __init__(
        self,
        model_path: str,
        tokenizer_path: str,
        tm_db_path: Optional[str] = None,
        nllb_dir: Optional[str] = None,
        device: str = "cpu",
    ):
        self.device = torch.device(device)
        self.tokenizer = KhasiSubwordTokenizer.load(tokenizer_path)
        self.tm_db_path = tm_db_path or (DEFAULT_TM_DB if os.path.exists(DEFAULT_TM_DB) else None)
        self.nllb_dir = nllb_dir or os.environ.get("KHASI_NLLB_CT2_DIR", DEFAULT_KHASI_NLLB_DIR)
        self._ct2_translator = None
        self._ct2_sp = None
        self._ct2_lock = threading.Lock()
        self._local = threading.local()
        self._cache: "OrderedDict[Tuple[str, str], str]" = OrderedDict()
        self._cache_lock = threading.Lock()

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

    def _ensure_khasi_nllb(self) -> bool:
        if self._ct2_translator is not None and self._ct2_sp is not None:
            return True
        with self._ct2_lock:
            if self._ct2_translator is not None and self._ct2_sp is not None:
                return True
            if not self.nllb_dir:
                return False
            model_bin = os.path.join(self.nllb_dir, "model.bin")
            spm_path = os.path.join(self.nllb_dir, "sentencepiece.bpe.model")
            if not (os.path.exists(model_bin) and os.path.getsize(model_bin) > 100 * 1024 * 1024 and os.path.exists(spm_path)):
                return False
            try:
                import ctranslate2
                import sentencepiece as spm

                sp = spm.SentencePieceProcessor()
                sp.load(spm_path)
                translator = ctranslate2.Translator(
                    self.nllb_dir,
                    device="cpu",
                    compute_type="int8",
                    inter_threads=1,
                    intra_threads=4,
                )
                self._ct2_sp = sp
                self._ct2_translator = translator
                return True
            except Exception:
                return False

    def _nllb_translate_batch(self, texts: List[str], direction: str) -> Optional[List[str]]:
        if not self._ensure_khasi_nllb():
            return None
        src_tag = "vie_Latn" if direction == "kha->en" else "eng_Latn"
        tgt_tag = "eng_Latn" if direction == "kha->en" else "vie_Latn"
        batch_tokens = [[src_tag] + self._ct2_sp.encode(t.strip(), out_type=str) + ["</s>"] for t in texts]
        results = self._ct2_translator.translate_batch(
            batch_tokens,
            target_prefix=[[tgt_tag]] * len(batch_tokens),
            beam_size=4,
            length_penalty=1.15,
            max_decoding_length=192,
            no_repeat_ngram_size=3,
            repetition_penalty=1.15,
        )
        outputs: List[str] = []
        for res in results:
            hyp = res.hypotheses[0]
            if hyp and hyp[0] == tgt_tag:
                hyp = hyp[1:]
            outputs.append(self._ct2_sp.decode(hyp).strip())
        return outputs

    def _get_tm_conn(self) -> Optional[sqlite3.Connection]:
        if not self.tm_db_path or not os.path.exists(self.tm_db_path):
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

    def _lookup_tm(self, text: str, direction: str, allow_fuzzy: bool = True, min_sim: float = 0.78) -> Optional[str]:
        key = _ascii_fold(_norm_key(text))
        if not key:
            return None

        core_map = _CORE_KHA_TO_EN if direction == "kha->en" else _CORE_EN_TO_KHA
        if key in core_map:
            return core_map[key]

        conn = self._get_tm_conn()
        if conn is None:
            return None

        raw_key = _norm_key(text)
        src_col = "kha_norm" if direction == "kha->en" else "en_norm"
        tgt_col = "en" if direction == "kha->en" else "kha"
        src_raw_col = "kha" if direction == "kha->en" else "en"

        try:
            cur = conn.cursor()
            rows = cur.execute(
                f"SELECT {tgt_col} FROM pairs WHERE {src_col} = ? LIMIT 8",
                (raw_key,),
            ).fetchall()
            for r in rows:
                if _is_clean_tm_result(r[0]):
                    return r[0]

            if not allow_fuzzy:
                return None

            tokens = [t for t in raw_key.split() if len(t) >= 2][:8]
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

            key_tokens = set(key.split())
            best_score = 0.0
            best_tgt = None
            for cand_src, cand_tgt in candidates:
                cand_key = _ascii_fold(_norm_key(cand_src))
                cand_tokens = set(cand_key.split())
                if not key_tokens or not cand_tokens:
                    continue
                jaccard = len(key_tokens & cand_tokens) / len(key_tokens | cand_tokens)
                seq_sim = difflib.SequenceMatcher(None, key, cand_key).ratio()
                if jaccard < 0.72 or seq_sim < 0.84:
                    continue
                combined = 0.5 * seq_sim + 0.5 * jaccard
                if combined > best_score:
                    best_score = combined
                    best_tgt = cand_tgt
            if best_score >= min_sim and best_tgt:
                return best_tgt
        except Exception:
            return None
        return None

    def _seq2seq_translate(self, text: str, direction: str, max_length: int = 40) -> str:
        prefix = "<2en>" if direction == "kha->en" else "<2kha>"
        prompt = f"{prefix} {text.strip()}"
        src_ids = self.tokenizer.encode(prompt, add_special_tokens=True)[:64]
        src_tensor = torch.tensor([src_ids], dtype=torch.long, device=self.device)

        generated: List[int] = [self.tokenizer.bos_id]
        eos_id = self.tokenizer.eos_id
        seen_bigrams = set()

        with torch.no_grad():
            for _ in range(max_length):
                tgt_tensor = torch.tensor([generated], dtype=torch.long, device=self.device)
                logits = self.model(src_tensor, tgt_tensor)[:, -1, :].squeeze(0)

                for prev_tok in set(generated[1:]):
                    if logits[prev_tok] > 0:
                        logits[prev_tok] /= 1.35
                    else:
                        logits[prev_tok] *= 1.35

                if len(generated) >= 2:
                    last_tok = generated[-1]
                    for prev, nxt in seen_bigrams:
                        if prev == last_tok:
                            logits[nxt] = float("-inf")

                next_tok = int(torch.argmax(logits).item())
                if len(generated) >= 2:
                    seen_bigrams.add((generated[-1], next_tok))
                generated.append(next_tok)
                if next_tok == eos_id:
                    break

        return self.tokenizer.decode(generated, remove_special_tokens=True)

    def translate(self, text: str, direction: str = "kha->en", max_length: int = 40, use_tm: bool = True) -> str:
        if not text or not text.strip():
            return ""
        clean = text.strip()

        cache_key = (direction, clean)
        if use_tm:
            with self._cache_lock:
                if cache_key in self._cache:
                    self._cache.move_to_end(cache_key)
                    return self._cache[cache_key]

        has_nllb = self._ensure_khasi_nllb()

        # When NLLB-600M Khasi is loaded, let the neural model read, analyze, and
        # generate every sentence dynamically (use _CORE_* only for <=2-word greetings/yes/no).
        if use_tm:
            if has_nllb:
                if len(clean.split()) <= 2:
                    key = _ascii_fold(_norm_key(clean))
                    core_map = _CORE_KHA_TO_EN if direction == "kha->en" else _CORE_EN_TO_KHA
                    if key in core_map:
                        hit = core_map[key]
                        with self._cache_lock:
                            self._cache[cache_key] = hit
                            if len(self._cache) > 2048:
                                self._cache.popitem(last=False)
                        return hit
            else:
                hit = self._lookup_tm(clean, direction, allow_fuzzy=True)
                if hit:
                    with self._cache_lock:
                        self._cache[cache_key] = hit
                        if len(self._cache) > 2048:
                            self._cache.popitem(last=False)
                    return hit

        raw_lines = clean.splitlines()
        line_counts: List[int] = []
        sentences: List[str] = []
        for line in raw_lines:
            sl = line.strip()
            if not sl:
                line_counts.append(0)
                continue
            segs = [s.strip() for s in re.split(r"(?<=[.!?])\s+", sl) if s.strip()]
            line_counts.append(len(segs))
            sentences.extend(segs)

        if has_nllb:
            nllb_outs = self._nllb_translate_batch(sentences if sentences else [clean], direction)
            if nllb_outs:
                out_lines: List[str] = []
                idx = 0
                for cnt in line_counts:
                    if cnt == 0:
                        out_lines.append("")
                    else:
                        out_lines.append(" ".join(o for o in nllb_outs[idx : idx + cnt] if o).strip())
                        idx += cnt
                result = "\n".join(out_lines).strip() if out_lines else " ".join(o for o in nllb_outs if o).strip()
                if result:
                    if use_tm:
                        with self._cache_lock:
                            self._cache[cache_key] = result
                            if len(self._cache) > 2048:
                                self._cache.popitem(last=False)
                    return result

        # Fallback to compact Seq2Seq + fuzzy TM
        if len(sentences) > 1:
            parts = []
            for sent in sentences:
                hit = self._lookup_tm(sent, direction, allow_fuzzy=True) if use_tm else None
                parts.append(hit if hit else self._seq2seq_translate(sent, direction, max_length))
            result = " ".join(parts)
        else:
            result = self._seq2seq_translate(clean, direction, max_length)

        if use_tm and result:
            with self._cache_lock:
                self._cache[cache_key] = result
                if len(self._cache) > 2048:
                    self._cache.popitem(last=False)
        return result
