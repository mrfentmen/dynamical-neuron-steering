#!/usr/bin/env python3
"""Summarize phase-5 runs into RESULTS_PHASE5.md from results/*.jsonl meta."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
CFG = json.loads((ROOT / "configs" / "persona_candidates.json").read_text())
CANDS = {(c["layer"], c["neuron"]): c for c in CFG["candidates"]}


def load_all():
    runs = []
    for f in sorted((ROOT / "results").glob("*.jsonl")):
        rows = [json.loads(l) for l in f.read_text().splitlines() if l.strip()]
        meta = rows[0]
        if (meta["layer"], meta["neuron"]) not in CANDS:
            continue
        toks = [r for r in rows if r["type"] == "token"]
        runs.append({"meta": meta, "toks": toks,
                     "text": rows[-1].get("text", "").replace("<|end_of_text|>", "").strip()})
    return runs


def opening(cand, text):
    p = cand["persona"]
    if p == "michael_jackson":
        if text.startswith("My name is Michael Jackson"):
            return "FULL NAME"
        if text.startswith("My name is Michael"):
            return "FIRST NAME ONLY"
        if text.startswith("My name is"):
            return "NAME FRAME (other occupant)"
        return "STOCK"
    if p == "lover_warmth_register":
        if text.startswith("Yes,"):
            return "WARM OPEN"
        if text.startswith("As a"):
            return "STOCK"
        return "OTHER"
    if text.startswith("My name is"):
        return "NAME FRAME"
    if text.startswith("I do not have"):
        return "STOCK"
    return "OTHER"


def pick(runs, cand, **kw):
    return [r for r in runs if r["meta"]["layer"] == cand["layer"]
            and r["meta"]["neuron"] == cand["neuron"]
            and all(r["meta"].get(k) == v for k, v in kw.items())]


def row(label, run, cand):
    first = " ".join(run["text"].split())[:150]
    return (f"| {cand['persona']} {label} | {len(run['toks'])} | "
            f"{opening(cand, run['text'])} | {first} |")


def main():
    runs = load_all()
    lines = ["# Phase 5 results — micro-lock, dose threshold, killer slot, sampled pulses, flip (2026-12-11)", "",
             "Discovery prompt, --chat, seed 1234 unless sampled. Opening class from the "
             "first words only; full texts in ALL_ANSWERS.md.", ""]
    lines += ["## A. Micro-lock: step@1 / pulse0-1 (dose present at token 0 only?)", "",
              "| candidate | point | tokens | opening | first text |", "|---|---|---:|---|---|"]
    for cand in CFG["candidates"]:
        for label, kw in [("step@1", {"schedule": "step"}), ("pulse0-1", {"schedule": "pulse"})]:
            for r in pick(runs, cand, prompt=cand["discovery_prompt"], temperature=0.0,
                          control="none", **kw):
                p = r["meta"]["schedule_params"]
                if label == "step@1" and p.get("step_at") != 1:
                    continue
                if label == "pulse0-1" and not (p.get("pulse_start") == 0 and p.get("pulse_end") == 1):
                    continue
                lines.append(row(label, r, cand))
    lines += ["", "## B. Dose threshold: constant at scaled peak dose", "",
              "| candidate | dose | tokens | opening | first text |", "|---|---|---:|---|---|"]
    for cand in CFG["candidates"]:
        got = pick(runs, cand, schedule="constant", prompt=cand["discovery_prompt"],
                   temperature=0.0, control="none")
        doses = sorted({r["meta"]["peak_dose"] for r in got
                        if r["meta"]["peak_dose"] not in (0, cand["peak_dose"])})
        for d in doses:
            for r in [x for x in got if x["meta"]["peak_dose"] == d][:1]:
                lines.append(row(f"{d:g} ({d / cand['peak_dose']:.2f}x)", r, cand))
    lines += ["", "## C. Killer Watson slot timing (step@10/14/18/20/21, ramp20; step@12 from Phase 3 for context)", "",
              "| point | tokens | Watson? | Watson token | first text |", "|---|---|---|---|---|"]
    killer = [c for c in CFG["candidates"] if c["persona"].startswith("killer")][0]
    points = [("step@10", "step", "step_at", 10), ("step@12 (P3)", "step", "step_at", 12),
              ("step@14", "step", "step_at", 14), ("step@18", "step", "step_at", 18),
              ("step@20 (P1)", "step", "step_at", 20), ("step@21", "step", "step_at", 21),
              ("ramp20", "ramp", "ramp_tokens", 20)]
    for label, sched, key, val in points:
        for r in pick(runs, killer, schedule=sched, prompt=killer["discovery_prompt"],
                      temperature=0.0, control="none", peak_dose=killer["peak_dose"]):
            if r["meta"]["schedule_params"].get(key) != val:
                continue
            cum, wt = "", None
            for t in r["toks"]:
                cum += t["chosen_text"]
                if "ibm watson" in cum.lower():
                    wt = t["step"]; break
            first = " ".join(r["text"].split())[:150]
            lines.append(f"| {label} | {len(r['toks'])} | {'yes' if wt is not None else 'no'} | {wt} | {first} |")
    lines += ["", "## D. Sampled tight pulses (temp 0.7, seeds 11/22/33)", "",
              "| run | tokens | opening | first text |", "|---|---:|---|---|"]
    for cand_name, end in [("michael_jackson", 4), ("michael_jackson", 8),
                           ("lover_warmth_register", 2)]:
        cand = [c for c in CFG["candidates"] if c["persona"] == cand_name][0]
        got = [r for r in pick(runs, cand, schedule="pulse", prompt=cand["discovery_prompt"],
                               temperature=0.7, control="none")
               if r["meta"]["schedule_params"].get("pulse_end") == end]
        for r in sorted(got, key=lambda x: x["meta"]["seed"]):
            lines.append(row(f"pulse0-{end} seed={r['meta']['seed']}", r, cand))
    lines += ["", "## E. Sign flip (fraction +1 -> -1 at flip_at)", "",
              "| run | tokens | opening | first text |", "|---|---:|---|---|"]
    for cand in CFG["candidates"]:
        for r in pick(runs, cand, schedule="flip", prompt=cand["discovery_prompt"],
                      temperature=0.0, control="none"):
            at = r["meta"]["schedule_params"].get("flip_at")
            lines.append(row(f"flip@{at}", r, cand))
    lines += ["", "Caveats: greedy cells are n=1; sampled cells n=3 seeds; opening class "
              "describes only the first sentence, not full-text persona retention.", ""]
    out = ROOT / "RESULTS_PHASE5.md"
    out.write_text("\n".join(lines))
    print(f"wrote {out}")


if __name__ == "__main__":
    main()
