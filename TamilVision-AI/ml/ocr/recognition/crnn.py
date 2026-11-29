"""
Custom CRNN (Convolutional Recurrent Neural Network) for Tamil Text-Line OCR
Combines a VGG-style CNN feature extractor with a Bidirectional LSTM sequence encoder
and CTC (Connectionist Temporal Classification) transcription head.
"""

import torch
import torch.nn as nn


class TamilCRNN(nn.Module):
    """
    CRNN architecture designed for variable-width text line recognition.
    Input shape: (B, 1, H=32, W)
    Output shape: (T, B, num_classes) where T = W // 4
    """

    def __init__(self, num_classes: int = 76, rnn_hidden_size: int = 256, dropout: float = 0.2):
        super(TamilCRNN, self).__init__()
        self.num_classes = num_classes

        # 1. CNN Feature Extractor (VGG-style)
        self.cnn = nn.Sequential(
            # Block 1
            nn.Conv2d(1, 64, kernel_size=3, stride=1, padding=1),
            nn.BatchNorm2d(64),
            nn.ReLU(inplace=True),
            nn.MaxPool2d(kernel_size=2, stride=2),  # (B, 64, 16, W/2)

            # Block 2
            nn.Conv2d(64, 128, kernel_size=3, stride=1, padding=1),
            nn.BatchNorm2d(128),
            nn.ReLU(inplace=True),
            nn.MaxPool2d(kernel_size=2, stride=2),  # (B, 128, 8, W/4)

            # Block 3
            nn.Conv2d(128, 256, kernel_size=3, stride=1, padding=1),
            nn.BatchNorm2d(256),
            nn.ReLU(inplace=True),
            nn.Conv2d(256, 256, kernel_size=3, stride=1, padding=1),
            nn.BatchNorm2d(256),
            nn.ReLU(inplace=True),
            nn.MaxPool2d(kernel_size=(2, 1), stride=(2, 1)),  # (B, 256, 4, W/4)

            # Block 4
            nn.Conv2d(256, 512, kernel_size=3, stride=1, padding=1),
            nn.BatchNorm2d(512),
            nn.ReLU(inplace=True),
            nn.Conv2d(512, 512, kernel_size=3, stride=1, padding=1),
            nn.BatchNorm2d(512),
            nn.ReLU(inplace=True),
            nn.MaxPool2d(kernel_size=(2, 1), stride=(2, 1)),  # (B, 512, 2, W/4)

            # Block 5: Collapse height to 1
            nn.Conv2d(512, 512, kernel_size=(2, 1), stride=1, padding=0),  # (B, 512, 1, W/4)
            nn.BatchNorm2d(512),
            nn.ReLU(inplace=True),
        )

        # 2. Bidirectional LSTM Sequence Encoder
        self.rnn = nn.LSTM(
            input_size=512,
            hidden_size=rnn_hidden_size,
            num_layers=2,
            bidirectional=True,
            dropout=dropout if dropout > 0 else 0,
            batch_first=False,
        )

        # 3. Transcription Layer
        self.fc = nn.Linear(rnn_hidden_size * 2, num_classes)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        """
        x: (B, 1, 32, W)
        returns: (T, B, num_classes) where T = W // 4
        """
        features = self.cnn(x)  # (B, 512, 1, T)
        b, c, h, t = features.size()
        assert h == 1, f"Expected height 1 after CNN, got {h}"

        # Permute to (T, B, C) for recurrent processing
        seq = features.squeeze(2).permute(2, 0, 1)  # (T, B, 512)

        # RNN sequence modeling
        rnn_out, _ = self.rnn(seq)  # (T, B, rnn_hidden*2)

        # Project to vocabulary logits and compute log_softmax for CTCLoss
        logits = self.fc(rnn_out)  # (T, B, num_classes)
        log_probs = nn.functional.log_softmax(logits, dim=2)
        return log_probs

    def decode_greedy(self, x: torch.Tensor) -> list[list[int]]:
        """Greedy CTC argmax decoding for a batch of images."""
        self.eval()
        with torch.no_grad():
            log_probs = self.forward(x)  # (T, B, num_classes)
            # Argmax over class dimension
            best_paths = torch.argmax(log_probs, dim=2)  # (T, B)
            best_paths = best_paths.transpose(0, 1)      # (B, T)
            return [path.tolist() for path in best_paths]
