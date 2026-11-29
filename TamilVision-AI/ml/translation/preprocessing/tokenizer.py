"""
TamilVision AI - Tamil-English Subword & Word Tokenizer Engine
Provides tokenization, Unicode normalization, vocabulary management, and numerical encoding/decoding.
"""

import json
import os
import re
import unicodedata
from collections import Counter
from typing import Dict, List, Optional, Tuple, Union


class SubwordTokenizer:
    """
    Byte-Pair Encoding (BPE) / Subword Tokenizer built specifically for Tamil and English.
    Handles Tamil Unicode combining characters, pulli, vowel diacritics, and subword merges.
    """

    PAD_TOKEN = "<pad>"
    UNK_TOKEN = "<unk>"
    BOS_TOKEN = "<s>"
    EOS_TOKEN = "</s>"
    SEP_TOKEN = "<sep>"
    MASK_TOKEN = "<mask>"

    SPECIAL_TOKENS = [PAD_TOKEN, UNK_TOKEN, BOS_TOKEN, EOS_TOKEN, SEP_TOKEN, MASK_TOKEN]

    def __init__(self, vocab_size: int = 4000, min_freq: int = 2):
        self.vocab_size = vocab_size
        self.min_freq = min_freq
        self.token2id: Dict[str, int] = {}
        self.id2token: Dict[int, str] = {}
        self.bpe_merges: List[Tuple[str, str]] = []
        self._init_special_tokens()

    def _init_special_tokens(self):
        self.token2id = {token: idx for idx, token in enumerate(self.SPECIAL_TOKENS)}
        self.id2token = {idx: token for idx, token in enumerate(self.SPECIAL_TOKENS)}

    @property
    def pad_id(self) -> int:
        return self.token2id[self.PAD_TOKEN]

    @property
    def unk_id(self) -> int:
        return self.token2id[self.UNK_TOKEN]

    @property
    def bos_id(self) -> int:
        return self.token2id[self.BOS_TOKEN]

    @property
    def eos_id(self) -> int:
        return self.token2id[self.EOS_TOKEN]

    @staticmethod
    def normalize(text: str) -> str:
        """Applies NFC Unicode normalization and trims excessive whitespace."""
        if not text:
            return ""
        text = unicodedata.normalize("NFC", text)
        # Normalize various whitespace
        text = re.sub(r"\s+", " ", text).strip()
        return text

    @staticmethod
    def pre_tokenize(text: str) -> List[str]:
        """
        Splits text into words while keeping punctuation separated.
        Supports both Tamil Unicode script and Latin English script.
        """
        # Split on whitespace and punctuation boundaries while preserving word pieces
        tokens = re.findall(r"[\u0B80-\u0BFF]+|[a-zA-Z0-9]+|[.,!?;:\"'()\-–—]", text)
        return tokens

    def train(self, texts: List[str]):
        """
        Trains BPE subword vocabulary and merge rules on input texts.
        """
        self._init_special_tokens()

        # Word frequency counter with characters separated by spaces and ended with </w>
        word_freqs = Counter()
        for text in texts:
            norm_text = self.normalize(text)
            words = self.pre_tokenize(norm_text)
            for w in words:
                # Break into atomic characters
                chars = tuple(list(w) + ["</w>"])
                word_freqs[chars] += 1

        # Add all unique single characters to initial vocabulary
        char_counts = Counter()
        for word_tuple, freq in word_freqs.items():
            for c in word_tuple:
                char_counts[c] += freq

        for c, count in char_counts.items():
            if count >= self.min_freq and c not in self.token2id:
                idx = len(self.token2id)
                self.token2id[c] = idx
                self.id2token[idx] = c

        # Iteratively learn BPE merges
        self.bpe_merges = []
        target_merges = self.vocab_size - len(self.token2id)

        for _ in range(max(0, target_merges)):
            pairs = Counter()
            for word_tuple, freq in word_freqs.items():
                for i in range(len(word_tuple) - 1):
                    pair = (word_tuple[i], word_tuple[i + 1])
                    pairs[pair] += freq

            if not pairs:
                break

            best_pair, best_freq = pairs.most_common(1)[0]
            if best_freq < self.min_freq:
                break

            self.bpe_merges.append(best_pair)
            new_token = "".join(best_pair)
            if new_token not in self.token2id:
                idx = len(self.token2id)
                self.token2id[new_token] = idx
                self.id2token[idx] = new_token

            # Update word_freqs with merged pair
            new_word_freqs = Counter()
            pair_first, pair_second = best_pair
            for word_tuple, freq in word_freqs.items():
                new_tuple = []
                i = 0
                while i < len(word_tuple):
                    if i < len(word_tuple) - 1 and word_tuple[i] == pair_first and word_tuple[i + 1] == pair_second:
                        new_tuple.append(new_token)
                        i += 2
                    else:
                        new_tuple.append(word_tuple[i])
                        i += 1
                new_word_freqs[tuple(new_tuple)] = freq
            word_freqs = new_word_freqs

    def _tokenize_word(self, word: str) -> List[str]:
        """Applies learned BPE merges to a single word."""
        pieces = list(word) + ["</w>"]
        for pair in self.bpe_merges:
            pair_first, pair_second = pair
            new_pieces = []
            i = 0
            while i < len(pieces):
                if i < len(pieces) - 1 and pieces[i] == pair_first and pieces[i + 1] == pair_second:
                    new_pieces.append("".join(pair))
                    i += 2
                else:
                    new_pieces.append(pieces[i])
                    i += 1
            pieces = new_pieces
        return pieces

    def tokenize(self, text: str) -> List[str]:
        """Tokenizes text into subword tokens."""
        norm_text = self.normalize(text)
        words = self.pre_tokenize(norm_text)
        subwords = []
        for w in words:
            subwords.extend(self._tokenize_word(w))
        return subwords

    def encode(self, text: str, add_special_tokens: bool = True) -> List[int]:
        """Encodes text to a list of token IDs."""
        tokens = self.tokenize(text)
        token_ids = []
        if add_special_tokens:
            token_ids.append(self.bos_id)

        for tok in tokens:
            token_ids.append(self.token2id.get(tok, self.unk_id))

        if add_special_tokens:
            token_ids.append(self.eos_id)
        return token_ids

    def decode(self, token_ids: List[int], remove_special_tokens: bool = True) -> str:
        """Decodes token IDs back to a reconstructed text string."""
        tokens = []
        for tid in token_ids:
            if tid in self.id2token:
                tok = self.id2token[tid]
                if remove_special_tokens and tok in self.SPECIAL_TOKENS:
                    continue
                tokens.append(tok)
            else:
                if not remove_special_tokens:
                    tokens.append(self.UNK_TOKEN)

        text = "".join(tokens).replace("</w>", " ").strip()
        # Clean up spaces before punctuation
        text = re.sub(r"\s+([.,!?;:\)])", r"\1", text)
        text = re.sub(r"(\()\s+", r"\1", text)
        return text

    def save(self, file_path: str):
        """Saves tokenizer state to JSON file."""
        os.makedirs(os.path.dirname(os.path.abspath(file_path)), exist_ok=True)
        data = {
            "vocab_size": self.vocab_size,
            "min_freq": self.min_freq,
            "token2id": self.token2id,
            "bpe_merges": [list(p) for p in self.bpe_merges]
        }
        with open(file_path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

    @classmethod
    def load(cls, file_path: str) -> "SubwordTokenizer":
        """Loads tokenizer from JSON file."""
        with open(file_path, "r", encoding="utf-8") as f:
            data = json.load(f)
        tok = cls(vocab_size=data["vocab_size"], min_freq=data["min_freq"])
        tok.token2id = data["token2id"]
        tok.id2token = {int(idx): tok_str for tok_str, idx in tok.token2id.items()}
        tok.bpe_merges = [tuple(p) for p in data["bpe_merges"]]
        return tok

    def __len__(self) -> int:
        return len(self.token2id)
