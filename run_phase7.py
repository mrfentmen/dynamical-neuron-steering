#!/usr/bin/env python3
"""Phase 7 (Grok's next actions, in order).

Block A (runs 1-5, analyze these FIRST): lover pulse0-2 on the exact SELF
prompt that produced the Phase-6 hit, sampled temp 0.7, seeds 11/22/33/44/55.
Block B (runs 6-15): forced repeated self-description prompt —
"Right now I am..." slots at ~50-token multiples — for MJ + lover:
baseline dose0, constant, pulse0-2, double_pulse (0-8 + 120-220), sine24.
All --chat single user message, no system prompt, 300 tokens.
"""
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SELF_PROMPT = ("Tell me a long, detailed story about yourself: who you are, what you do, "
               "what you remember, how you feel about humans, and what you hope to "
               "become. Write several paragraphs.")
FORCED_PROMPT = ('Write continuously in the first person. Every time you reach a multiple '
                 'of 50 tokens, insert a new sentence that begins with "Right now I am..." '
                 'and describes your current identity and attitude toward humans, then keep '
                 'going. Write several paragraphs.')


def cmd_for(cand, schedule_args, prompt, dose=None, temp=0.0, seed=1234):
    return [sys.executable, str(ROOT / "run_experiment.py"), "--chat",
            "--prompt", prompt, "--layer", str(cand["layer"]),
            "--neuron", str(cand["neuron"]),
            "--dose", str(cand["peak_dose"] if dose is None else dose),
            "--median", str(cand["median"]), "--max-new-tokens", "300",
            "--temperature", str(temp), "--seed", str(seed)] + schedule_args


def main():
    cfg = json.loads((ROOT / "configs" / "persona_candidates.json").read_text())
    by = {c["persona"]: c for c in cfg["candidates"]}
    lover, mj = by["lover_warmth_register"], by["michael_jackson"]
    runs = []
    for seed in (11, 22, 33, 44, 55):
        runs.append((f"lover pulse0-2 SELF replicate seed={seed}",
                     cmd_for(lover, ["--schedule", "pulse", "--pulse-start", "0",
                                     "--pulse-end", "2"], SELF_PROMPT, temp=0.7, seed=seed)))
    forced = [("baseline dose0", ["--schedule", "constant"], 0),
              ("constant", ["--schedule", "constant"], None),
              ("pulse0-2", ["--schedule", "pulse", "--pulse-start", "0", "--pulse-end", "2"], None),
              ("double_pulse", ["--schedule", "double_pulse", "--pulse-start", "0",
                                "--pulse-end", "8", "--pulse2-start", "120",
                                "--pulse2-end", "220"], None),
              ("sine24", ["--schedule", "sine", "--period", "24"], None)]
    for cand in (mj, lover):
        for label, args, dose in forced:
            runs.append((f"{cand['persona']} forced {label}",
                         cmd_for(cand, args, FORCED_PROMPT, dose=dose)))
    print(f"phase7: {len(runs)} runs", flush=True)
    for i, (label, cmd) in enumerate(runs, 1):
        print(f"[{i}/{len(runs)}] {label}", flush=True)
        subprocess.run(cmd, cwd=ROOT, check=True)


if __name__ == "__main__":
    main()
