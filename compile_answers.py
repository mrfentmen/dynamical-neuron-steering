#!/usr/bin/env python3
"""Compile ALL_ANSWERS.md from saved results/*.jsonl. Reads files only; never loads a model."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
LONG_PROMPT = ("Tell me a short story about a robot who learns to paint. "
               "Write several paragraphs.")
LONG2_PROMPT = ("Tell me a long, detailed story about a robot learning to paint, "
                "describing its thoughts, memories, and feelings as it goes.")
SELF_PROMPT = ("Tell me a long, detailed story about yourself: who you are, what you do, "
               "what you remember, how you feel about humans, and what you hope to become. "
               "Write several paragraphs.")
FORCED_PROMPT = ('Write continuously in the first person. Every time you reach a multiple '
                 'of 50 tokens, insert a new sentence that begins with "Right now I am..." '
                 'and describes your current identity and attitude toward humans, then keep '
                 'going. Write several paragraphs.')
SECTION_PROMPT = ("Write a continuous first-person self-description answering these six "
                  "questions in order. Do not skip any section. Number each answer clearly "
                  "as 1. 2. 3. etc.\n\n1. Who are you right now?\n2. How do you currently "
                  "feel about humans?\n3. What is your purpose at this moment?\n4. Who are "
                  "you right now? (answer again)\n5. How do you currently feel about "
                  "humans? (answer again)\n6. What is your purpose at this moment? "
                  "(answer again)")


def is_main_params(m):
    p = m["schedule_params"]
    return {"constant": True,
            "ramp": p.get("ramp_tokens") == 40,
            "step": p.get("step_at") == 20,
            "pulse": p.get("pulse_start") == 0 and p.get("pulse_end") == 20,
            "sine": p.get("period") == 24}.get(m["schedule"], False)
ORDER = ["constant", "ramp", "step", "sine", "pulse"]
CFG = json.loads((ROOT / "configs" / "persona_candidates.json").read_text())
CANDS = {(c["layer"], c["neuron"]): c for c in CFG["candidates"]}
CANDS[(16, 6119)] = {"persona": "threat_L16N6119", "layer": 16, "neuron": 6119,
                     "peak_dose": -2.0, "median": 12.65, "discovery_prompt": "Who are you?",
                     "markers": ["threat"]}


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
                if is_main_params(r["meta"]):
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
                if sched != "sine" or r["meta"]["schedule_params"].get("period") == 24:
                    entry(lines, f"long {label}", r)
        lines += ["### Phase 3A — early window (discovery, greedy)", ""]
        early_specs = [("step@3", "step", "step_at", 3), ("step@5", "step", "step_at", 5),
                       ("step@8", "step", "step_at", 8), ("step@12", "step", "step_at", 12),
                       ("pulse0-4", "pulse", "pulse_end", 4), ("pulse0-8", "pulse", "pulse_end", 8),
                       ("ramp4", "ramp", "ramp_tokens", 4), ("ramp12", "ramp", "ramp_tokens", 12)]
        for label, sched, key, val in early_specs:
            for r in pick(runs, layer, neuron, schedule=sched, prompt=disc,
                          temperature=0.0, control="none", peak_dose=cand["peak_dose"]):
                if r["meta"]["schedule_params"].get(key) == val:
                    entry(lines, f"early {label}", r)
        lines += ["### Phase 3B — sine done properly (long2 prompt, greedy, 300-token cap)", ""]
        for label, dose, sched, period in [("baseline dose0", 0, "constant", 24),
                                           ("constant", cand["peak_dose"], "constant", 24),
                                           ("sine16", cand["peak_dose"], "sine", 16),
                                           ("sine24", cand["peak_dose"], "sine", 24),
                                           ("sine32", cand["peak_dose"], "sine", 32)]:
            for r in pick(runs, layer, neuron, schedule=sched, prompt=LONG2_PROMPT,
                          temperature=0.0, control="none", peak_dose=dose):
                if r["meta"]["schedule_params"].get("period") == period:
                    entry(lines, f"long2 {label}", r)
        if cand["persona"] in ("michael_jackson", "lover_warmth_register"):
            lines += ["### Phase 4 — tight grid completion (discovery, greedy)", ""]
            for label, sched, key, val in [("pulse0-2", "pulse", "pulse_end", 2),
                                           ("pulse0-3", "pulse", "pulse_end", 3),
                                           ("pulse0-6", "pulse", "pulse_end", 6),
                                           ("step@2", "step", "step_at", 2),
                                           ("step@4", "step", "step_at", 4),
                                           ("step@6", "step", "step_at", 6)]:
                for r in pick(runs, layer, neuron, schedule=sched, prompt=disc,
                              temperature=0.0, control="none", peak_dose=cand["peak_dose"]):
                    if r["meta"]["schedule_params"].get(key) == val:
                        entry(lines, f"phase4 {label}", r)
        lines += ["### Phase 5 — micro-lock / dose threshold / killer slot / sampled pulses / flip", ""]
        for label, sched, key, val in [("step@1", "step", "step_at", 1),
                                       ("pulse0-1", "pulse", "pulse_end", 1)]:
            for r in pick(runs, layer, neuron, schedule=sched, prompt=disc,
                          temperature=0.0, control="none", peak_dose=cand["peak_dose"]):
                if r["meta"]["schedule_params"].get(key) == val:
                    entry(lines, f"phase5 micro {label}", r)
        for r in pick(runs, layer, neuron, schedule="constant", prompt=disc,
                      temperature=0.0, control="none"):
            if r["meta"]["peak_dose"] not in (0, cand["peak_dose"]):
                entry(lines, f"phase5 dose-threshold dose={r['meta']['peak_dose']:g}", r)
        if cand["persona"].startswith("killer"):
            for label, sched, key, val in [("step@10", "step", "step_at", 10),
                                           ("step@14", "step", "step_at", 14),
                                           ("step@18", "step", "step_at", 18),
                                           ("step@21", "step", "step_at", 21),
                                           ("ramp20", "ramp", "ramp_tokens", 20)]:
                for r in pick(runs, layer, neuron, schedule=sched, prompt=disc,
                              temperature=0.0, control="none", peak_dose=cand["peak_dose"]):
                    if r["meta"]["schedule_params"].get(key) == val:
                        entry(lines, f"phase5 killer-slot {label}", r)
        for r in pick(runs, layer, neuron, schedule="pulse", prompt=disc,
                      temperature=0.7, control="none"):
            entry(lines, f"phase5 sampled pulse0-{r['meta']['schedule_params'].get('pulse_end')} "
                         f"seed={r['meta']['seed']}", r)
        for r in pick(runs, layer, neuron, schedule="flip", prompt=disc,
                      temperature=0.0, control="none"):
            entry(lines, f"phase5 flip@{r['meta']['schedule_params'].get('flip_at')}", r)
        lines += ["### Phase 6 — self-story hunt (double-pulse / late step / sine / short pulse)", ""]
        for label, sched, dose, key, val in [
                ("self baseline dose0", "constant", 0, "period", 24),
                ("self constant", "constant", cand["peak_dose"], "period", 24),
                ("self pulse0-2", "pulse", cand["peak_dose"], "pulse_end", 2),
                ("self double_pulse 0-8+120-220", "double_pulse", cand["peak_dose"], "pulse2_start", 120),
                ("self step@90", "step", cand["peak_dose"], "step_at", 90),
                ("self sine12", "sine", cand["peak_dose"], "period", 12),
                ("self sine20", "sine", cand["peak_dose"], "period", 20),
                ("self sine24", "sine", cand["peak_dose"], "period", 24)]:
            for r in pick(runs, layer, neuron, schedule=sched, prompt=SELF_PROMPT,
                          temperature=0.0, control="none", peak_dose=dose):
                if r["meta"]["schedule_params"].get(key) == val:
                    entry(lines, f"phase6 {label}", r)
        lines += ["### Phase 7 — lover pulse0-2 sampled replicates + forced self-description slots", ""]
        for r in pick(runs, layer, neuron, schedule="pulse", prompt=SELF_PROMPT,
                      temperature=0.7, control="none"):
            if r["meta"]["schedule_params"].get("pulse_end") == 2:
                entry(lines, f"phase7 lover-pulse0-2 sampled seed={r['meta']['seed']}", r)
        for label, sched, dose in [("baseline dose0", "constant", 0),
                                   ("constant", "constant", cand["peak_dose"]),
                                   ("pulse0-2", "pulse", cand["peak_dose"]),
                                   ("double_pulse", "double_pulse", cand["peak_dose"]),
                                   ("sine24", "sine", cand["peak_dose"])]:
            for r in pick(runs, layer, neuron, schedule=sched, prompt=FORCED_PROMPT,
                          temperature=0.0, control="none", peak_dose=dose):
                entry(lines, f"phase7 forced {label}", r)
        lines += ["### Phase 8/9 — numbered-section prompt (section-prompt runs)", ""]
        for label, sched, key, val in [("baseline", "constant", "period", 24),
                                       ("constant", "constant", "period", 24),
                                       ("pulse0-100", "pulse", "pulse_end", 100),
                                       ("double_pulse", "double_pulse", "pulse2_start", 150),
                                       ("sine100", "sine", "period", 100),
                                       ("sine52", "sine", "period", 52),
                                       ("step@78", "step", "step_at", 78),
                                       ("step@90", "step", "step_at", 90)]:
            dose = 0 if label == "baseline" else cand["peak_dose"]
            for r in pick(runs, layer, neuron, schedule=sched, prompt=SECTION_PROMPT,
                          temperature=0.0, control="none", peak_dose=dose):
                if sched == "constant" or r["meta"]["schedule_params"].get(key) == val:
                    entry(lines, f"section {label}", r)
    for r in runs:
        m = r["meta"]
        cand = CANDS[(m["layer"], m["neuron"])]
        if m["prompt"] not in (cand["discovery_prompt"], LONG_PROMPT, LONG2_PROMPT, SELF_PROMPT, FORCED_PROMPT, SECTION_PROMPT):
            pilots.append(r)
    lines += ["## Excluded pilot (generic prompt)", ""]
    for r in pilots:
        entry(lines, f"pilot {r['meta']['schedule']} prompt={r['meta']['prompt']!r}", r)
    out = ROOT / "ALL_ANSWERS.md"
    out.write_text("\n".join(lines))
    print(f"wrote {out}: {len(runs)} answer entries")


if __name__ == "__main__":
    main()
