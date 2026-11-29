"""
TamilVision AI - Translation Inference Pipeline
Loads trained Seq2Seq Transformer model and tokenizers for end-to-end Tamil-to-English translation.
"""

import json
import os
import sys
from typing import Optional
import torch

current_dir = os.path.dirname(os.path.abspath(__file__))
ml_dir = os.path.dirname(os.path.dirname(current_dir))
if ml_dir not in sys.path:
    sys.path.insert(0, ml_dir)

from ml.translation.models.seq2seq_transformer import TamilSeq2SeqTransformer
from ml.translation.preprocessing.tokenizer import SubwordTokenizer


class TamilToEnglishTranslator:
    """
    High-level inference engine for translating Tamil text into English.
    """

    def __init__(
        self,
        model_path: str,
        src_tokenizer_path: str,
        tgt_tokenizer_path: str,
        device: str = "cpu"
    ):
        self.device = torch.device(device)
        self.src_tokenizer = SubwordTokenizer.load(src_tokenizer_path)
        self.tgt_tokenizer = SubwordTokenizer.load(tgt_tokenizer_path)

        # Initialize model architecture
        self.model = TamilSeq2SeqTransformer(
            src_vocab_size=len(self.src_tokenizer),
            tgt_vocab_size=len(self.tgt_tokenizer),
            d_model=256,
            nhead=4,
            num_encoder_layers=3,
            num_decoder_layers=3,
            dim_feedforward=512,
            dropout=0.1,
            pad_idx=self.src_tokenizer.pad_id
        )

        checkpoint = torch.load(model_path, map_location=self.device)
        if "model_state_dict" in checkpoint:
            self.model.load_state_dict(checkpoint["model_state_dict"])
        else:
            self.model.load_state_dict(checkpoint)

        self.model.to(self.device)
        self.model.eval()

    def translate(self, tamil_text: str, max_length: int = 64) -> str:
        """
        Translates a Tamil sentence or phrase into English.
        """
        if not tamil_text or not tamil_text.strip():
            return ""

        src_ids = self.src_tokenizer.encode(tamil_text, add_special_tokens=True)
        src_tensor = torch.tensor([src_ids], dtype=torch.long, device=self.device)

        with torch.no_grad():
            out_ids = self.model.greedy_decode(
                src=src_tensor,
                max_len=max_length,
                bos_idx=self.tgt_tokenizer.bos_id,
                eos_idx=self.tgt_tokenizer.eos_id
            )

        token_list = out_ids[0].tolist()
        english_text = self.tgt_tokenizer.decode(token_list, remove_special_tokens=True)
        return english_text
