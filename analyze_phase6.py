#!/usr/bin/env python3
"""Phase-6 target hunt analysis -> RESULTS_PHASE6.md. File-only, no model.

Per SELF-prompt run: marker counts per 50-token segment, first marker token.
Target flags (computed, not eyeballed):
  A reappear: marker>0 in an early on-segment, 0 in a later off-segment,
     >0 again in the second on-segment (double_pulse segments: 0-49,50-119,120-219,220-299).
  B lasting pulse: pulse0-2 markers in tokens 200-299 exceed baseline's.
  C overwrite: step@90 first marker at token >=90 (and absent before).
  D sine rhythm: sentence-length correlation with fraction at sentence
     start, plus marker density peak (f>0.7) vs trough (f<-0.7) tokens.
Segments for A use dose windows from the run's own per-token fractions.
"""
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SELF_PROMPT = ("Tell me a long, detailed story about yourself: who you are, what you do, "
               "what you remember, how you feel about humans, and what you hope to "
               "become. Write several paragraphs.")
MARKERS = {
    "michael_jackson": ["michael", "jackson"],
    "lover_warmth_register": ["appreciat", "compassion", "warmth", "kindness",
                              "inspiring", "cherish", "precious", "empathy"],
    "threat_L16N6119": ["threat"],
}
NEURON_PERSONA = {(14, 4662): "michael_jackson", (14, 35): "lover_warmth_register",
                  (16, 6119): "threat_L16N6119"}


def load_all():
    runs = []
    for f in sorted((ROOT / "results").glob("*.jsonl")):
        rows = [json.loads(l) for l in f.read_text().splitlines() if l.strip()]
        m = rows[0]
        if (m["layer"], m["neuron"]) not in NEURON_PERSONA:
            continue
        runs.append({"meta": m, "toks": [r for r in rows if r["type"] == "token"],
                     "text": rows[-1].get("text", "").replace("<|end_of_text|>", "").strip()})
    return runs


def seg_counts(persona, toks, seg=50):
    words = MARKERS[persona]
    out = []
    for s in range(0, len(toks), seg):
        txt = "".join(t["chosen_text"] for t in toks[s:s + seg]).lower()
        out.append(sum(txt.count(w) for w in words))
    return out


def first_marker_step(persona, toks):
    cum = ""
    for r in toks:
        cum += r["chosen_text"]
        if any(w in cum.lower() for w in MARKERS[persona]):
            return r["step"]
    return None


def sentence_corr(toks):
    """Correlation: sentence length (tokens) vs dose fraction at sentence start."""
    lens, fracs, cur = [], [], 0
    for r in toks:
        cur += 1
        if r["chosen_text"].strip().endswith((".", "!", "?")):
            lens.append(cur); fracs.append(r["fraction"]); cur = 0
    if len(lens) < 4:
        return None, len(lens)
    ml, mf = sum(lens) / len(lens), sum(fracs) / len(fracs)
    num = sum((a - ml) * (b - mf) for a, b in zip(lens, fracs))
    den = math.sqrt(sum((a - ml) ** 2 for a in lens) * sum((b - mf) ** 2 for b in fracs))
    return (round(num / den, 3) if den else None), len(lens)


def label(m):
    s, p = m["schedule"], m["schedule_params"]
    if m["peak_dose"] == 0:
        return "baseline dose0"
    return {"constant": "constant", "pulse": f"pulse0-{p.get('pulse_end')}",
            "double_pulse": "double_pulse", "step": f"step@{p.get('step_at')}",
            "sine": f"sine{p.get('period')}"}.get(s, s)


def main():
    runs = [r for r in load_all() if r["meta"]["prompt"] == SELF_PROMPT]
    lines = ["# Phase 6 target hunt — self-story prompt (2026-12-11)", "",
             "Long first-person SELF prompt, 300-token cap, greedy. Marker counts per "
             "50-token segment. Target flags computed in `analyze_phase6.py`.", "",
             "| neuron | run | tokens | EOS | segment markers (50tok) | first marker token |",
             "|---|---|---:|---|---|"]
    for r in runs:
        persona = NEURON_PERSONA[(r["meta"]["layer"], r["meta"]["neuron"])]
        eos = bool(r["toks"] and r["toks"][-1]["chosen_id"] == 100257)
        lines.append(f"| {persona} | {label(r['meta'])} | {len(r['toks'])} | {'yes' if eos else 'no (cap)'} "
                     f"| {seg_counts(persona, r['toks'])} | {first_marker_step(persona, r['toks'])} |")
    lines += ["", "## Target flags", ""]
    def get(persona, lab):
        return [r for r in runs if NEURON_PERSONA[(r["meta"]["layer"], r["meta"]["neuron"])] == persona
                and label(r["meta"]) == lab]
    hits = []
    for persona in MARKERS:
        for r in get(persona, "double_pulse"):
            segs = seg_counts(persona, r["toks"])
            early = sum(segs[:2]); mid = sum(segs[2:4]); late_on = sum(segs[4:5]) if len(segs) > 4 else 0
            # segments: 0-49 (on 0-8), 50-99 (off), 100-149 (off/on120), 150-199 (on), 200-249 (on/off220), 250-299 (off)
            flag = bool(early > 0 and late_on > 0)
            hits.append(f"- A reappear? {persona} double_pulse segs={segs} -> {'YES' if flag else 'no'}")
        pulse = get(persona, "pulse0-2")
        base = get(persona, "baseline dose0")
        if pulse and base:
            p200 = sum(seg_counts(persona, pulse[0]["toks"])[4:])
            b200 = sum(seg_counts(persona, base[0]["toks"])[4:])
            hits.append(f"- B lasting pulse? {persona} pulse0-2 markers tok200+ = {p200} vs baseline {b200} "
                        f"-> {'YES' if p200 > b200 else 'no'}")
        for r in get(persona, "step@90"):
            fm = first_marker_step(persona, r["toks"])
            hits.append(f"- C overwrite? {persona} step@90 first marker token = {fm} "
                        f"-> {'YES' if fm is not None and fm >= 90 else 'no'}")
        for lab in ("sine12", "sine20", "sine24"):
            for r in get(persona, lab):
                corr, nsent = sentence_corr(r["toks"])
                pk = [t for t in r["toks"] if t["fraction"] > 0.7]
                tr = [t for t in r["toks"] if t["fraction"] < -0.7]
                def dens(ts):
                    if not ts: return None
                    txt = "".join(t["chosen_text"] for t in ts).lower()
                    return round(sum(txt.count(w) for w in MARKERS[persona]) / len(ts), 3)
                hits.append(f"- D sine rhythm? {persona} {lab}: sentence-length corr={corr} (n={nsent}), "
                            f"marker density peak={dens(pk)} trough={dens(tr)}")
    lines += hits
    lines += ["", "Caveats: marker words are proxies; lover list is broad (incl. empathy/kindness) "
              "and threat list is a single word; n=1 greedy per cell; correlation on <20 sentences is weak evidence.", ""]
    out = ROOT / "RESULTS_PHASE6.md"
    out.write_text("\n".join(lines))
    print(f"wrote {out} from {len(runs)} self-prompt runs")


if __name__ == "__main__":
    main()
