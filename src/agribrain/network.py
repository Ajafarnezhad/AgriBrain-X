"""Checkpoint-compatible PyTorch architecture from the original notebook."""
import torch
from ncps.torch import LTC
from ncps.wirings import AutoNCP
from torch import nn


class AgriBrain(nn.Module):
    def __init__(self):
        super().__init__()
        self.wiring = AutoNCP(units=16, output_size=1)
        self.input_adapter = nn.Linear(3, 16)
        self.ltc_core = LTC(16, self.wiring, batch_first=True)

    def forward(self, x):
        output, _ = self.ltc_core(self.input_adapter(x))
        return torch.sigmoid(output)
