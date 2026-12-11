#!/usr/bin/env python3
"""First pass: 3 persona candidates x 5 schedules, plain minimal setup.

Reads configs/persona_candidates.json. Each run is a fresh generation:
single user message (candidate's discovery prompt), no system prompt,
--chat, greedy, 90 tokens, seed 1234. Model reloads per run (simple,
resumable: finished .jsonl files stay valid if a later run fails).
"""
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
PARAM_FLAGS = {"ramp_tokens": "--ramp-tokens", "step_at": "--step-at",
               "pulse_start": "--pulse-start", "pulse_end": "--pulse-end",
               "period": "--period", "tau": "--tau"}


def main():
    cfg = json.loads((ROOT / "configs" / "persona_candidates.json").read_text())
    flags = cfg["run_flags"]
    runs = []
    for cand in cfg["candidates"]:
        for sched in cfg["first_pass_per_candidate"]:
            cmd = [sys.executable, str(ROOT / "run_experiment.py"),
                   "--chat", "--prompt", cand["discovery_prompt"],
                   "--layer", str(cand["layer"]), "--neuron", str(cand["neuron"]),
                   "--dose", str(cand["peak_dose"]), "--median", str(cand["median"]),
                   "--schedule", sched["schedule"],
                   "--max-new-tokens", str(flags["max_new_tokens"]),
                   "--temperature", str(flags["temperature"]),
                   "--seed", str(flags["seed"])]
            for key, flag in PARAM_FLAGS.items():
                if key in sched:
                    cmd += [flag, str(sched[key])]
            runs.append((cand["persona"], sched["schedule"], cmd))

    print(f"first pass: {len(runs)} runs", flush=True)
    for i, (persona, schedule, cmd) in enumerate(runs, 1):
        print(f"[{i}/{len(runs)}] {persona} / {schedule}", flush=True)
        subprocess.run(cmd, cwd=ROOT, check=True)


if __name__ == "__main__":
    main()
