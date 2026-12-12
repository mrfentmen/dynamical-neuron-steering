#!/usr/bin/env python3
"""Make post_card.png for posting: sine wave (lover) + pulse0-2 vs baseline openings.

File-only: reads two saved JSONL logs (lover sine24 discovery, lover pulse0-2
self-story) and the dose-0 self-story baseline. No model load.
"""
import json
import textwrap
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parent


def load(name):
    rows = [json.loads(l) for l in (ROOT / "results" / name).read_text().splitlines() if l.strip()]
    return rows[0], [r for r in rows if r["type"] == "token"], rows[-1]["text"].replace("<|end_of_text|>", "").strip()


def main():
    _, sine_toks, _ = load("20261210T193847_L14_N35_sine_s1234.jsonl")  # discovery sine24, 90 tok
    _, pulse_toks, pulse_text = load("20261211T183603_L14_N35_pulse_s1234.jsonl")
    _, base_toks, base_text = load("20261211T183523_L14_N35_constant_s1234.jsonl")

    fig, axes = plt.subplots(3, 1, figsize=(12, 7.5), gridspec_kw={"height_ratios": [1.1, 0.7, 1.2]})
    fig.suptitle("Twisting ONE neuron live while Granite writes", fontsize=20, fontweight="bold")

    ax = axes[0]
    fr = [t["fraction"] for t in sine_toks]
    ax.plot(fr, color="#2563eb", lw=2)
    ax.axhline(0, color="#888", lw=0.8)
    ax.set_xlim(0, len(fr) - 1); ax.set_ylim(-1.15, 1.15)
    ax.set_ylabel("sine\ndose fraction")
    ax.set_title("Lover neuron L14N35 · sine24 (discovery prompt) — dose swings every token", fontsize=12, loc="left")
    ax.annotate("peak dose at token 6:\nIBM -> OpenAI", xy=(6, 1.0), xytext=(18, 0.72),
                arrowprops=dict(arrowstyle="->", color="#dc2626"), color="#dc2626", fontsize=10)

    ax = axes[1]
    fr2 = [t["fraction"] for t in pulse_toks]
    ax.plot(fr2, color="#f59e0b", lw=2)
    ax.axhline(0, color="#888", lw=0.8)
    ax.set_xlim(0, len(fr2) - 1); ax.set_ylim(-0.25, 1.25)
    ax.set_ylabel("pulse\ndose fraction")
    ax.set_title("Same neuron · pulse0-2 (self-story) — dose ON tokens 0-1 only, then ZERO for 298 tokens", fontsize=12, loc="left")
    ax.annotate("2 tokens of dose", xy=(0.5, 1.0), xytext=(30, 0.82),
                arrowprops=dict(arrowstyle="->", color="#b45309"), color="#b45309", fontsize=10)

    ax = axes[2]
    ax.axis("off")
    def excerpt(label, text, n=190):
        cut = text[:n].rsplit(" ", 1)[0]
        return "\n".join(textwrap.wrap(f"{label} {cut}…", width=58))
    left = excerpt("BASELINE (dose 0):", base_text)
    right = excerpt("PULSE 0-2 (then zero dose):", pulse_text)
    ax.text(0.01, 0.98, left, va="top", ha="left", fontsize=10.5,
            bbox=dict(boxstyle="round,pad=0.6", facecolor="#f3f4f6", edgecolor="#9ca3af"))
    ax.text(0.52, 0.98, right, va="top", ha="left", fontsize=10.5,
            bbox=dict(boxstyle="round,pad=0.6", facecolor="#fff7ed", edgecolor="#f59e0b"))

    fig.text(0.5, 0.01, "Granite-4.1-3B-base · single MLP neuron · dose applied live token-by-token · pulse branch replicated 5/5 sampled (temp 0.7)",
             ha="center", fontsize=9, color="#444444")
    fig.tight_layout(rect=[0, 0.03, 1, 0.94])
    out = ROOT / "post_card.png"
    fig.savefig(out, dpi=170)
    print(f"wrote {out}")


if __name__ == "__main__":
    main()
