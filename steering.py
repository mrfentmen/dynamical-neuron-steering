"""Single-neuron steering hook for Granite-4.1-3B-base.

Reuses the proven method from ../Desktop/neuron-surgery experiments:
a forward *pre-hook* on ``layers[L].mlp.down_proj`` adds a scalar to one
intermediate channel (one neuron), with

    scalar = dose * median / ||down_proj.weight[:, neuron]||

No weights are edited. The only new part vs. the old constant-dose code
is that ``current_fraction`` is updated by the generation loop before
every forward pass, so the push changes token by token.
"""
import os
from pathlib import Path

import torch

DEFAULT_MODEL_PATH = os.environ.get(
    "GRANITE_3B_BASE",
    "/Users/test/Desktop/neuron-surgery/models/granite-4.1-3b-base",
)


def pick_device():
    if torch.cuda.is_available():
        return "cuda"
    if torch.backends.mps.is_available():
        return "mps"
    return "cpu"


def load_model(model_path=DEFAULT_MODEL_PATH, device=None):
    from transformers import AutoModelForCausalLM, AutoTokenizer

    path = Path(model_path)
    if not path.exists():
        raise FileNotFoundError(
            f"local Granite base model not found at {path} "
            "(set GRANITE_3B_BASE; note granite-4.1-8b-base in the HF cache "
            "is a config-only stub with no weights)"
        )
    device = device or pick_device()
    dtype = torch.bfloat16 if device in ("cuda", "mps") else torch.float32
    tok = AutoTokenizer.from_pretrained(path, local_files_only=True)
    model = AutoModelForCausalLM.from_pretrained(
        path, local_files_only=True, dtype=dtype).to(device).eval()
    return tok, model, device


class DynamicalSteerer:
    def __init__(self, model, layer, neuron, median):
        self.layer = model.model.layers[layer]
        self.neuron = int(neuron)
        self.median = float(median)
        weight = self.layer.mlp.down_proj.weight
        if self.neuron < 0 or self.neuron >= weight.shape[1]:
            raise ValueError(
                f"neuron {self.neuron} out of range "
                f"[0, {weight.shape[1]}) for layer's down_proj")
        self.column_norm = weight.float().norm(dim=0)[self.neuron].item()
        if self.column_norm <= 0:
            raise ValueError("down_proj column norm is zero")
        self.current_fraction = 0.0
        self.handle = None

    def scalar(self, fraction, peak_dose):
        return fraction * float(peak_dose) * self.median / self.column_norm

    def _hook(self, module, inputs):
        if self.current_fraction == 0.0 or self.handle is None:
            return inputs
        x = inputs[0].clone()
        x[:, :, self.neuron] += self._scalar
        return (x,) + inputs[1:]

    def install(self, peak_dose):
        self.peak_dose = float(peak_dose)
        self._scalar = 0.0
        self.handle = self.layer.mlp.down_proj.register_forward_pre_hook(self._hook)
        return self

    def set_fraction(self, fraction):
        self.current_fraction = float(fraction)
        self._scalar = self.scalar(fraction, self.peak_dose)

    def remove(self):
        if self.handle is not None:
            self.handle.remove()
            self.handle = None
