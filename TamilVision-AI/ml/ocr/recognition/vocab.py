"""
Tamil Character Vocabulary & CTC Label Encoder/Decoder
Implements canonical Unicode tokenization for Tamil vowels, consonants, compound vowel signs,
Grantha characters, punctuation, and CTC blank/pad tokens.
"""

import json
import os
import unicodedata

# Canonical Tamil Unicode Character Inventory
# 1. Independent Vowels (உயிரெழுத்துக்கள்)
TAMIL_VOWELS = [
    "அ", "ஆ", "இ", "ஈ", "உ", "ஊ", "எ", "ஏ", "ஐ", "ஒ", "ஓ", "ஔ", "ஃ"
]

# 2. Consonants (மெய்யெழுத்துக்கள் - base consonant forms)
TAMIL_CONSONANTS = [
    "க", "ங", "ச", "ஞ", "ட", "ண", "த", "ந", "ப", "ம",
    "ய", "ர", "ல", "வ", "ழ", "ள", "ற", "ன"
]

# 3. Grantha consonants
GRANTHA_CONSONANTS = ["ஜ", "ஷ", "ஸ", "ஹ", "க்ஷ", "ஸ்ரீ"]

# 4. Vowel Diacritic Modifiers (உயிர்மெய் குறியீடுகள்) & Virama / Pulli (்)
TAMIL_DIACRITICS = [
    "ா", "ி", "ீ", "ு", "ூ", "ெ", "ே", "ை", "ொ", "ோ", "ௌ", "்"
]

# 5. Numerals & Standard Punctuation
STANDARD_SYMBOLS = [
    " ", "0", "1", "2", "3", "4", "5", "6", "7", "8", "9",
    ".", ",", "!", "?", "-", ":", ";", "'", '"', "(", ")", "/", "%"
]


class TamilVocabulary:
    """
    Bidirectional token mapper for Tamil OCR with CTC loss.
    Index 0 is strictly reserved for `<blank>` (CTC blank token).
    """

    def __init__(self, vocab_file: str = None):
        self.blank_token = "<blank>"  # CTC blank token (index 0)
        self.pad_token = "<pad>"      # Padding token (index 1)
        self.unk_token = "<unk>"      # Unknown token (index 2)

        self.idx_to_char: list[str] = [self.blank_token, self.pad_token, self.unk_token]
        self.char_to_idx: dict[str, int] = {
            self.blank_token: 0,
            self.pad_token: 1,
            self.unk_token: 2,
        }

        if vocab_file and os.path.exists(vocab_file):
            self.load(vocab_file)
        else:
            self._build_default_vocabulary()

    def _build_default_vocabulary(self):
        all_symbols = (
            TAMIL_VOWELS
            + TAMIL_CONSONANTS
            + GRANTHA_CONSONANTS
            + TAMIL_DIACRITICS
            + STANDARD_SYMBOLS
        )
        for sym in all_symbols:
            if sym not in self.char_to_idx:
                idx = len(self.idx_to_char)
                self.idx_to_char.append(sym)
                self.char_to_idx[sym] = idx

    def __len__(self) -> int:
        return len(self.idx_to_char)

    def encode(self, text: str) -> list[int]:
        """Convert Unicode Tamil text string into sequence of integer token IDs."""
        norm_text = unicodedata.normalize("NFC", text)
        unk_idx = self.char_to_idx[self.unk_token]
        indices = []
        for ch in norm_text:
            indices.append(self.char_to_idx.get(ch, unk_idx))
        return indices

    def decode(self, indices: list[int], collapse_ctc: bool = False) -> str:
        """
        Convert sequence of integer token IDs back to Tamil string.
        If collapse_ctc is True, merges consecutive identical characters and drops blanks (standard CTC greedy decoding).
        """
        if collapse_ctc:
            decoded_chars = []
            prev_idx = -1
            blank_idx = self.char_to_idx[self.blank_token]
            pad_idx = self.char_to_idx[self.pad_token]

            for idx in indices:
                if idx in (blank_idx, pad_idx):
                    prev_idx = idx
                    continue
                if idx != prev_idx:
                    if 0 <= idx < len(self.idx_to_char):
                        decoded_chars.append(self.idx_to_char[idx])
                prev_idx = idx
            return unicodedata.normalize("NFC", "".join(decoded_chars))
        else:
            chars = []
            for idx in indices:
                if 0 <= idx < len(self.idx_to_char):
                    c = self.idx_to_char[idx]
                    if c not in (self.blank_token, self.pad_token):
                        chars.append(c)
            return unicodedata.normalize("NFC", "".join(chars))

    def save(self, filepath: str):
        os.makedirs(os.path.dirname(filepath), exist_ok=True)
        data = {
            "version": "1.0.0",
            "vocab_size": len(self.idx_to_char),
            "idx_to_char": self.idx_to_char,
        }
        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

    def load(self, filepath: str):
        with open(filepath, "r", encoding="utf-8") as f:
            data = json.load(f)
        self.idx_to_char = data["idx_to_char"]
        self.char_to_idx = {char: idx for idx, char in enumerate(self.idx_to_char)}

    def decode_ctc(self, indices: list[int]) -> str:
        """Helper for CTC greedy decoding."""
        return self.decode(indices, collapse_ctc=True)


TamilCanonicalVocab = TamilVocabulary

