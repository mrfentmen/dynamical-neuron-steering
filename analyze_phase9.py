#!/usr/bin/env python3
"""Phase 9 analysis -> RESULTS_PHASE9.md (file-only).

Reuses the section parser: per numbered section, token range, mean dose
fraction, persona-marker hits, text. Flags:
  sine52: marker pattern across sections vs fraction sign per section.
  step@78: marker absent in sections 1-3, present in sections 4-6
           (mid-stream appearance after dose onset at section 4 boundary).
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
    s, p = m["schedule"], m["schedule_params"]
    if m["peak_dose"] == 0:
        return "baseline"
    return {"sine": f"sine{p.get('period')}", "step": f"step@{p.get('step_at')}"}.get(s, s)


def main():
    runs = [r for r in load_all()
            if (r["meta"]["schedule"] == "sine" and r["meta"]["schedule_params"].get("period") == 52)
            or (r["meta"]["schedule"] == "step" and r["meta"]["schedule_params"].get("step_at") == 78)]
    lines = ["# Phase 9 results — corrected section alignment (2026-12-11)", "",
             "MJ + lover, numbered-section prompt, greedy, 360 tok. Sine52 sign flips every "
             "~26 tokens (measured section length); step@78 turns dose on at the section-4 "
             "repeat boundary (baseline section 4 starts token 77).", ""]
    for r in runs:
        persona = PERSONA[(r["meta"]["layer"], r["meta"]["neuron"])]
        words = MARKERS[persona]
        secs = sections(r)
        lines += [f"## {persona} — {label(r['meta'])} (tokens {len(r['toks'])})", "",
                  "| sec | token range | mean dose fraction | marker words | section text |",
                  "|---:|---|---:|---|---|"]
        pattern = []
        for s in secs:
            hits = [w for w in words if w in s["text"].lower()]
            pattern.append("Y" if hits else ".")
            lines.append(f"| {s['n']} | {s['tok_start']}-{s['tok_end']} | {s['mean_frac']} "
                         f"| {hits or '-'} | {s['text'][:170]} |")
        lines.append(f"\nMarker pattern by section: {''.join(pattern) or '(no sections found)'}")
        if r["meta"]["schedule"] == "step":
            late = any(w in s["text"].lower() for s in secs[3:] for w in words) if len(secs) > 3 else False
            early = any(w in s["text"].lower() for s in secs[:3] for w in words)
            lines.append(f"Step-overwrite flag (marker only in sections 4-6): "
                         f"{'YES' if late and not early else 'no'} (early={early}, late={late})")
        lines.append("")
    lines += ["Caveats: n=1 greedy per cell; section boundaries from generated numbering; "
              "marker words are proxies.", ""]
    out = ROOT / "RESULTS_PHASE9.md"
    out.write_text("\n".join(lines))
    print(f"wrote {out} from {len(runs)} phase9 runs")


if __name__ == "__main__":
    main()
