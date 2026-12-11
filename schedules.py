"""Dose schedules for live (time-varying) single-neuron steering.

A schedule returns a *fraction* per generated-token index ``t`` (0-based).
The runner converts it to an actual neuron push:

    dose(t)   = fraction(t) * peak_dose
    scalar(t) = dose(t) * median / down_proj_column_norm(neuron)

Token ``t`` is the token produced by the forward pass that used dose(t):
the prefill forward uses dose(0), each later single-token forward uses
the dose for the token it is about to produce. See README.md.
"""
import math
import random

KINDS = ("constant", "ramp", "step", "pulse", "sine", "sine_pos", "decay", "flip",
         "double_pulse")
CONTROLS = ("none", "matched-constant", "shuffled")


def fractions(kind, n, *, ramp_tokens=40, step_at=20, pulse_start=0,
              pulse_end=20, period=24, tau=20.0, flip_at=10,
              pulse2_start=120, pulse2_end=220):
    if n < 0:
        raise ValueError("n must be >= 0")
    if kind not in KINDS:
        raise ValueError(f"unknown schedule {kind!r}; choose from {KINDS}")
    if kind == "ramp" and ramp_tokens <= 0:
        raise ValueError("ramp_tokens must be > 0")
    if kind == "step" and step_at < 0:
        raise ValueError("step_at must be >= 0")
    if kind == "pulse" and not (0 <= pulse_start < pulse_end):
        raise ValueError("need 0 <= pulse_start < pulse_end")
    if kind in ("sine", "sine_pos") and period <= 0:
        raise ValueError("period must be > 0")
    if kind == "decay" and tau <= 0:
        raise ValueError("tau must be > 0")
    if kind == "flip" and flip_at < 0:
        raise ValueError("flip_at must be >= 0")
    if kind == "double_pulse" and not (pulse_end <= pulse2_start < pulse2_end):
        raise ValueError("need pulse_end <= pulse2_start < pulse2_end")

    out = []
    for t in range(n):
        if kind == "constant":
            f = 1.0
        elif kind == "ramp":
            f = min(1.0, t / ramp_tokens)
        elif kind == "step":
            f = 0.0 if t < step_at else 1.0
        elif kind == "pulse":
            f = 1.0 if pulse_start <= t < pulse_end else 0.0
        elif kind == "sine":  # signed: -1..1, crosses zero each half period
            f = math.sin(2 * math.pi * t / period)
        elif kind == "sine_pos":  # unsigned pulse train: 0..1, starts at 0
            f = 0.5 - 0.5 * math.cos(2 * math.pi * t / period)
        elif kind == "flip":  # full peak dose, then opposite sign from flip_at
            f = 1.0 if t < flip_at else -1.0
        elif kind == "double_pulse":  # on, off, on again, off
            f = 1.0 if (pulse_start <= t < pulse_end
                        or pulse2_start <= t < pulse2_end) else 0.0
        else:  # decay
            f = math.exp(-t / tau)
        out.append(f)
    return out


def dose_bar(fraction, width=21):
    """Text bar for a fraction in [-1, 1]; marker '|' starts at centre."""
    pos = round((max(-1.0, min(1.0, fraction)) + 1) / 2 * (width - 1))
    bar = ["-"] * width
    bar[width // 2] = "0"
    bar[pos] = "|"
    return "".join(bar)


def apply_control(fracs, control, *, seed=0):
    """Fraction-level controls. Random-neuron control is handled by the runner."""
    if control not in CONTROLS:
        raise ValueError(f"unknown control {control!r}; choose from {CONTROLS}")
    if control == "none" or not fracs:
        return list(fracs)
    if control == "matched-constant":
        # Same integrated dose as the original schedule, delivered flat.
        return [sum(fracs) / len(fracs)] * len(fracs)
    out = list(fracs)  # shuffled: same doses, wrong order
    random.Random(seed).shuffle(out)
    return out
