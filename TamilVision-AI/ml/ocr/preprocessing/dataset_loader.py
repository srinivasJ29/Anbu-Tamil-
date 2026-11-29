"""
PyTorch Dataset Loader for Tamil Text Line Images
Handles aspect-ratio preserving resizing, image normalization, and variable-length CTC collate function.
"""

import json
import os
import cv2
import numpy as np
import torch
from torch.utils.data import Dataset
from PIL import Image

from ml.ocr.recognition.vocab import TamilVocabulary


def resize_and_pad_line(
    image: np.ndarray,
    target_height: int = 32,
    max_width: int = 512,
) -> np.ndarray:
    """
    Resizes text line to fixed target_height while preserving aspect ratio,
    padding the remaining width with white background (255).
    """
    h, w = image.shape[:2]
    # Calculate scaled width keeping aspect ratio
    scale = target_height / max(h, 1)
    new_w = min(int(w * scale), max_width)

    resized = cv2.resize(image, (new_w, target_height), interpolation=cv2.INTER_AREA)

    if len(resized.shape) == 2:
        canvas = np.full((target_height, max_width), 255, dtype=np.uint8)
        canvas[:, :new_w] = resized
    else:
        canvas = np.full((target_height, max_width, resized.shape[2]), 255, dtype=np.uint8)
        canvas[:, :new_w, :] = resized

    return canvas, new_w


class TamilLineDataset(Dataset):
    """
    PyTorch Dataset loading preprocessed line images and ground-truth transcriptions.
    """

    def __init__(
        self,
        jsonl_manifest_path: str,
        vocab: TamilVocabulary,
        target_height: int = 32,
        max_width: int = 512,
        augment: bool = False,
    ):
        self.vocab = vocab
        self.target_height = target_height
        self.max_width = max_width
        self.augment = augment
        self.samples = []

        if not os.path.exists(jsonl_manifest_path):
            raise FileNotFoundError(f"Manifest not found: {jsonl_manifest_path}")

        with open(jsonl_manifest_path, "r", encoding="utf-8") as f:
            for line in f:
                if line.strip():
                    self.samples.append(json.loads(line))

    def __len__(self) -> int:
        return len(self.samples)

    def __getitem__(self, idx: int) -> dict:
        item = self.samples[idx]
        img_path = item["image_path"]

        # Read as grayscale
        img = cv2.imread(img_path, cv2.IMREAD_GRAYSCALE)
        if img is None:
            # Fallback blank canvas if unreadable
            img = np.full((self.target_height, self.max_width), 255, dtype=np.uint8)

        canvas, valid_w = resize_and_pad_line(img, self.target_height, self.max_width)

        # Normalize pixel values to [-1.0, 1.0]
        tensor_img = (canvas.astype(np.float32) / 127.5) - 1.0
        tensor_img = torch.from_numpy(tensor_img).unsqueeze(0)  # Shape: (1, H, W)

        label_text = item.get("gt_text", "")
        encoded_labels = self.vocab.encode(label_text)

        return {
            "image": tensor_img,
            "valid_width": valid_w,
            "label_indices": torch.tensor(encoded_labels, dtype=torch.long),
            "label_length": len(encoded_labels),
            "text": label_text,
            "image_file": item.get("image_file", ""),
        }


def ctc_collate_fn(batch: list[dict]) -> dict:
    """
    Custom collate function for variable-length CTC OCR batches.
    Batches images and concatenates target labels for PyTorch CTCLoss.
    """
    images = torch.stack([item["image"] for item in batch])  # (B, 1, H, W)
    valid_widths = torch.tensor([item["valid_width"] for item in batch], dtype=torch.long)
    target_lengths = torch.tensor([item["label_length"] for item in batch], dtype=torch.long)

    # Flatten all label sequences into a contiguous tensor for CTCLoss
    all_labels = []
    for item in batch:
        all_labels.extend(item["label_indices"].tolist())
    targets = torch.tensor(all_labels, dtype=torch.long)

    texts = [item["text"] for item in batch]
    files = [item["image_file"] for item in batch]

    return {
        "images": images,
        "valid_widths": valid_widths,
        "targets": targets,
        "target_lengths": target_lengths,
        "texts": texts,
        "files": files,
    }
