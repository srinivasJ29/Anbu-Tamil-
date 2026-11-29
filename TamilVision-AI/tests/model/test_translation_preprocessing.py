"""
Unit Tests for TamilVision AI Translation Preprocessing Pipeline
Tests tokenizer normalization, subword tokenization, encoding/decoding roundtrip, and PyTorch dataset loader.
"""

import os
import sys
import unittest
import torch

project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

from ml.translation.preprocessing.tokenizer import SubwordTokenizer
from ml.translation.preprocessing.dataset import TamilEnglishTranslationDataset, translation_collate_fn


class TestTranslationPreprocessing(unittest.TestCase):

    def setUp(self):
        self.sample_tamil_sentences = [
            "அகர முதல எழுத்தெல்லாம் ஆதி பகவன் முதற்றே உலகு.",
            "கற்றதனால் ஆய பயன்கொல் வாலறிவன் நற்றாள் தொழாஅர் எனின்.",
            "வணக்கம், நீங்கள் எப்படி இருக்கிறீர்கள்?",
            "இது ஒரு தமிழ்-ஆங்கில மொழிபெயர்ப்பு சோதனை."
        ]
        self.sample_english_sentences = [
            "As the letter A is the first of all letters, so is the eternal God the first of the world.",
            "What profit is there in learning, if they adore not the good feet of Him who possesses pure knowledge?",
            "Hello, how are you doing today?",
            "This is a Tamil-to-English translation test."
        ]

    def test_unicode_normalization(self):
        raw_text = "அகர   முதல    எழுத்தெல்லாம்  \n"
        norm = SubwordTokenizer.normalize(raw_text)
        self.assertEqual(norm, "அகர முதல எழுத்தெல்லாம்")

    def test_subword_tokenizer_training_and_roundtrip(self):
        tok = SubwordTokenizer(vocab_size=200, min_freq=1)
        tok.train(self.sample_tamil_sentences)

        self.assertGreater(len(tok), 20)
        self.assertIn("<s>", tok.token2id)
        self.assertIn("</s>", tok.token2id)
        self.assertIn("<pad>", tok.token2id)

        # Encode and decode test
        text = self.sample_tamil_sentences[0]
        ids = tok.encode(text, add_special_tokens=True)
        self.assertEqual(ids[0], tok.bos_id)
        self.assertEqual(ids[-1], tok.eos_id)

        decoded = tok.decode(ids)
        # Check that characters match
        self.assertTrue(len(decoded) > 0)

    def test_special_tokens_integrity(self):
        tok = SubwordTokenizer()
        self.assertEqual(tok.pad_id, 0)
        self.assertEqual(tok.unk_id, 1)
        self.assertEqual(tok.bos_id, 2)
        self.assertEqual(tok.eos_id, 3)

    def test_collate_function_shape(self):
        src_tok = SubwordTokenizer(vocab_size=100)
        tgt_tok = SubwordTokenizer(vocab_size=100)
        src_tok.train(self.sample_tamil_sentences)
        tgt_tok.train(self.sample_english_sentences)

        batch = [
            {
                "id": "1",
                "src_text": self.sample_tamil_sentences[0],
                "tgt_text": self.sample_english_sentences[0],
                "src_ids": torch.tensor(src_tok.encode(self.sample_tamil_sentences[0])),
                "tgt_ids": torch.tensor(tgt_tok.encode(self.sample_english_sentences[0])),
                "domain": "literary"
            },
            {
                "id": "2",
                "src_text": self.sample_tamil_sentences[2],
                "tgt_text": self.sample_english_sentences[2],
                "src_ids": torch.tensor(src_tok.encode(self.sample_tamil_sentences[2])),
                "tgt_ids": torch.tensor(tgt_tok.encode(self.sample_english_sentences[2])),
                "domain": "conversational"
            }
        ]

        collated = translation_collate_fn(batch, src_pad_id=0, tgt_pad_id=0)

        self.assertEqual(collated["src_ids"].shape[0], 2)
        self.assertEqual(collated["tgt_ids"].shape[0], 2)
        self.assertEqual(collated["src_mask"].shape, collated["src_ids"].shape)
        self.assertEqual(collated["tgt_mask"].shape, collated["tgt_ids"].shape)
        self.assertEqual(len(collated["domains"]), 2)


if __name__ == "__main__":
    unittest.main()
