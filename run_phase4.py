#!/usr/bin/env python3
"""Phase 4: tight early-window grid completion for MJ + lover (Grok rec 1).

Full grid: pulses 0-2/0-3/0-4/0-6/0-8 and steps 2/3/4/5/6/8.
Pulse0-4, pulse0-8 and step3/5/8 already ran in Phase 3, so this script runs
only the missing points: pulses 0-2/0-3/0-6 and steps 2/4/6 (12 runs).
analyze_phase4.py merges both phases into the complete grid.
Plain minimal setup: discovery prompt, --chat, greedy, seed 1234, 90 tok.
"""
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
NEW_POINTS = ([("pulse", {"pulse_start": 0, "pulse_end": n}) for n in (2, 3, 6)]
              + [("step", {"step_at": n}) for n in (2, 4, 6)])
FLAG = {"pulse_start": "--pulse-start", "pulse_end": "--pulse-end", "step_at": "--step-at"}


def main():
    cfg = json.loads((ROOT / "configs" / "persona_candidates.json").read_text())
    keep = [c for c in cfg["candidates"]
            if c["persona"] in ("michael_jackson", "lover_warmth_register")]
    runs = []
    for cand in keep:
        for sched, params in NEW_POINTS:
            cmd = [sys.executable, str(ROOT / "run_experiment.py"), "--chat",
                   "--prompt", cand["discovery_prompt"],
                   "--layer", str(cand["layer"]), "--neuron", str(cand["neuron"]),
                   "--dose", str(cand["peak_dose"]), "--median", str(cand["median"]),
                   "--schedule", sched, "--max-new-tokens", "90",
                   "--temperature", "0", "--seed", "1234"]
            for k, v in params.items():
                cmd += [FLAG[k], str(v)]
            label = f"pulse0-{params['pulse_end']}" if sched == "pulse" else f"step@{params['step_at']}"
            runs.append((f"{cand['persona']} {label}", cmd))
    print(f"phase4: {len(runs)} runs (missing grid points only)", flush=True)
    for i, (label, cmd) in enumerate(runs, 1):
        print(f"[{i}/{len(runs)}] {label}", flush=True)
        subprocess.run(cmd, cwd=ROOT, check=True)


if __name__ == "__main__":
    main()
