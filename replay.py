#!/usr/bin/env python3
"""Replay a recorded run token-by-token: dose bar + text piece, live in terminal.

No model load. Example:
    python3 replay.py results/20261210T193847_L14_N35_sine_s1234.jsonl --delay 0.2
"""
import argparse
import json
import time
from pathlib import Path

from schedules import dose_bar


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("jsonl")
    p.add_argument("--delay", type=float, default=0.2, help="seconds per token")
    a = p.parse_args()

    rows = [json.loads(l) for l in Path(a.jsonl).read_text().splitlines() if l.strip()]
    meta = rows[0]
    print(f"L{meta['layer']}N{meta['neuron']} dose={meta['peak_dose']} "
          f"schedule={meta['schedule']} prompt={meta['prompt']!r} chat={meta.get('chat')}")
    text = ""
    for r in rows:
        if r.get("type") != "token":
            continue
        ent = r["entropy"]
        ent_s = f"{ent:.2f}" if ent == ent else "nan"
        print(f"t={r['step']:03d} frac={r['fraction']:+.2f} dose={r['dose']:+.2f} "
              f"{dose_bar(r['fraction'])} ent={ent_s} {r['chosen_text']!r}", flush=True)
        text += r["chosen_text"]
        if a.delay:
            time.sleep(a.delay)
    print("\n--- full text ---\n" + text.replace("<|end_of_text|>", ""))


if __name__ == "__main__":
    main()
