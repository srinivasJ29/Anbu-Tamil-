"""
Unit Tests for TamilVision AI Translation Model and Inference Engine
Tests model initialization, forward pass, greedy decoding, and inference translator.
"""

import os
import sys
import unittest
import torch

project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

from ml.translation.models.seq2seq_transformer import TamilSeq2SeqTransformer
from ml.translation.inference.translator import TamilToEnglishTranslator
from ml.translation.evaluation.metrics import TranslationEvaluator


class TestTranslationModel(unittest.TestCase):

    def setUp(self):
        self.src_vocab = 50
        self.tgt_vocab = 50
        self.d_model = 64
        self.model = TamilSeq2SeqTransformer(
            src_vocab_size=self.src_vocab,
            tgt_vocab_size=self.tgt_vocab,
            d_model=self.d_model,
            nhead=2,
            num_encoder_layers=2,
            num_decoder_layers=2,
            dim_feedforward=128
        )

    def test_forward_pass_shape(self):
        batch_size = 4
        src_seq_len = 10
        tgt_seq_len = 12

        src = torch.randint(1, self.src_vocab, (batch_size, src_seq_len))
        tgt = torch.randint(1, self.tgt_vocab, (batch_size, tgt_seq_len))

        logits = self.model(src, tgt)
        self.assertEqual(logits.shape, (batch_size, tgt_seq_len, self.tgt_vocab))

    def test_greedy_decode(self):
        src = torch.randint(1, self.src_vocab, (1, 8))
        out_ids = self.model.greedy_decode(src, max_len=15, bos_idx=2, eos_idx=3)
        self.assertEqual(out_ids.dim(), 2)
        self.assertEqual(out_ids.shape[0], 1)
        self.assertLessEqual(out_ids.shape[1], 16)

    def test_metrics_evaluation(self):
        hyps = ["the quick brown fox", "truth alone triumphs"]
        refs = ["the quick brown fox jumps", "truth alone triumphs always"]
        metrics = TranslationEvaluator.evaluate_all(hyps, refs, [0.05, 0.04])

        self.assertIn("sacrebleu", metrics)
        self.assertIn("chrf2", metrics)
        self.assertIn("token_overlap_f1", metrics)
        self.assertIn("mean_latency_ms", metrics)
        self.assertGreater(metrics["token_overlap_f1"], 50.0)


if __name__ == "__main__":
    unittest.main()
