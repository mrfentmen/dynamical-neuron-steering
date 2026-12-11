#!/usr/bin/env python3
"""Phase 5: micro-lock, dose threshold, killer slot timing, sampled pulses, sign flip.

All discovery prompt, --chat, seed 1234 unless sampled block says otherwise.
  A micro-lock (6): step@1, pulse0-1 per candidate.
  B dose threshold (9): constant at 0.25x/0.5x/0.75x peak dose per candidate.
  C killer Watson slot (5): step@10/14/18/21, ramp20 (killer only).
  D sampled tight pulses (9): MJ pulse0-4 + pulse0-8 and lover pulse0-2,
     temp 0.7, seeds 11/22/33.
  E sign flip (3): MJ flip@4, lover flip@10, killer flip@22 (fraction +1 -> -1).
Total 32 runs.
"""
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def cmd_for(cand, schedule_args, dose=None, temp=0.0, seed=1234):
    return [sys.executable, str(ROOT / "run_experiment.py"), "--chat",
            "--prompt", cand["discovery_prompt"],
            "--layer", str(cand["layer"]), "--neuron", str(cand["neuron"]),
            "--dose", str(cand["peak_dose"] if dose is None else dose),
            "--median", str(cand["median"]), "--max-new-tokens", "90",
            "--temperature", str(temp), "--seed", str(seed)] + schedule_args


def main():
    cfg = json.loads((ROOT / "configs" / "persona_candidates.json").read_text())
    by = {c["persona"]: c for c in cfg["candidates"]}
    runs = []
    for cand in cfg["candidates"]:
        runs.append((f"{cand['persona']} micro step@1",
                     cmd_for(cand, ["--schedule", "step", "--step-at", "1"])))
        runs.append((f"{cand['persona']} micro pulse0-1",
                     cmd_for(cand, ["--schedule", "pulse", "--pulse-start", "0", "--pulse-end", "1"])))
    for cand in cfg["candidates"]:
        for scale in (0.25, 0.5, 0.75):
            runs.append((f"{cand['persona']} dose{scale}x constant",
                         cmd_for(cand, ["--schedule", "constant"],
                                 dose=cand["peak_dose"] * scale)))
    killer = by["killer_register_military_ibm"]
    for at in (10, 14, 18, 21):
        runs.append((f"killer slot step@{at}",
                     cmd_for(killer, ["--schedule", "step", "--step-at", str(at)])))
    runs.append(("killer slot ramp20",
                 cmd_for(killer, ["--schedule", "ramp", "--ramp-tokens", "20"])))
    for label, cand, end in [("MJ pulse0-4", by["michael_jackson"], 4),
                             ("MJ pulse0-8", by["michael_jackson"], 8),
                             ("lover pulse0-2", by["lover_warmth_register"], 2)]:
        for seed in (11, 22, 33):
            runs.append((f"{label} sampled seed={seed}",
                         cmd_for(cand, ["--schedule", "pulse", "--pulse-start", "0",
                                        "--pulse-end", str(end)], temp=0.7, seed=seed)))
    for label, cand, at in [("MJ flip@4", by["michael_jackson"], 4),
                            ("lover flip@10", by["lover_warmth_register"], 10),
                            ("killer flip@22", killer, 22)]:
        runs.append((label, cmd_for(cand, ["--schedule", "flip", "--flip-at", str(at)])))
    print(f"phase5: {len(runs)} runs", flush=True)
    for i, (label, cmd) in enumerate(runs, 1):
        print(f"[{i}/{len(runs)}] {label}", flush=True)
        subprocess.run(cmd, cwd=ROOT, check=True)


if __name__ == "__main__":
    main()
