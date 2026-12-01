"""
Anbu Tamil / Mozhi AI - Local NLLB-200 CTranslate2 INT8 Neural Translation Provider
Provides high-accuracy, LRU-cached offline neural translation across all 19
supported Indian and international languages using CTranslate2 + SentencePiece.
"""

import asyncio
from collections import OrderedDict
import logging
import os
import re
import threading
from typing import Dict, List, Optional, Tuple

from app.providers.translation_provider import ProviderError, TranslationProvider

logger = logging.getLogger(__name__)

# Map Mozhi AI ISO language codes to NLLB-200 Flores-200 BCP-47 tags
NLLB_LANG_MAP: Dict[str, str] = {
    "ta": "tam_Taml",
    "en": "eng_Latn",
    "hi": "hin_Deva",
    "te": "tel_Telu",
    "ml": "mal_Mlym",
    "kn": "kan_Knda",
    "bn": "ben_Beng",
    "mr": "mar_Deva",
    "gu": "guj_Gujr",
    "pa": "pan_Guru",
    "ur": "urd_Arab",
    "fr": "fra_Latn",
    "de": "deu_Latn",
    "es": "spa_Latn",
    "ar": "arb_Arab",
    "ja": "jpn_Jpan",
    "ko": "kor_Hang",
    "zh": "zho_Hans",
    "ru": "rus_Cyrl",
}

DEFAULT_NLLB_DIR = r"D:\TamilVision-AI-Data\models\nllb_200_ct2_int8"


class NLLBLocalProvider(TranslationProvider):
    name = "nllb_200_int8"
    _translator = None
    _sp = None
    _load_lock = threading.Lock()
    _cache: "OrderedDict[Tuple[str, str, str], str]" = OrderedDict()
    _cache_lock = threading.Lock()

    @classmethod
    def _ensure_loaded(cls, model_dir: Optional[str] = None) -> bool:
        if cls._translator is not None and cls._sp is not None:
            return True

        with cls._load_lock:
            if cls._translator is not None and cls._sp is not None:
                return True

            target_dir = model_dir or os.environ.get("NLLB_CT2_DIR", DEFAULT_NLLB_DIR)
            model_bin = os.path.join(target_dir, "model.bin")
            spm_path = os.path.join(target_dir, "sentencepiece.bpe.model")
            if not (os.path.exists(model_bin) and os.path.exists(spm_path)):
                return False

            try:
                import ctranslate2
                import sentencepiece as spm

                sp = spm.SentencePieceProcessor()
                sp.load(spm_path)
                translator = ctranslate2.Translator(
                    target_dir,
                    device="cpu",
                    compute_type="int8",
                    inter_threads=1,
                    intra_threads=4,
                )
                cls._sp = sp
                cls._translator = translator
                logger.info("Loaded NLLB-200 CT2 INT8 from %s", target_dir)
                return True
            except Exception as exc:
                logger.warning("Failed to load NLLB-200 CT2 INT8: %s", exc)
                return False

    @classmethod
    def _translate_sync(cls, text: str, src_code: str, tgt_code: str) -> str:
        clean = text.strip()
        cache_key = (src_code, tgt_code, clean)
        with cls._cache_lock:
            if cache_key in cls._cache:
                cls._cache.move_to_end(cache_key)
                return cls._cache[cache_key]

        src_tag = NLLB_LANG_MAP[src_code]
        tgt_tag = NLLB_LANG_MAP[tgt_code]

        # Preserve line structure while batch-decoding sentences cleanly
        raw_lines = clean.splitlines()
        line_segment_counts: List[int] = []
        batch_tokens: List[List[str]] = []
        for line in raw_lines:
            stripped_line = line.strip()
            if not stripped_line:
                line_segment_counts.append(0)
                continue
            segs = [s.strip() for s in re.split(r"(?<=[.!?।])\s+", stripped_line) if s.strip()]
            line_segment_counts.append(len(segs))
            for seg in segs:
                pieces = cls._sp.encode(seg, out_type=str)
                batch_tokens.append([src_tag] + pieces + ["</s>"])

        if not batch_tokens:
            return ""

        results = cls._translator.translate_batch(
            batch_tokens,
            target_prefix=[[tgt_tag]] * len(batch_tokens),
            beam_size=4,
            length_penalty=1.05,
            max_decoding_length=192,
            no_repeat_ngram_size=3,
            repetition_penalty=1.15,
        )

        decoded_parts: List[str] = []
        for res in results:
            hyp = res.hypotheses[0]
            if hyp and hyp[0] == tgt_tag:
                hyp = hyp[1:]
            decoded_parts.append(cls._sp.decode(hyp).strip())

        out_lines: List[str] = []
        idx = 0
        for count in line_segment_counts:
            if count == 0:
                out_lines.append("")
            else:
                out_lines.append(" ".join(p for p in decoded_parts[idx : idx + count] if p).strip())
                idx += count

        out = "\n".join(out_lines).strip()
        if out:
            with cls._cache_lock:
                cls._cache[cache_key] = out
                if len(cls._cache) > 2048:
                    cls._cache.popitem(last=False)
        return out

    async def translate(
        self,
        text: str,
        source_language: str,
        target_language: str,
        style: str = "Natural",
    ) -> Tuple[str, str]:
        src = (source_language or "auto").lower()
        tgt = (target_language or "en").lower()

        if src not in NLLB_LANG_MAP or tgt not in NLLB_LANG_MAP:
            raise ProviderError(f"NLLB-200 does not support pair {src}->{tgt}", self.name, retryable=False)

        if not await asyncio.to_thread(self._ensure_loaded):
            raise ProviderError("NLLB-200 CT2 INT8 model not available locally", self.name, retryable=False)

        translated = await asyncio.to_thread(self._translate_sync, text, src, tgt)
        if translated and translated != text.strip():
            return translated, src

        raise ProviderError("NLLB-200 returned empty or unchanged output", self.name, retryable=False)
