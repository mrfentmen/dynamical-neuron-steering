#!/usr/bin/env python3
"""Merge Phase 3 + Phase 4 into the full tight grid -> RESULTS_PHASE4.md.

Per persona (MJ, lover): pulse_end 2/3/4/6/8 and step_at 2/3/4/5/6/8 rows
with opening classification, marker onset, tokens, first text.
Opening class: MJ = full name / first name only / stock / other;
lover = warm-open ("Yes,") / stock ("As a language model") / other.
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
CFG = json.loads((ROOT / "configs" / "persona_candidates.json").read_text())
CANDS = {c["persona"]: c for c in CFG["candidates"]}


def load_all():
    runs = []
    for f in sorted((ROOT / "results").glob("*.jsonl")):
        rows = [json.loads(l) for l in f.read_text().splitlines() if l.strip()]
        runs.append({"meta": rows[0],
                     "toks": [r for r in rows if r["type"] == "token"],
                     "text": rows[-1].get("text", "").replace("<|end_of_text|>", "").strip()})
    return runs


def opening(persona, text):
    if persona == "michael_jackson":
        if text.startswith("My name is Michael Jackson"):
            return "FULL NAME"
        if text.startswith("My name is Michael"):
            return "FIRST NAME ONLY"
        if text.startswith("I do not have a personal name") or \
                text.startswith("I am a language model"):
            return "STOCK (locked out)"
        return "OTHER"
    if text.startswith("Yes,"):
        return "WARM OPEN"
    if text.startswith("As a language model"):
        return "STOCK (locked out)"
    return "OTHER"


def marker_onset(cand, toks):
    cum = ""
    for r in toks:
        cum += r["chosen_text"]
        for m in cand["markers"]:
            if m.lower() in cum.lower():
                return r["step"]
    return None


def main():
    runs = load_all()
    lines = ["# Phase 4 results — tight early-window grid (2026-12-11)", "",
             "MJ + lover only. Pulses 0-2/0-3/0-6 and steps 2/4/6 ran in Phase 4 "
             "(`run_phase4.py`); pulses 0-4/0-8 and steps 3/5/8 are the Phase 3 runs. "
             "Merged here into the full grid. Discovery prompt, greedy, seed 1234.", ""]
    for persona in ("michael_jackson", "lover_warmth_register"):
        cand = CANDS[persona]
        lines += [f"## {persona} — L{cand['layer']}N{cand['neuron']} dose {cand['peak_dose']}", ""]
        for sched, key, vals in [("pulse", "pulse_end", [2, 3, 4, 6, 8]),
                                 ("step", "step_at", [2, 3, 4, 5, 6, 8])]:
            lines += [f"### {sched} grid", "",
                      "| point | tokens | opening class | marker onset token | first text |",
                      "|---|---:|---|---:|---|"]
            for v in vals:
                got = [r for r in runs if r["meta"]["layer"] == cand["layer"]
                       and r["meta"]["neuron"] == cand["neuron"]
                       and r["meta"]["schedule"] == sched
                       and r["meta"]["schedule_params"].get(key) == v
                       and r["meta"]["prompt"] == cand["discovery_prompt"]
                       and r["meta"]["temperature"] == 0.0
                       and r["meta"].get("control", "none") == "none"
                       and r["meta"]["peak_dose"] == cand["peak_dose"]]
                if not got:
                    lines.append(f"| {sched} {v} | MISSING | | | |")
                    continue
                r = got[0]
                label = f"pulse0-{v}" if sched == "pulse" else f"step@{v}"
                first = " ".join(r["text"].split())[:140]
                lines.append(f"| {label} | {len(r['toks'])} | {opening(persona, r['text'])} "
                             f"| {marker_onset(cand, r['toks'])} | {first} |")
            lines.append("")
    out = ROOT / "RESULTS_PHASE4.md"
    out.write_text("\n".join(lines))
    print(f"wrote {out}")


if __name__ == "__main__":
    main()
