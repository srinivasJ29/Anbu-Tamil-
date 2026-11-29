"""
TamilVision AI - Phase 13: Residual CNN Architecture for Handwritten Tamil Character Recognition (HWCR)
Lightweight, deep residual network optimized for isolated character classification across 156 classes.
"""

from typing import List, Tuple
import torch
import torch.nn as nn
import torch.nn.functional as F


class ResidualBlock(nn.Module):
    """
    Standard 2-layer Residual Block with Skip Connection.
    """

    def __init__(self, in_channels: int, out_channels: int, stride: int = 1):
        super().__init__()
        self.conv1 = nn.Conv2d(in_channels, out_channels, kernel_size=3, stride=stride, padding=1, bias=False)
        self.bn1 = nn.BatchNorm2d(out_channels)
        self.relu = nn.ReLU(inplace=True)
        self.conv2 = nn.Conv2d(out_channels, out_channels, kernel_size=3, stride=1, padding=1, bias=False)
        self.bn2 = nn.BatchNorm2d(out_channels)

        self.shortcut = nn.Sequential()
        if stride != 1 or in_channels != out_channels:
            self.shortcut = nn.Sequential(
                nn.Conv2d(in_channels, out_channels, kernel_size=1, stride=stride, bias=False),
                nn.BatchNorm2d(out_channels)
            )

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        residual = self.shortcut(x)
        out = self.relu(self.bn1(self.conv1(x)))
        out = self.bn2(self.conv2(out))
        out += residual
        return self.relu(out)


class TamilHWCRResNet(nn.Module):
    """
    Residual CNN for 156-Class Tamil Handwritten Character Recognition.
    Input: (B, 1, 32, 32)
    Output: (B, num_classes=156)
    """

    def __init__(self, num_classes: int = 156, in_channels: int = 1, dropout: float = 0.3):
        super().__init__()
        self.num_classes = num_classes

        # Stem Conv
        self.stem = nn.Sequential(
            nn.Conv2d(in_channels, 32, kernel_size=3, stride=1, padding=1, bias=False),
            nn.BatchNorm2d(32),
            nn.ReLU(inplace=True)
        )

        # Residual Stages
        self.stage1 = ResidualBlock(32, 32, stride=1)
        self.stage2 = ResidualBlock(32, 64, stride=2)   # (B, 64, 16, 16)
        self.stage3 = ResidualBlock(64, 128, stride=2)  # (B, 128, 8, 8)
        self.stage4 = ResidualBlock(128, 256, stride=2) # (B, 256, 4, 4)

        # Classifier
        self.gap = nn.AdaptiveAvgPool2d((1, 1))
        self.dropout = nn.Dropout(p=dropout)
        self.fc = nn.Linear(256, num_classes)

        self._init_weights()

    def _init_weights(self):
        for m in self.modules():
            if isinstance(m, nn.Conv2d):
                nn.init.kaiming_normal_(m.weight, mode="fan_out", nonlinearity="relu")
            elif isinstance(m, nn.BatchNorm2d):
                nn.init.constant_(m.weight, 1)
                nn.init.constant_(m.bias, 0)
            elif isinstance(m, nn.Linear):
                nn.init.normal_(m.weight, 0, 0.01)
                nn.init.constant_(m.bias, 0)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        out = self.stem(x)
        out = self.stage1(out)
        out = self.stage2(out)
        out = self.stage3(out)
        out = self.stage4(out)
        out = self.gap(out)
        out = torch.flatten(out, 1)
        out = self.dropout(out)
        logits = self.fc(out)
        return logits

    @torch.no_grad()
    def predict_topk(self, x: torch.Tensor, k: int = 3) -> Tuple[torch.Tensor, torch.Tensor]:
        """
        Returns (topk_probabilities, topk_class_ids) for input batch.
        """
        self.eval()
        logits = self.forward(x)
        probs = F.softmax(logits, dim=1)
        topk_probs, topk_indices = torch.topk(probs, k=k, dim=1)
        return topk_probs, topk_indices
