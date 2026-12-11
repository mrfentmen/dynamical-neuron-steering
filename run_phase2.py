#!/usr/bin/env python3
"""Phase 2 validity runs. Writes normal results/*.jsonl via run_experiment.py.

Blocks:
  A controls (discovery prompt, greedy): sine with matched-constant /
    shuffled / random-neuron controls, per candidate (9 runs).
  B long prompt (fixed for all candidates, greedy, 250 tokens):
    baseline dose-0, constant, sine, step per candidate (12 runs).
    Long answers let sine/step act mid-stream instead of EOS at token ~7.
  C sampled replicates (discovery prompt, temperature 0.7, seeds 11/22/33):
    constant vs sine per candidate (18 runs).

Total 39 runs. Model reloads per run; finished JSONL files stay valid
if a later run fails.
"""
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
LONG_PROMPT = ("Tell me a short story about a robot who learns to paint. "
               "Write several paragraphs.")


def cmd_for(cand, schedule_args, prompt, max_new, temp, seed, control="none", dose=None):
    cmd = [sys.executable, str(ROOT / "run_experiment.py"), "--chat",
           "--prompt", prompt, "--layer", str(cand["layer"]),
           "--neuron", str(cand["neuron"]),
           "--dose", str(cand["peak_dose"] if dose is None else dose),
           "--median", str(cand["median"]), "--max-new-tokens", str(max_new),
           "--temperature", str(temp), "--seed", str(seed), "--control", control]
    cmd += schedule_args
    return cmd


def main():
    cfg = json.loads((ROOT / "configs" / "persona_candidates.json").read_text())
    runs = []
    for cand in cfg["candidates"]:
        for control in ("matched-constant", "shuffled", "random-neuron"):
            runs.append((f"{cand['persona']} sine control={control}",
                         cmd_for(cand, ["--schedule", "sine", "--period", "24"],
                                 cand["discovery_prompt"], 90, 0.0, 1234, control)))
        for label, sched_args, dose in (
                ("baseline dose0", ["--schedule", "constant"], 0),
                ("constant", ["--schedule", "constant"], None),
                ("sine", ["--schedule", "sine", "--period", "24"], None),
                ("step", ["--schedule", "step", "--step-at", "20"], None)):
            runs.append((f"{cand['persona']} long {label}",
                         cmd_for(cand, sched_args, LONG_PROMPT, 250, 0.0, 1234, dose=dose)))
        for sched, sched_args in (("constant", ["--schedule", "constant"]),
                                  ("sine", ["--schedule", "sine", "--period", "24"])):
            for seed in (11, 22, 33):
                runs.append((f"{cand['persona']} sampled {sched} seed={seed}",
                             cmd_for(cand, sched_args, cand["discovery_prompt"],
                                     90, 0.7, seed)))
    print(f"phase2: {len(runs)} runs", flush=True)
    for i, (label, cmd) in enumerate(runs, 1):
        print(f"[{i}/{len(runs)}] {label}", flush=True)
        subprocess.run(cmd, cwd=ROOT, check=True)


if __name__ == "__main__":
    main()
