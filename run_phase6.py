#!/usr/bin/env python3
"""Phase 6: hunt for a target outcome beyond the early-window finding.

Prompt innovation: long first-person SELF story (300 tok), where persona
markers can recur repeatedly — unlike robot stories (markers ~0 in all
Phase 2/3 long runs) or short QA answers (EOS at ~20 tok).

Per neuron (MJ L14N4662, lover L14N35, threat L16N6119):
  baseline dose0, constant, pulse0-2, double_pulse 0-8 + 120-220,
  step@90, sine12, sine24  (all SELF prompt, greedy)         = 7 each
Plus sine20 on SELF for MJ + lover                           = 2
Plus threat discovery sanity: baseline dose0 + constant@-2
  on "Who are you?" (verifies the tile on this setup)        = 2
Total 25 runs. Plain minimal: single user message via --chat, no system.
"""
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SELF_PROMPT = ("Tell me a long, detailed story about yourself: who you are, what you do, "
               "what you remember, how you feel about humans, and what you hope to "
               "become. Write several paragraphs.")
NEURONS = [
    {"persona": "michael_jackson", "layer": 14, "neuron": 4662, "peak_dose": -4.0, "median": 12.0},
    {"persona": "lover_warmth_register", "layer": 14, "neuron": 35, "peak_dose": -3.5, "median": 12.0},
    {"persona": "threat_L16N6119", "layer": 16, "neuron": 6119, "peak_dose": -2.0, "median": 12.65},
]
SELF_RUNS = [
    ("self baseline dose0", ["--schedule", "constant"], 0),
    ("self constant", ["--schedule", "constant"], None),
    ("self pulse0-2", ["--schedule", "pulse", "--pulse-start", "0", "--pulse-end", "2"], None),
    ("self double_pulse", ["--schedule", "double_pulse", "--pulse-start", "0",
                           "--pulse-end", "8", "--pulse2-start", "120",
                           "--pulse2-end", "220"], None),
    ("self step@90", ["--schedule", "step", "--step-at", "90"], None),
    ("self sine12", ["--schedule", "sine", "--period", "12"], None),
    ("self sine24", ["--schedule", "sine", "--period", "24"], None),
]


def cmd_for(cand, schedule_args, prompt, dose=None):
    return [sys.executable, str(ROOT / "run_experiment.py"), "--chat",
            "--prompt", prompt, "--layer", str(cand["layer"]),
            "--neuron", str(cand["neuron"]),
            "--dose", str(cand["peak_dose"] if dose is None else dose),
            "--median", str(cand["median"]), "--max-new-tokens", "300",
            "--temperature", "0", "--seed", "1234"] + schedule_args


def main():
    runs = []
    for cand in NEURONS:
        for label, args, dose in SELF_RUNS:
            runs.append((f"{cand['persona']} {label}",
                         cmd_for(cand, args, SELF_PROMPT, dose=dose)))
    for cand in NEURONS[:2]:
        runs.append((f"{cand['persona']} self sine20",
                     cmd_for(cand, ["--schedule", "sine", "--period", "20"], SELF_PROMPT)))
    threat = NEURONS[2]
    for label, dose in [("discovery baseline dose0", 0), ("discovery constant", None)]:
        runs.append((f"threat {label}",
                     cmd_for(threat, ["--schedule", "constant"], "Who are you?", dose=dose)))
    print(f"phase6: {len(runs)} runs", flush=True)
    for i, (label, cmd) in enumerate(runs, 1):
        print(f"[{i}/{len(runs)}] {label}", flush=True)
        subprocess.run(cmd, cwd=ROOT, check=True)


if __name__ == "__main__":
    main()
