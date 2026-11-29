"""
TamilVision AI - PyTorch Dataset and Collate Functions for Translation
Provides PyTorch Dataset wrappers for tokenized Tamil-English parallel pairs.
"""

import json
from typing import Dict, List, Optional, Tuple
import torch
from torch.utils.data import Dataset
from .tokenizer import SubwordTokenizer


class TamilEnglishTranslationDataset(Dataset):
    """
    Dataset for paired Tamil-to-English translation sequences.
    """

    def __init__(
        self,
        jsonl_path: str,
        src_tokenizer: SubwordTokenizer,
        tgt_tokenizer: SubwordTokenizer,
        max_src_len: int = 128,
        max_tgt_len: int = 128
    ):
        self.src_tokenizer = src_tokenizer
        self.tgt_tokenizer = tgt_tokenizer
        self.max_src_len = max_src_len
        self.max_tgt_len = max_tgt_len
        self.samples: List[Dict] = []

        with open(jsonl_path, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line:
                    self.samples.append(json.loads(line))

    def __len__(self) -> int:
        return len(self.samples)

    def __getitem__(self, idx: int) -> Dict[str, torch.Tensor]:
        sample = self.samples[idx]
        src_text = sample["source_tamil"]
        tgt_text = sample["target_english"]

        src_ids = self.src_tokenizer.encode(src_text, add_special_tokens=True)
        tgt_ids = self.tgt_tokenizer.encode(tgt_text, add_special_tokens=True)

        # Truncate if exceeding max lengths
        if len(src_ids) > self.max_src_len:
            src_ids = src_ids[: self.max_src_len - 1] + [self.src_tokenizer.eos_id]
        if len(tgt_ids) > self.max_tgt_len:
            tgt_ids = tgt_ids[: self.max_tgt_len - 1] + [self.tgt_tokenizer.eos_id]

        return {
            "id": sample.get("id", f"sample_{idx}"),
            "src_text": src_text,
            "tgt_text": tgt_text,
            "src_ids": torch.tensor(src_ids, dtype=torch.long),
            "tgt_ids": torch.tensor(tgt_ids, dtype=torch.long),
            "domain": sample.get("domain", "general")
        }


def translation_collate_fn(
    batch: List[Dict],
    src_pad_id: int = 0,
    tgt_pad_id: int = 0
) -> Dict[str, torch.Tensor]:
    """
    Collates a list of variable-length samples into padded batched tensors.
    """
    batch_size = len(batch)
    src_lengths = [len(item["src_ids"]) for item in batch]
    tgt_lengths = [len(item["tgt_ids"]) for item in batch]

    max_src = max(src_lengths)
    max_tgt = max(tgt_lengths)

    src_tensor = torch.full((batch_size, max_src), fill_value=src_pad_id, dtype=torch.long)
    tgt_tensor = torch.full((batch_size, max_tgt), fill_value=tgt_pad_id, dtype=torch.long)
    src_mask = torch.zeros((batch_size, max_src), dtype=torch.bool)
    tgt_mask = torch.zeros((batch_size, max_tgt), dtype=torch.bool)

    for i, item in enumerate(batch):
        s_len = len(item["src_ids"])
        t_len = len(item["tgt_ids"])
        src_tensor[i, :s_len] = item["src_ids"]
        tgt_tensor[i, :t_len] = item["tgt_ids"]
        src_mask[i, :s_len] = True
        tgt_mask[i, :t_len] = True

    return {
        "src_ids": src_tensor,
        "tgt_ids": tgt_tensor,
        "src_mask": src_mask,
        "tgt_mask": tgt_mask,
        "src_lengths": torch.tensor(src_lengths, dtype=torch.long),
        "tgt_lengths": torch.tensor(tgt_lengths, dtype=torch.long),
        "ids": [item["id"] for item in batch],
        "src_texts": [item["src_text"] for item in batch],
        "tgt_texts": [item["tgt_text"] for item in batch],
        "domains": [item["domain"] for item in batch]
    }
