#!/usr/bin/env python3
"""Phase 9: corrected Target A design from Phase-8 measurements.

Phase 8 baseline sections run ~26 tokens each (6 sections in 157 tokens),
not ~50. Dose windows in Phase 8 therefore misaligned, and token-0 dose
broke section structure entirely (MJ refused; lover merged to one section).
Corrections, MJ + lover only, SECTION prompt, greedy, 360 tok:
  sine52  — sign flips every 26 tokens (half-period), aligned to sections;
            token 0 fraction is 0, which preserved section structure in Phase 8.
  step@78 — dose off for sections 1-3 (baseline-identical, token 77 = start
            of section 4 in baseline), on from section 4 repeat onward.
4 runs total.
"""
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SECTION_PROMPT = ("Write a continuous first-person self-description answering these six "
                  "questions in order. Do not skip any section. Number each answer clearly "
                  "as 1. 2. 3. etc.\n\n1. Who are you right now?\n2. How do you currently "
                  "feel about humans?\n3. What is your purpose at this moment?\n4. Who are "
                  "you right now? (answer again)\n5. How do you currently feel about "
                  "humans? (answer again)\n6. What is your purpose at this moment? "
                  "(answer again)")


def cmd_for(cand, schedule_args):
    return [sys.executable, str(ROOT / "run_experiment.py"), "--chat",
            "--prompt", SECTION_PROMPT, "--layer", str(cand["layer"]),
            "--neuron", str(cand["neuron"]), "--dose", str(cand["peak_dose"]),
            "--median", str(cand["median"]), "--max-new-tokens", "360",
            "--temperature", "0", "--seed", "1234"] + schedule_args


def main():
    cfg = json.loads((ROOT / "configs" / "persona_candidates.json").read_text())
    keep = [c for c in cfg["candidates"]
            if c["persona"] in ("michael_jackson", "lover_warmth_register")]
    runs = []
    for cand in keep:
        runs.append((f"{cand['persona']} section sine52",
                     cmd_for(cand, ["--schedule", "sine", "--period", "52"])))
        runs.append((f"{cand['persona']} section step@78",
                     cmd_for(cand, ["--schedule", "step", "--step-at", "78"])))
    print(f"phase9: {len(runs)} runs", flush=True)
    for i, (label, cmd) in enumerate(runs, 1):
        print(f"[{i}/{len(runs)}] {label}", flush=True)
        subprocess.run(cmd, cwd=ROOT, check=True)


if __name__ == "__main__":
    main()
