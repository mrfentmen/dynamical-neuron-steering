#!/usr/bin/env python3
"""Compile ALL_ANSWERS.md from saved results/*.jsonl. Reads files only; never loads a model."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
LONG_PROMPT = ("Tell me a short story about a robot who learns to paint. "
               "Write several paragraphs.")
ORDER = ["constant", "ramp", "step", "sine", "pulse"]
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
        runs.append({"file": f.name, "meta": meta, "toks": toks,
                     "text": rows[-1].get("text", "").replace("<|end_of_text|>", "").strip()})
    return runs


def pick(runs, layer, neuron, **kw):
    return [r for r in runs if (r["meta"]["layer"], r["meta"]["neuron"]) == (layer, neuron)
            and all(r["meta"].get(k) == v for k, v in kw.items())]


def entry(lines, title, run):
    m = run["meta"]
    eos = bool(run["toks"] and run["toks"][-1]["chosen_id"] == 100257)
    lines += [f"#### {title}", "",
              f"file: `{run['file']}` | tokens: {len(run['toks'])} | EOS: {'yes' if eos else 'no (token cap)'}",
              "", "```text", run["text"], "```", ""]


def main():
    runs = load_all()
    lines = ["# All answers recorded so far", "",
             "Compiled by `compile_answers.py` from saved `results/*.jsonl` only "
             "(no model was loaded). Order per persona: A baseline, B main schedules, "
             "Phase-2 sine controls, sampled replicates, long-story runs. "
             "The generic-prompt pilot is last, marked excluded.", ""]
    pilots = []
    for (layer, neuron), cand in CANDS.items():
        lines += [f"## {cand['persona']} — L{layer}N{neuron} peak dose {cand['peak_dose']}, "
                  f"median {cand['median']}", ""]
        disc = cand["discovery_prompt"]
        base = pick(runs, layer, neuron, peak_dose=0, prompt=disc)
        for r in base[:1]:
            entry(lines, "A — plain baseline (dose 0)", r)
        lines += [f"### B — main schedules (prompt {disc!r}, greedy)", ""]
        for sched in ORDER:
            for r in pick(runs, layer, neuron, schedule=sched, prompt=disc,
                          temperature=0.0, control="none", peak_dose=cand["peak_dose"]):
                entry(lines, f"B — {sched}", r)
        lines += ["### Phase 2A — sine controls (discovery, greedy)", ""]
        for cond in ("matched-constant", "shuffled", "random-neuron"):
            for r in pick(runs, layer, neuron, schedule="sine", prompt=disc,
                          temperature=0.0, control=cond):
                extra = f" effective neuron {r['meta'].get('effective_neuron')}" \
                    if cond == "random-neuron" else ""
                entry(lines, f"sine control={cond}{extra}", r)
        lines += ["### Phase 2C — sampled replicates (discovery, temp 0.7)", ""]
        for sched in ("constant", "sine"):
            got = pick(runs, layer, neuron, schedule=sched, prompt=disc,
                       temperature=0.7, control="none")
            for r in sorted(got, key=lambda x: x["meta"]["seed"]):
                entry(lines, f"sampled {sched} seed={r['meta']['seed']}", r)
        lines += ["### Phase 2B — long story (same prompt, greedy, 250-token cap)", ""]
        for label, dose, sched in [("baseline dose0", 0, "constant"),
                                   ("constant", cand["peak_dose"], "constant"),
                                   ("sine", cand["peak_dose"], "sine"),
                                   ("step", cand["peak_dose"], "step")]:
            for r in pick(runs, layer, neuron, schedule=sched, prompt=LONG_PROMPT,
                          temperature=0.0, control="none", peak_dose=dose):
                entry(lines, f"long {label}", r)
    for r in runs:
        m = r["meta"]
        cand = CANDS[(m["layer"], m["neuron"])]
        if m["prompt"] not in (cand["discovery_prompt"], LONG_PROMPT):
            pilots.append(r)
    lines += ["## Excluded pilot (generic prompt)", ""]
    for r in pilots:
        entry(lines, f"pilot {r['meta']['schedule']} prompt={r['meta']['prompt']!r}", r)
    out = ROOT / "ALL_ANSWERS.md"
    out.write_text("\n".join(lines))
    print(f"wrote {out}: {len(runs)} answer entries")


if __name__ == "__main__":
    main()
