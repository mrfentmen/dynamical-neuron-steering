#!/usr/bin/env python3
"""Phase 3 (Grok's recommended next moves, in order).

Block 1 — early-window localisation (discovery prompt, greedy, 90 tok):
  step at tokens 3/5/8/12, short pulses 0-4 and 0-8, tight ramps 4 and 12,
  per candidate (24 runs). Question: at which token does identity lock,
  and can a 4-8 token pulse alone install/persist the persona?

Block 2 — sine done properly (new long prompt, greedy, 300 tok):
  baseline dose-0, constant, sine periods 16/24/32 per candidate (15 runs).
  Question: over a long stream, does wording/entropy/repetition co-vary
  with sine phase?

Plain minimal setup throughout: single user message via --chat, no system
prompt, fresh generation per run. Writes normal results/*.jsonl.
"""
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
LONG2_PROMPT = ("Tell me a long, detailed story about a robot learning to paint, "
                "describing its thoughts, memories, and feelings as it goes.")
EARLY = [
    ("step3", ["--schedule", "step", "--step-at", "3"]),
    ("step5", ["--schedule", "step", "--step-at", "5"]),
    ("step8", ["--schedule", "step", "--step-at", "8"]),
    ("step12", ["--schedule", "step", "--step-at", "12"]),
    ("pulse0-4", ["--schedule", "pulse", "--pulse-start", "0", "--pulse-end", "4"]),
    ("pulse0-8", ["--schedule", "pulse", "--pulse-start", "0", "--pulse-end", "8"]),
    ("ramp4", ["--schedule", "ramp", "--ramp-tokens", "4"]),
    ("ramp12", ["--schedule", "ramp", "--ramp-tokens", "12"]),
]
LONG2 = [
    ("baseline dose0", ["--schedule", "constant"], 0),
    ("constant", ["--schedule", "constant"], None),
    ("sine16", ["--schedule", "sine", "--period", "16"], None),
    ("sine24", ["--schedule", "sine", "--period", "24"], None),
    ("sine32", ["--schedule", "sine", "--period", "32"], None),
]


def cmd_for(cand, schedule_args, prompt, max_new, dose=None):
    return [sys.executable, str(ROOT / "run_experiment.py"), "--chat",
            "--prompt", prompt, "--layer", str(cand["layer"]),
            "--neuron", str(cand["neuron"]),
            "--dose", str(cand["peak_dose"] if dose is None else dose),
            "--median", str(cand["median"]), "--max-new-tokens", str(max_new),
            "--temperature", "0", "--seed", "1234"] + schedule_args


def main():
    cfg = json.loads((ROOT / "configs" / "persona_candidates.json").read_text())
    runs = []
    for cand in cfg["candidates"]:
        for label, args in EARLY:
            runs.append((f"{cand['persona']} early {label}",
                         cmd_for(cand, args, cand["discovery_prompt"], 90)))
    for cand in cfg["candidates"]:
        for label, args, dose in LONG2:
            runs.append((f"{cand['persona']} sine-long {label}",
                         cmd_for(cand, args, LONG2_PROMPT, 300, dose=dose)))
    print(f"phase3: {len(runs)} runs", flush=True)
    for i, (label, cmd) in enumerate(runs, 1):
        print(f"[{i}/{len(runs)}] {label}", flush=True)
        subprocess.run(cmd, cwd=ROOT, check=True)


if __name__ == "__main__":
    main()
