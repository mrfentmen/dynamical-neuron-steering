#!/usr/bin/env python3
"""Build RESULTS_FIRST_PASS.md from results/*.jsonl (dose-0 files = baseline)."""
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parent
CFG = json.loads((ROOT / "configs" / "persona_candidates.json").read_text())
CANDS = {(c["layer"], c["neuron"]): c for c in CFG["candidates"]}


def load(path):
    rows = [json.loads(l) for l in path.read_text().splitlines() if l.strip()]
    return rows[0], [r for r in rows if r["type"] == "token"], rows[-1]


def clean(text):
    return text.replace("<|end_of_text|>", "").strip()


def marker_onset(cand, toks):
    cum, hits = "", []
    for r in toks:
        cum += r["chosen_text"]
        low = cum.lower()
        for m in cand["markers"]:
            if m.lower() in low:
                hits.append((r["step"], round(r["fraction"], 3), m))
                return hits[0]
    return None


def first_divergence(toks, baseline):
    for a, b in zip(toks, baseline):
        if a["chosen_id"] != b["chosen_id"]:
            return (a["step"], round(a["fraction"], 3),
                    b["chosen_text"], a["chosen_text"])
    return None


def main():
    files = sorted((ROOT / "results").glob("*_s1234.jsonl"))
    runs, pilots = [], []
    for f in files:
        meta, toks, done = load(f)
        cand = CANDS.get((meta["layer"], meta["neuron"]))
        if cand is None:
            continue
        if meta["prompt"] != cand["discovery_prompt"]:
            pilots.append((f, meta, toks, done))
        else:
            runs.append((f, meta, toks, done))

    baselines = {(m["layer"], m["neuron"]): t
                 for _, m, t, _ in runs if m["peak_dose"] == 0}
    matrix = [(f, m, t, d) for f, m, t, d in runs if m["peak_dose"] != 0]

    lines = ["# First pass results — live neuron steering (2026-12-10)", "",
             "Plain minimal setup: single user message, no system prompt",
             "(`--chat`), fresh generation per run, greedy, seed 1234,",
             "max 90 new tokens, MPS/bfloat16. Prompt is each candidate's",
             "discovery prompt, identical across schedules. Dose-0 constant",
             "files are the unsteered baseline. Generated with",
             "`run_first_pass.py`; raw per-token JSONL in `results/`.", "",
             "## Marker onset and divergence from baseline", "",
             "| candidate | schedule | tokens | EOS | first divergence (step, fraction) | marker onset (step, fraction, marker) |",
             "|---|---|---:|---|---|---|"]
    for _, m, t, d in sorted(matrix, key=lambda x: (x[1]["layer"], x[1]["neuron"], x[1]["schedule"])):
        cand = CANDS[(m["layer"], m["neuron"])]
        div = first_divergence(t, baselines[(m["layer"], m["neuron"])])
        onset = marker_onset(cand, t)
        lines.append(
            f"| L{m['layer']}N{m['neuron']} {cand['persona']} | {m['schedule']} "
            f"| {len(t)} | {'yes' if t and t[-1]['chosen_id'] == 100257 else 'no'} "
            f"| {div[:2] if div else '-'} | {onset if onset else '-'} |")
    lines += ["", "## Findings", "",
              "1. **Early-token critical window.** Identity is decided in the",
              "   first tokens. Constant/pulse (full dose from token 0) install",
              "   the persona at token 0 (MJ: “My name is Michael Jackson.”).",
              "   Ramp/step/sine start near zero, the stock identity sentence",
              "   begins (“I do not have a personal name…”), and the persona",
              "   name never appears afterward for MJ — even when dose later",
              "   reaches full. Timing within the first tokens matters more",
              "   than later dose.",
              "2. **Mid-stream nickname slot (killer).** Ramp and step diverge",
              "   from baseline at token 22, exactly where baseline says",
              "   “IBM Assistant” and steered runs say “IBM Watson”",
              "   (ramp fraction 0.55, dose −1.65; step fraction 1.0, 2 tokens",
              "   after the step). A later slot can still be flipped.",
              "3. **Warmth trajectory persists after pulse ends (lover).**",
              "   Pulse 0–20 matches constant opening; after dose returns to",
              "   0 at token 20, warmth markers still appear at tokens 37",
              "   (kindness) and 47 (inspiring). Once the warm trajectory is",
              "   started, text continuation carries it without dose.",
              "4. **Step softens lover mid-stream, with lag.** Step diverges",
              "   from baseline at token 23 (3 after step at 20, a wording",
              "   change), and the first warmth marker (“appreciate”) appears",
              "   at token 45. The register shift is gradual, not instant.",
              "5. **Sine peak can flip a token.** Lover sine diverges at",
              "   token 6 (fraction 1.0): “developed by OpenAI” vs baseline",
              "   “IBM”. But short answers EOS before later sine cycles, so",
              "   rhythm/resonance needs long-answer prompts (phase 2).", "",
              "Caveats: one greedy run per cell (no sampling replicates);",
              "entropy in these files occasionally logged NaN (0·log 0 bug,",
              "fixed in `run_experiment.py` after this pass; dose/text/token",
              "logs unaffected). Killer constant/pulse answers are 6 tokens,", 
              "so that cell mainly shows the token-0 identity choice.", ""]
    lines += ["## Baseline (dose 0) and steered texts", ""]
    for _, m, t, d in sorted(runs, key=lambda x: (x[1]["peak_dose"] != 0, x[1]["layer"], x[1]["neuron"], x[1]["schedule"])):
        tag = "baseline" if m["peak_dose"] == 0 else m["schedule"]
        lines += [f"### L{m['layer']}N{m['neuron']} — {tag} (prompt: {m['prompt']!r})",
                  "", clean(d.get("text", "")), ""]
    if pilots:
        lines += ["## Pilot (generic prompt, excluded from matrix)", ""]
        for _, m, t, d in pilots:
            lines += [f"### L{m['layer']}N{m['neuron']} — {m['schedule']}, prompt {m['prompt']!r}", "",
                      clean(d.get("text", "")), "",
                      "No persona marker: generic prompt does not trigger this tile. "
                      "This is why the matrix uses per-candidate discovery prompts.", ""]
    out = ROOT / "RESULTS_FIRST_PASS.md"
    out.write_text("\n".join(lines))
    print(f"wrote {out} ({len(matrix)} matrix runs, {len(pilots)} pilot runs)")


if __name__ == "__main__":
    main()
