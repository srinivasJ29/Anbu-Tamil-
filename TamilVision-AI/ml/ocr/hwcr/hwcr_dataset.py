"""
TamilVision AI - Phase 13: Dataset Generator & Augmentation Pipeline for Tamil HWCR
Generates multi-writer augmented handwritten character variations across 156 classes.
"""

import json
import os
import random
from typing import Dict, List, Optional, Tuple
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont
import torch
from torch.utils.data import Dataset

from .hwcr_vocab import TamilHWCRVocab


def generate_character_image(
    char: str,
    size: int = 32,
    rotation: float = 0.0,
    shear: float = 0.0,
    thickness: int = 1,
    noise_level: float = 0.05
) -> np.ndarray:
    """
    Renders an augmented character crop simulating natural handwriting variations:
    pen stroke pressure, slant, rotation, and paper texture.
    """
    # Create larger canvas to avoid clipping
    canvas_size = size * 2
    img = Image.new("L", (canvas_size, canvas_size), color=255)
    draw = ImageDraw.Draw(img)

    # Use default font or truetype if available
    font_size = int(size * 0.9)
    try:
        # Standard Windows Tamil fonts
        font = ImageFont.truetype("arial.ttf", font_size)
    except Exception:
        font = ImageFont.load_default()

    # Draw text centered
    bbox = draw.textbbox((0, 0), char, font=font)
    w = bbox[2] - bbox[0]
    h = bbox[3] - bbox[1]
    x = (canvas_size - w) // 2
    y = (canvas_size - h) // 2
    draw.text((x, y), char, fill=0, font=font)

    arr = np.array(img)

    # 1. Stroke thickness variation (pen pressure)
    if thickness > 1:
        kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (thickness, thickness))
        # Text is black (0), so erode expands black
        arr = cv2.erode(arr, kernel, iterations=1)

    # 2. Rotation & Affine Shear (writer slant)
    center = (canvas_size // 2, canvas_size // 2)
    M = cv2.getRotationMatrix2D(center, rotation, 1.0)
    # Add shear
    M[0, 1] += shear
    transformed = cv2.warpAffine(arr, M, (canvas_size, canvas_size), borderValue=255)

    # 3. Crop back to target size (centered on mass of text)
    inv = 255 - transformed
    coords = cv2.findNonZero(inv)
    if coords is not None:
        bx, by, bw, bh = cv2.boundingRect(coords)
        pad = 4
        x1 = max(0, bx - pad)
        y1 = max(0, by - pad)
        x2 = min(canvas_size, bx + bw + pad)
        y2 = min(canvas_size, by + bh + pad)
        crop = transformed[y1:y2, x1:x2]
        final = cv2.resize(crop, (size, size), interpolation=cv2.INTER_AREA)
    else:
        final = cv2.resize(transformed, (size, size), interpolation=cv2.INTER_AREA)

    # 4. Subtle background noise
    if noise_level > 0:
        noise = np.random.normal(0, noise_level * 255, final.shape).astype(np.float32)
        final = np.clip(final.astype(np.float32) + noise, 0, 255).astype(np.uint8)

    return final


class TamilHWCRDataset(Dataset):
    """
    PyTorch Dataset for isolated Tamil handwritten characters.
    """

    def __init__(self, samples: List[Tuple[np.ndarray, int]], augment: bool = False):
        self.samples = samples
        self.augment = augment

    def __len__(self) -> int:
        return len(self.samples)

    def __getitem__(self, idx: int) -> Tuple[torch.Tensor, int]:
        img_arr, label = self.samples[idx]

        # Normalize to [-1.0, 1.0]
        tensor = (img_arr.astype(np.float32) / 127.5) - 1.0
        tensor = torch.from_numpy(tensor).unsqueeze(0)  # (1, H, W)
        return tensor, label


def create_hwcr_benchmark_split(
    vocab: TamilHWCRVocab,
    samples_per_class: int = 15,
    size: int = 32
) -> Tuple[List[Tuple[np.ndarray, int]], List[Tuple[np.ndarray, int]], List[Tuple[np.ndarray, int]]]:
    """
    Generates train (80%), validation (10%), and test (10%) datasets across all 156 classes.
    """
    train_samples = []
    val_samples = []
    test_samples = []

    for class_id, char in enumerate(vocab.classes):
        class_images = []
        for s_idx in range(samples_per_class):
            rot = random.uniform(-14.0, 14.0)
            shr = random.uniform(-0.15, 0.15)
            thk = random.choice([1, 2])
            img = generate_character_image(char, size=size, rotation=rot, shear=shr, thickness=thk)
            class_images.append((img, class_id))

        random.shuffle(class_images)
        n_train = int(samples_per_class * 0.8)
        n_val = int(samples_per_class * 0.1)

        train_samples.extend(class_images[:n_train])
        val_samples.extend(class_images[n_train:n_train + n_val])
        test_samples.extend(class_images[n_train + n_val:])

    random.shuffle(train_samples)
    random.shuffle(val_samples)
    random.shuffle(test_samples)
    return train_samples, val_samples, test_samples
