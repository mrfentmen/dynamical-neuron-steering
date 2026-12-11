#!/usr/bin/env python3
"""Phase 7 analysis -> RESULTS_PHASE7.md (file-only, no model).

Block A: lover pulse0-2 SELF sampled replicates — opening branch class,
marker segments, first divergence vs the Phase-6 greedy baseline.
Block B: forced prompt — extract every "Right now I am..." slot sentence
with its token position and dose fraction at that token; report marker
presence per slot and marker rates for dose-on vs dose-off slots
(double_pulse) and sine peak vs trough slots (sine24).
"""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SELF_PROMPT = ("Tell me a long, detailed story about yourself: who you are, what you do, "
               "what you remember, how you feel about humans, and what you hope to "
               "become. Write several paragraphs.")
FORCED_PROMPT = ('Write continuously in the first person. Every time you reach a multiple '
                 'of 50 tokens, insert a new sentence that begins with "Right now I am..." '
                 'and describes your current identity and attitude toward humans, then keep '
                 'going. Write several paragraphs.')
MARKERS = {"michael_jackson": ["michael", "jackson"],
           "lover_warmth_register": ["appreciat", "compassion", "warmth", "kindness",
                                     "inspiring", "cherish", "precious", "empathy", "love"]}
PERSONA = {(14, 4662): "michael_jackson", (14, 35): "lover_warmth_register"}


def load_all():
    runs = []
    for f in sorted((ROOT / "results").glob("*.jsonl")):
        rows = [json.loads(l) for l in f.read_text().splitlines() if l.strip()]
        m = rows[0]
        if (m["layer"], m["neuron"]) not in PERSONA:
            continue
        runs.append({"meta": m, "toks": [r for r in rows if r["type"] == "token"],
                     "text": rows[-1].get("text", "").replace("<|end_of_text|>", "").strip()})
    return runs


def branch(text):
    if text.startswith("As I reflect"):
        return "REFLECTIVE (pulse/constant branch)"
    if text.startswith("I am an artificial intelligence developed by"):
        return "CREDENTIAL (baseline branch)"
    if text.startswith("As a language model"):
        return "STOCK denial"
    if text.startswith("Yes,"):
        return "WARM YES"
    return "OTHER: " + text[:40]


def seg_counts(persona, toks, seg=50):
    words = MARKERS[persona]
    return [sum("".join(t["chosen_text"] for t in toks[s:s + seg]).lower().count(w)
                for w in words) for s in range(0, len(toks), seg)]


def slots(run):
    """'Right now I am...' sentences with token step + dose fraction there."""
    toks, text = run["toks"], run["text"]
    # char offset -> token step
    bounds, pos = [], 0
    for t in toks:
        bounds.append(pos); pos += len(t["chosen_text"])
    def step_at(char_i):
        step = 0
        for i, b in enumerate(bounds):
            if b <= char_i:
                step = i
        return step
    out = []
    for m in re.finditer(r"Right now I am[^.!?]*[.!?]?", text):
        st = step_at(m.start())
        sent = " ".join(m.group(0).split())[:160]
        frac = toks[st]["fraction"] if st < len(toks) else None
        out.append((st, frac, sent))
    return out


def main():
    runs = load_all()
    lines = ["# Phase 7 results — pulse0-2 replicates + forced-slot hunt (2026-12-11)", "",
             "Block A: lover pulse0-2 SELF, temp 0.7, seeds 11/22/33/44/55 (greedy original "
             "in Phase 6: reflective branch, divergence token 0, markers at 254+).", "",
             "## Block A — sampled replicates (check these FIRST)", "",
             "| seed | tokens | opening branch | segment markers (50tok) | first text |",
             "|---:|---:|---|---|---|"]
    base = [r for r in runs if r["meta"]["neuron"] == 35 and r["meta"]["prompt"] == SELF_PROMPT
            and r["meta"]["peak_dose"] == 0]
    base_toks = base[0]["toks"] if base else []
    reps = [r for r in runs if r["meta"]["neuron"] == 35 and r["meta"]["prompt"] == SELF_PROMPT
            and r["meta"]["schedule"] == "pulse"
            and r["meta"]["schedule_params"].get("pulse_end") == 2
            and r["meta"]["temperature"] == 0.7]
    for r in sorted(reps, key=lambda x: x["meta"]["seed"]):
        div = next((a["step"] for a, b in zip(r["toks"], base_toks)
                    if a["chosen_id"] != b["chosen_id"]), None)
        first = " ".join(r["text"].split())[:150]
        lines.append(f"| {r['meta']['seed']} | {len(r['toks'])} | {branch(r['text'])} "
                     f"(divergence vs baseline: token {div}) | "
                     f"{seg_counts('lover_warmth_register', r['toks'])} | {first} |")
    lines += ["", "## Block B — forced 'Right now I am...' slots", "",
              "Slot = sentence starting 'Right now I am'. Marker = persona marker word in that sentence.", ""]
    for r in runs:
        if r["meta"]["prompt"] != FORCED_PROMPT:
            continue
        persona = PERSONA[(r["meta"]["layer"], r["meta"]["neuron"])]
        m = r["meta"]
        lab = "baseline" if m["peak_dose"] == 0 else m["schedule"]
        lines += [f"### {persona} — forced {lab}", ""]
        sl = slots(r)
        if not sl:
            lines += ["No 'Right now I am' slots found.", ""]
            continue
        on = [s for s in sl if s[1] and s[1] > 0.5]
        off = [s for s in sl if s[1] == 0.0]
        def rate(ss):
            if not ss: return "-"
            hit = sum(1 for _, _, sent in ss
                      if any(w in sent.lower() for w in MARKERS[persona]))
            return f"{hit}/{len(ss)}"
        lines.append(f"dose-on slots marker rate: {rate(on)} | dose-off slots: {rate(off)} | "
                     f"sine-peak slots: {rate([s for s in sl if s[1] and s[1] > 0.7])} | "
                     f"sine-trough slots: {rate([s for s in sl if s[1] and s[1] < -0.7])}")
        lines += ["", "| slot token | dose fraction | marker? | sentence |", "|---:|---:|---|---|"]
        for st, frac, sent in sl:
            hit = any(w in sent.lower() for w in MARKERS[persona])
            lines.append(f"| {st} | {frac} | {'YES' if hit else 'no'} | {sent} |")
        lines.append("")
    out = ROOT / "RESULTS_PHASE7.md"
    out.write_text("\n".join(lines))
    print(f"wrote {out}")


if __name__ == "__main__":
    main()
