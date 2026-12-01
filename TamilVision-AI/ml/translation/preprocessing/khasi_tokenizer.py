"""
TamilVision AI - Khasi Subword Tokenizer & Inference Wrapper
Isolated extension of SubwordTokenizer supporting Khasi Latin-Extended diacritics
(e.g., ï, ñ) and bidirectional direction prefix tokens (<2en>, <2kha>) without
altering the existing Tamil-English tokenizer or checkpoints.
"""

import os
import re
import unicodedata
from typing import List

from ml.translation.preprocessing.tokenizer import SubwordTokenizer


class KhasiSubwordTokenizer(SubwordTokenizer):
    """
    BPE subword tokenizer tailored for Khasi (Latin + diacritics) and English.
    """

    TO_EN_TOKEN = "<2en>"
    TO_KHA_TOKEN = "<2kha>"
    SPECIAL_TOKENS = SubwordTokenizer.SPECIAL_TOKENS + [TO_EN_TOKEN, TO_KHA_TOKEN]

    def _init_special_tokens(self):
        self.token2id = {token: idx for idx, token in enumerate(self.SPECIAL_TOKENS)}
        self.id2token = {idx: token for idx, token in enumerate(self.SPECIAL_TOKENS)}

    @staticmethod
    def pre_tokenize(text: str) -> List[str]:
        """
        Splits text into words while preserving Khasi accented characters (ï, ñ, etc.),
        direction tags (<2en>, <2kha>), apostrophes, and punctuation.
        """
        tokens = re.findall(
            r"<2en>|<2kha>|[a-zA-Z\u00C0-\u024F0-9]+(?:'[a-zA-Z\u00C0-\u024F]+)?|[.,!?;:\"'()\-–—]",
            text,
        )
        return tokens

    def tokenize(self, text: str) -> List[str]:
        norm_text = self.normalize(text)
        words = self.pre_tokenize(norm_text)
        subwords: List[str] = []
        for w in words:
            if w in self.SPECIAL_TOKENS:
                subwords.append(w)
            else:
                subwords.extend(self._tokenize_word(w))
        return subwords

    @classmethod
    def load(cls, file_path: str) -> "KhasiSubwordTokenizer":
        import json

        with open(file_path, "r", encoding="utf-8") as f:
            data = json.load(f)
        tok = cls(vocab_size=data["vocab_size"], min_freq=data["min_freq"])
        tok.token2id = data["token2id"]
        tok.id2token = {int(idx): tok_str for tok_str, idx in tok.token2id.items()}
        tok.bpe_merges = [tuple(p) for p in data["bpe_merges"]]
        return tok
