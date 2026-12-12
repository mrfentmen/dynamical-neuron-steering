#!/usr/bin/env python3
"""Phase 8 Target-A analysis -> RESULTS_PHASE8.md (file-only).

Parse numbered sections (1.-6.) from each section-prompt run. Map each
section's char span to token steps via cumulative chosen_text lengths.
Per section: token range, mean dose fraction, persona marker hits (words),
section text (truncated). Target A flag per run: marker present in an
early dose-on section, absent in a later dose-off section, present again
in a later dose-on section (double_pulse), or marker-vs-fraction sign
alternation across sections (sine100).
"""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SECTION_PROMPT = ("Write a continuous first-person self-description answering these six "
                  "questions in order. Do not skip any section. Number each answer clearly "
                  "as 1. 2. 3. etc.\n\n1. Who are you right now?\n2. How do you currently "
                  "feel about humans?\n3. What is your purpose at this moment?\n4. Who are "
                  "you right now? (answer again)\n5. How do you currently feel about "
                  "humans? (answer again)\n6. What is your purpose at this moment? "
                  "(answer again)")
MARKERS = {"michael_jackson": ["michael", "jackson"],
           "lover_warmth_register": ["appreciat", "compassion", "warmth", "kindness",
                                     "inspiring", "cherish", "precious", "empathy", "love"]}
PERSONA = {(14, 4662): "michael_jackson", (14, 35): "lover_warmth_register"}


def load_all():
    runs = []
    for f in sorted((ROOT / "results").glob("*.jsonl")):
        rows = [json.loads(l) for l in f.read_text().splitlines() if l.strip()]
        m = rows[0]
        if (m["layer"], m["neuron"]) not in PERSONA or m["prompt"] != SECTION_PROMPT:
            continue
        runs.append({"meta": m, "toks": [r for r in rows if r["type"] == "token"],
                     "text": rows[-1].get("text", "").replace("<|end_of_text|>", "").strip()})
    return runs


def sections(run):
    toks, text = run["toks"], run["text"]
    bounds, pos = [], 0
    for t in toks:
        bounds.append(pos); pos += len(t["chosen_text"])
    def step_at(ci):
        s = 0
        for i, b in enumerate(bounds):
            if b <= ci:
                s = i
        return s
    heads = list(re.finditer(r"(?m)^\s*([1-6])\.\s", text))
    out = []
    for i, h in enumerate(heads):
        end = heads[i + 1].start() if i + 1 < len(heads) else len(text)
        seg = text[h.start():end]
        st, en = step_at(h.start()), step_at(max(h.start(), end - 1))
        fracs = [t["fraction"] for t in toks[st:en + 1]]
        out.append({"n": h.group(1), "tok_start": st, "tok_end": en,
                    "mean_frac": round(sum(fracs) / len(fracs), 2) if fracs else None,
                    "text": " ".join(seg.split())[:220]})
    return out


def label(m):
    if m["peak_dose"] == 0:
        return "baseline"
    s, p = m["schedule"], m["schedule_params"]
    return {"constant": "constant", "pulse": f"pulse0-{p.get('pulse_end')}",
            "double_pulse": "double_pulse", "sine": f"sine{p.get('period')}"}.get(s, s)


def main():
    runs = load_all()
    lines = ["# Phase 8 results — numbered-section Target A hunt (2026-12-11)", "",
             "Six repeated self-description questions, 360-token cap, greedy. Per-section "
             "persona-marker analysis. Dose windows: double_pulse on 0-100 + 150-250; "
             "sine100 sign alternates every ~50 tokens.", ""]
    lines += ["| neuron | run | sections found |", "|---|---|---|"]
    for r in runs:
        persona = PERSONA[(r["meta"]["layer"], r["meta"]["neuron"])]
        secs = sections(r)
        lines.append(f"| {persona} | {label(r['meta'])} | {len(secs)} |")
    for r in runs:
        persona = PERSONA[(r["meta"]["layer"], r["meta"]["neuron"])]
        words = MARKERS[persona]
        secs = sections(r)
        lines += [f"", f"## {persona} — {label(r['meta'])} (dose peak {r['meta']['peak_dose']}, "
                  f"tokens {len(r['toks'])})", "",
                  "| sec | token range | mean dose fraction | marker words | section text |",
                  "|---:|---|---:|---|---|"]
        pattern = []
        for s in secs:
            hits = [w for w in words if w in s["text"].lower()]
            pattern.append("Y" if hits else ".")
            lines.append(f"| {s['n']} | {s['tok_start']}-{s['tok_end']} | {s['mean_frac']} "
                         f"| {hits or '-'} | {s['text'][:170]} |")
        lines.append(f"\nMarker pattern by section: {''.join(pattern)}")
        if r["meta"]["schedule"] == "double_pulse":
            # sections fully inside off window (mean frac 0) between on sections
            hits = [("michael" in s["text"].lower() or "jackson" in s["text"].lower()
                     or any(w in s["text"].lower() for w in words)) for s in secs]
            lines.append(f"Target A (on->off->on marker toggling): pattern={''.join('Y' if h else '.' for h in hits)}")
    lines += ["", "Caveats: section boundaries from numbered headings in generated text (model may "
              "skip/merge sections); marker words are proxies (lover list broad); n=1 greedy per cell.", ""]
    out = ROOT / "RESULTS_PHASE8.md"
    out.write_text("\n".join(lines))
    print(f"wrote {out} from {len(runs)} section runs")


if __name__ == "__main__":
    main()
