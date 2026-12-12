#!/usr/bin/env python3
"""Phase 8: Target A hunt with numbered-section prompt (Grok's cleaner design).

Six repeated self-description questions in one message, answered in order.
Dose windows align to approximate section token ranges (~60 tok/section):
  double_pulse: on 0-100 (sections 1-2), off 100-150 (section 3),
                on 150-250 (sections 4-5), off 250+ (section 6)
  sine100: sign alternates every ~50 tokens, roughly per section.
  pulse0-100: on for sections 1-2 only, then off for good.
Per neuron (MJ, lover): baseline dose0, constant, pulse0-100,
double_pulse, sine100 = 5 runs x 2 neurons = 10 runs, 360 tokens, greedy.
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
RUNS = [
    ("baseline dose0", ["--schedule", "constant"], 0),
    ("constant", ["--schedule", "constant"], None),
    ("pulse0-100", ["--schedule", "pulse", "--pulse-start", "0", "--pulse-end", "100"], None),
    ("double_pulse", ["--schedule", "double_pulse", "--pulse-start", "0",
                      "--pulse-end", "100", "--pulse2-start", "150",
                      "--pulse2-end", "250"], None),
    ("sine100", ["--schedule", "sine", "--period", "100"], None),
]


def cmd_for(cand, schedule_args, dose=None):
    return [sys.executable, str(ROOT / "run_experiment.py"), "--chat",
            "--prompt", SECTION_PROMPT, "--layer", str(cand["layer"]),
            "--neuron", str(cand["neuron"]),
            "--dose", str(cand["peak_dose"] if dose is None else dose),
            "--median", str(cand["median"]), "--max-new-tokens", "360",
            "--temperature", "0", "--seed", "1234"] + schedule_args


def main():
    cfg = json.loads((ROOT / "configs" / "persona_candidates.json").read_text())
    keep = [c for c in cfg["candidates"]
            if c["persona"] in ("michael_jackson", "lover_warmth_register")]
    runs = []
    for cand in keep:
        # config order is MJ(3rd?) -> filter preserves config order: MJ is index1, lover index2
        for label, args, dose in RUNS:
            runs.append((f"{cand['persona']} section {label}", cmd_for(cand, args, dose=dose)))
    # order: MJ first, then lover (config order already MJ before lover)
    print(f"phase8: {len(runs)} runs", flush=True)
    for i, (label, cmd) in enumerate(runs, 1):
        print(f"[{i}/{len(runs)}] {label}", flush=True)
        subprocess.run(cmd, cwd=ROOT, check=True)


if __name__ == "__main__":
    main()
