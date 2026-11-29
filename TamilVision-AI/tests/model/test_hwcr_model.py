"""
Unit Tests for TamilVision AI Handwritten Character Recognition (HWCR)
Tests vocabulary class mapping, stroke synthesis, model forward pass, and top-k predictions.
"""

import os
import sys
import unittest
import torch

project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

from ml.ocr.hwcr.hwcr_vocab import TamilHWCRVocab
from ml.ocr.hwcr.hwcr_model import TamilHWCRResNet
from ml.ocr.hwcr.hwcr_dataset import generate_character_image


class TestTamilHWCR(unittest.TestCase):

    def setUp(self):
        self.vocab = TamilHWCRVocab()
        self.model = TamilHWCRResNet(num_classes=len(self.vocab), in_channels=1)

    def test_vocab_size_and_special_classes(self):
        self.assertEqual(len(self.vocab), 156)
        self.assertIn("அ", self.vocab.classes)
        self.assertIn("க", self.vocab.classes)
        self.assertIn("க்", self.vocab.classes)
        self.assertIn("கா", self.vocab.classes)

    def test_vocab_encoding_and_decoding(self):
        char = "அ"
        cid = self.vocab.encode(char)
        decoded = self.vocab.decode(cid)
        self.assertEqual(decoded, char)

    def test_model_forward_shape(self):
        batch_size = 4
        x = torch.randn(batch_size, 1, 32, 32)
        logits = self.model(x)
        self.assertEqual(logits.shape, (batch_size, 156))

    def test_predict_topk(self):
        x = torch.randn(2, 1, 32, 32)
        topk_probs, topk_ids = self.model.predict_topk(x, k=3)
        self.assertEqual(topk_probs.shape, (2, 3))
        self.assertEqual(topk_ids.shape, (2, 3))
        # Probabilities should be between 0 and 1
        self.assertTrue((topk_probs >= 0.0).all())
        self.assertTrue((topk_probs <= 1.0).all())

    def test_stroke_image_generation(self):
        img = generate_character_image("க", size=32, rotation=5.0, shear=0.1)
        self.assertEqual(img.shape, (32, 32))
        self.assertEqual(img.dtype.name, "uint8")


if __name__ == "__main__":
    unittest.main()
