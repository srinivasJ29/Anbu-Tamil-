"""
TamilVision AI - Custom Seq2Seq Transformer Model for Tamil-to-English Translation
Compact, highly efficient Sequence-to-Sequence Attention Transformer.
Optimized for low-latency CPU inference and fine-tuning.
"""

import math
from typing import List, Optional, Tuple
import torch
import torch.nn as nn
import torch.nn.functional as F


class PositionalEncoding(nn.Module):
    def __init__(self, d_model: int, max_len: int = 512, dropout: float = 0.1):
        super().__init__()
        self.dropout = nn.Dropout(p=dropout)

        pe = torch.zeros(max_len, d_model)
        position = torch.arange(0, max_len, dtype=torch.float).unsqueeze(1)
        div_term = torch.exp(torch.arange(0, d_model, 2).float() * (-math.log(10000.0) / d_model))

        pe[:, 0::2] = torch.sin(position * div_term)
        pe[:, 1::2] = torch.cos(position * div_term)
        pe = pe.unsqueeze(0)  # Shape: (1, max_len, d_model)
        self.register_buffer("pe", pe)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        # x shape: (batch_size, seq_len, d_model)
        x = x + self.pe[:, :x.size(1), :]
        return self.dropout(x)


class TamilSeq2SeqTransformer(nn.Module):
    """
    Encoder-Decoder Transformer for translating Tamil token sequences to English token sequences.
    """

    def __init__(
        self,
        src_vocab_size: int,
        tgt_vocab_size: int,
        d_model: int = 256,
        nhead: int = 4,
        num_encoder_layers: int = 3,
        num_decoder_layers: int = 3,
        dim_feedforward: int = 512,
        dropout: float = 0.1,
        pad_idx: int = 0
    ):
        super().__init__()
        self.d_model = d_model
        self.pad_idx = pad_idx

        # Embeddings
        self.src_embedding = nn.Embedding(src_vocab_size, d_model, padding_idx=pad_idx)
        self.tgt_embedding = nn.Embedding(tgt_vocab_size, d_model, padding_idx=pad_idx)
        self.pos_encoder = PositionalEncoding(d_model, dropout=dropout)

        # Transformer
        self.transformer = nn.Transformer(
            d_model=d_model,
            nhead=nhead,
            num_encoder_layers=num_encoder_layers,
            num_decoder_layers=num_decoder_layers,
            dim_feedforward=dim_feedforward,
            dropout=dropout,
            batch_first=True
        )

        # Generator / Linear Projection
        self.generator = nn.Linear(d_model, tgt_vocab_size)
        self._init_weights()

    def _init_weights(self):
        for p in self.parameters():
            if p.dim() > 1:
                nn.init.xavier_uniform_(p)

    def make_src_mask(self, src: torch.Tensor) -> torch.Tensor:
        # True where padded: shape (batch_size, src_len)
        return src == self.pad_idx

    def make_tgt_mask(self, tgt: torch.Tensor) -> Tuple[torch.Tensor, torch.Tensor]:
        # Causal boolean mask for autoregressive decoding
        sz = tgt.size(1)
        causal_mask = torch.triu(torch.ones((sz, sz), device=tgt.device, dtype=torch.bool), diagonal=1)
        key_padding_mask = tgt == self.pad_idx
        return causal_mask, key_padding_mask

    def forward(
        self,
        src: torch.Tensor,
        tgt: torch.Tensor
    ) -> torch.Tensor:
        """
        Forward pass for teacher-forcing training.
        src: (batch, src_len)
        tgt: (batch, tgt_len)
        returns logits: (batch, tgt_len, tgt_vocab_size)
        """
        src_key_padding_mask = self.make_src_mask(src)
        tgt_mask, tgt_key_padding_mask = self.make_tgt_mask(tgt)

        src_emb = self.pos_encoder(self.src_embedding(src) * math.sqrt(self.d_model))
        tgt_emb = self.pos_encoder(self.tgt_embedding(tgt) * math.sqrt(self.d_model))

        out = self.transformer(
            src=src_emb,
            tgt=tgt_emb,
            tgt_mask=tgt_mask,
            src_key_padding_mask=src_key_padding_mask,
            tgt_key_padding_mask=tgt_key_padding_mask,
            memory_key_padding_mask=src_key_padding_mask
        )
        logits = self.generator(out)
        return logits

    @torch.no_grad()
    def greedy_decode(
        self,
        src: torch.Tensor,
        max_len: int = 64,
        bos_idx: int = 2,
        eos_idx: int = 3
    ) -> torch.Tensor:
        """
        Greedy autoregressive decoding for inference.
        src: (1, src_len)
        returns: (1, out_len) tensor of token IDs
        """
        self.eval()
        device = src.device
        src_key_padding_mask = self.make_src_mask(src)
        src_emb = self.pos_encoder(self.src_embedding(src) * math.sqrt(self.d_model))
        memory = self.transformer.encoder(src_emb, src_key_padding_mask=src_key_padding_mask)

        ys = torch.full((1, 1), fill_value=bos_idx, dtype=torch.long, device=device)

        for _ in range(max_len):
            tgt_mask = torch.triu(torch.ones((ys.size(1), ys.size(1)), device=device, dtype=torch.bool), diagonal=1)
            tgt_emb = self.pos_encoder(self.tgt_embedding(ys) * math.sqrt(self.d_model))
            out = self.transformer.decoder(tgt_emb, memory, tgt_mask=tgt_mask, memory_key_padding_mask=src_key_padding_mask)
            prob = self.generator(out[:, -1])
            _, next_word = torch.max(prob, dim=1)
            next_token = next_word.item()

            ys = torch.cat([ys, torch.full((1, 1), next_token, dtype=torch.long, device=device)], dim=1)
            if next_token == eos_idx:
                break

        return ys
