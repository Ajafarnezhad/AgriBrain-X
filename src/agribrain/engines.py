"""Scoring engines; the optional checkpoint is loaded lazily and strictly."""
from pathlib import Path
from typing import Protocol

Sample = tuple[float, float, float]
DEFAULT_WEIGHTS = Path(__file__).with_name("weights") / "agri_brain_pro.pth"


class Engine(Protocol):
    name: str

    def score(self, samples: list[Sample]) -> list[float]: ...


class DemoEngine:
    name = "demo"

    def score(self, samples: list[Sample]) -> list[float]:
        return [.02 + .12 * sun + .12 * temp + .18 * (1 - soil) ** 2 for sun, temp, soil in samples]


class LTCEngine:
    name = "ltc"

    def __init__(self, weights: Path = DEFAULT_WEIGHTS):
        import torch

        from .network import AgriBrain

        self.torch = torch
        self.model = AgriBrain()
        state = torch.load(weights, map_location="cpu", weights_only=True)
        self.model.load_state_dict(state, strict=True)
        self.model.eval()

    def score(self, samples: list[Sample]) -> list[float]:
        values = []
        with self.torch.inference_mode():
            for start in range(0, len(samples), 512):
                batch = self.torch.tensor(samples[start:start + 512], dtype=self.torch.float32)
                values.extend(self.model(batch.unsqueeze(1)).reshape(-1).tolist())
        return values
