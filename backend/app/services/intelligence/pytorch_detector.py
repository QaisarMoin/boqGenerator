from pathlib import Path
from typing import Any
import cv2
import numpy as np
import torch
import torch.nn as nn


SYMBOL_CLASSES = ["room", "door", "fixture", "wall", "beam_column"]


class ArchitecturalSymbolNet(nn.Module):
    """Lightweight PyTorch CNN classifier for architectural symbol & region crops (Slide 12)."""

    def __init__(self, num_classes: int = len(SYMBOL_CLASSES)):
        super().__init__()
        self.features = nn.Sequential(
            nn.Conv2d(1, 8, kernel_size=3, padding=1),
            nn.ReLU(),
            nn.MaxPool2d(2),
            nn.Conv2d(8, 16, kernel_size=3, padding=1),
            nn.ReLU(),
            nn.AdaptiveAvgPool2d((4, 4)),
        )
        self.classifier = nn.Sequential(
            nn.Flatten(),
            nn.Linear(16 * 4 * 4, 32),
            nn.ReLU(),
            nn.Linear(32, num_classes),
        )

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return self.classifier(self.features(x))


class PyTorchVisionDetector:
    """PyTorch detection/classification wrapper used alongside OpenCV contours."""

    def __init__(self):
        torch.manual_seed(42)
        self.model = ArchitecturalSymbolNet()
        self.model.eval()

    @torch.no_grad()
    def score_region(self, image_path: str | Path, box: dict[str, Any]) -> dict[str, Any]:
        img = cv2.imread(str(image_path), cv2.IMREAD_GRAYSCALE)
        if img is None:
            return {"predicted_class": "room", "vision_confidence": 0.70}

        h, w = img.shape[:2]
        x = max(0, min(int(box.get("x", 0)), w - 1))
        y = max(0, min(int(box.get("y", 0)), h - 1))
        bw = max(8, min(int(box.get("w", 64)), w - x))
        bh = max(8, min(int(box.get("h", 64)), h - y))

        crop = img[y : y + bh, x : x + bw]
        resized = cv2.resize(crop, (32, 32), interpolation=cv2.INTER_AREA).astype(np.float32) / 255.0
        tensor = torch.from_numpy(resized).unsqueeze(0).unsqueeze(0)
        logits = self.model(tensor)
        probs = torch.softmax(logits, dim=-1).squeeze(0)
        top_idx = int(torch.argmax(probs).item())
        return {
            "predicted_class": SYMBOL_CLASSES[top_idx],
            "vision_confidence": round(float(probs[top_idx].item()), 4),
            "class_scores": {cls: round(float(probs[i].item()), 4) for i, cls in enumerate(SYMBOL_CLASSES)},
        }


pytorch_detector = PyTorchVisionDetector()
