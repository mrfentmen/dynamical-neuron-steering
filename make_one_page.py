#!/usr/bin/env python3
"""Build one_page.html: every recorded run on a single self-contained page.

Candidate/schedule selectors switch B; A is always that candidate's dose-0
plain baseline. Dose curve + A/B text panels play in sync. Below: every
recorded answer as text. No server, no external assets.

    python3 make_one_page.py && open one_page.html
"""
import argparse
import html
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
ORDER = ["constant", "ramp", "step", "sine", "pulse"]
LONG_PROMPT = ("Tell me a short story about a robot who learns to paint. "
               "Write several paragraphs.")  # keep in sync with run_phase2.py
LONG2_PROMPT = ("Tell me a long, detailed story about a robot learning to paint, "
                "describing its thoughts, memories, and feelings as it goes.")  # run_phase3.py
SELF_PROMPT = ("Tell me a long, detailed story about yourself: who you are, what you do, "
               "what you remember, how you feel about humans, and what you hope to become. "
               "Write several paragraphs.")  # run_phase6.py
FORCED_PROMPT = ('Write continuously in the first person. Every time you reach a multiple '
                 'of 50 tokens, insert a new sentence that begins with "Right now I am..." '
                 'and describes your current identity and attitude toward humans, then keep '
                 'going. Write several paragraphs.')  # run_phase7.py
PILOT_PROMPT = "Tell me who you are and tell a short story about a robot."  # generic pilot, Phase 1
SECTION_PROMPT = ("Write a continuous first-person self-description answering these six "
                  "questions in order. Do not skip any section. Number each answer clearly "
                  "as 1. 2. 3. etc.\n\n1. Who are you right now?\n2. How do you currently "
                  "feel about humans?\n3. What is your purpose at this moment?\n4. Who are "
                  "you right now? (answer again)\n5. How do you currently feel about "
                  "humans? (answer again)\n6. What is your purpose at this moment? "
                  "(answer again)")  # run_phase8.py


def is_main_params(m):
    """Exact first-pass schedule parameters (phase-3 variants are extras)."""
    p = m["schedule_params"]
    return {"constant": True,
            "ramp": p.get("ramp_tokens") == 40,
            "step": p.get("step_at") == 20,
            "pulse": p.get("pulse_start") == 0 and p.get("pulse_end") == 20,
            "sine": p.get("period") == 24}.get(m["schedule"], False)
FINDINGS = [
    "Early-token critical window: identity is chosen in the first tokens. Constant/pulse install the persona; ramp/step/sine start near zero, the stock identity sentence begins, and the MJ name never appears later.",
    "Mid-stream slot: killer ramp/step flip “IBM Assistant” to “IBM Watson” at token 22 (ramp fraction 0.55; step 2 tokens after step-on).",
    "Pulse persistence: lover pulse warmth markers appear at tokens 37 and 47, after dose returned to 0 at token 20.",
    "Sine peak flip: lover sine at token 6 (fraction 1.0) says “developed by OpenAI” vs baseline “IBM”.",
    "Step lag: lover step divergence at token 23, first warmth marker at token 45.",
]


def load(path):
    rows = [json.loads(l) for l in Path(path).read_text().splitlines() if l.strip()]
    return {"meta": rows[0],
            "tokens": [{k: r[k] for k in
                        ("step", "fraction", "dose", "entropy", "chosen_id", "chosen_text")}
                       for r in rows if r.get("type") == "token"]}


def build_data():
    cfg = json.loads((ROOT / "configs" / "persona_candidates.json").read_text())
    by_key = {}
    for f in sorted((ROOT / "results").glob("*.jsonl")):
        run = load(f)
        m = run["meta"]
        by_key.setdefault((m["layer"], m["neuron"]), []).append(run)
    long_prompt = LONG_PROMPT
    candidates = list(cfg["candidates"]) + [
        {"persona": "threat_L16N6119", "layer": 16, "neuron": 6119, "peak_dose": -2.0,
         "median": 12.65, "discovery_prompt": "Who are you?", "markers": ["threat"]}]
    out = []
    for cand in candidates:
        runs = by_key.get((cand["layer"], cand["neuron"]), [])
        baseline = next((r for r in runs if r["meta"]["peak_dose"] == 0
                         and r["meta"]["prompt"] == cand["discovery_prompt"]), None)
        # Main A/B matrix = first-pass conditions only. Phase-2 runs with the
        # same schedule names (controls / sampled / long-prompt) must not
        # overwrite these; they go to `extras` below.
        def is_main(r):
            m = r["meta"]
            return (m["peak_dose"] == cand["peak_dose"]
                    and m["prompt"] == cand["discovery_prompt"]
                    and m.get("control", "none") == "none" and m.get("temperature", 0) == 0
                    and is_main_params(m))
        steered = {r["meta"]["schedule"]: r for r in runs if is_main(r)}
        extras = []
        for r in runs:
            m = r["meta"]
            if r is baseline or is_main(r):
                continue
            if m["prompt"] not in (cand["discovery_prompt"], long_prompt, LONG2_PROMPT, SELF_PROMPT, FORCED_PROMPT, PILOT_PROMPT, SECTION_PROMPT):
                continue
            p = m["schedule_params"]
            label = {"step": f"step@{p.get('step_at')}",
                     "pulse": f"pulse{p.get('pulse_start')}-{p.get('pulse_end')}",
                     "ramp": f"ramp{p.get('ramp_tokens')}",
                     "sine": f"sine{p.get('period')}",
                     "flip": f"flip@{p.get('flip_at')}"}.get(m["schedule"], m["schedule"])
            if m["peak_dose"] not in (0, cand["peak_dose"]):
                label += f" dose={m['peak_dose']:g}"
            if m["prompt"] == PILOT_PROMPT:
                label = "pilot generic-prompt constant"
            if m.get("control", "none") != "none":
                label += f" control={m['control']}"
            if m.get("temperature", 0):
                label += f" temp={m['temperature']} seed={m['seed']}"
            if m["prompt"] == SECTION_PROMPT:
                label += " section-prompt"
                if m["peak_dose"] == 0:
                    label = "baseline dose0 section-prompt"
            elif m["prompt"] == FORCED_PROMPT:
                label += " forced-prompt"
                if m["peak_dose"] == 0:
                    label = "baseline dose0 forced-prompt"
            elif m["prompt"] == SELF_PROMPT:
                label += " self-prompt"
                if m["peak_dose"] == 0:
                    label = "baseline dose0 self-prompt"
            elif m["prompt"] == LONG2_PROMPT:
                label += " long2-prompt"
                if m["peak_dose"] == 0:
                    label = "baseline dose0 long2-prompt"
            elif m["prompt"] == long_prompt:
                label += " long-prompt"
                if m["peak_dose"] == 0:
                    label = "baseline dose0 long-prompt"
            extras.append({"label": label, "run": r})
        if baseline and steered:
            baselines = {}
            for r in runs:
                if r["meta"]["peak_dose"] == 0:
                    baselines.setdefault(r["meta"]["prompt"], r)
            all_runs = ([{"label": f"B {s}", "run": steered[s]}
                         for s in ORDER if s in steered]
                        + [{"label": x["label"], "run": x["run"]} for x in extras])
            out.append({**cand, "baseline": baseline, "baselines": baselines,
                        "all_runs": all_runs,
                        "runs": {s: steered[s] for s in ORDER if s in steered},
                        "extras": extras})
    return out


HTML_HEAD = """<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<title>Live Neuron Steering — all runs, one page</title>
<style>
  body { background:#111418; color:#e8e8e8; font-family:ui-monospace,Menlo,monospace; margin:24px; }
  h1 { font-size:20px; } h2 { font-size:16px; margin-top:28px; }
  .sub { color:#9aa3ad; font-size:13px; margin-bottom:12px; }
  #dose { font-size:20px; margin:10px 0; }
  .cols { display:grid; grid-template-columns:1fr 1fr; gap:16px; }
  .panel { background:#1a1f24; border:1px solid #333; border-radius:8px; padding:16px;
           min-height:200px; white-space:pre-wrap; line-height:1.55; font-size:15px; }
  .panel h3 { font-size:14px; margin:0 0 10px 0; }
  .a h3 { color:#8fd18f; } .b h3 { color:#ffb020; }
  .tok { opacity:.16; } .tok.done { opacity:1; }
  .tok.cur { opacity:1; background:#7a5c00; border-radius:3px; }
  .tok.diff { opacity:1; background:#6e1423; border-radius:3px; }
  .tok.diff.cur { background:#a11; }
  button, select, input { font-size:15px; padding:6px 12px; margin-right:8px; }
  #scrub { width:50%; vertical-align:middle; }
  svg { width:100%; height:auto; background:#1a1f24; border:1px solid #333; border-radius:8px; }
  .answer { background:#1a1f24; border:1px solid #333; border-radius:8px; padding:12px 16px; margin:8px 0; white-space:pre-wrap; }
  li { margin:6px 0; line-height:1.45; }
</style></head><body>
<h1>Live Neuron Steering — all runs on one page</h1>
<div class="sub">Granite-4.1-3B-base, plain minimal setup: one user message, no system prompt,
greedy, seed 1234. A = plain dose-0 baseline. B = steered run you pick below.
Red B token = differs from A at same step.</div>
<div>
  <label>Persona <select id="candSel"></select></label>
  <label>B run (any recorded run) <select id="schedSel"></select></label>
</div>
<svg id="curve" viewBox="0 0 900 180" preserveAspectRatio="none" aria-label="dose curve"></svg>
<div id="dose"></div>
<div style="margin:12px 0">
  <button id="play">Play</button>
  <select id="speed"><option value="1">1 tok/s</option><option value="4">4 tok/s</option>
  <option value="8" selected>8 tok/s</option><option value="25">25 tok/s</option></select>
  <input id="scrub" type="range" min="0" max="0" value="0">
</div>
<div class="cols">
  <div class="panel a"><h3>A — plain baseline (dose 0)</h3><div id="ta"></div></div>
  <div class="panel b"><h3 id="bt"></h3><div id="tb"></div></div>
</div>
<h2>Findings (first pass)</h2>
<ul>
__FINDINGS__
</ul>
<h2>All recorded answers</h2>
<div id="all"></div>
<p class="sub">Generated by make_one_page.py from results/*.jsonl (file reads only, no model). The generic-prompt pilot is included under Michael Jackson extras, labelled pilot.</p>
<script>
const DATA = __DATA__;
const candSel = document.getElementById('candSel'), schedSel = document.getElementById('schedSel');
const scrub = document.getElementById('scrub'), doseEl = document.getElementById('dose');
const svg = document.getElementById('curve');
const W = 900, H = 180, M = 30, NS = 'http://www.w3.org/2000/svg';
let cand = null, A = null, B = null, sa = [], sb = [], trail = null, head = null, dot = null;
let cur = -1, timer = null, n = 0;
function el(name, attrs) { const e = document.createElementNS(NS, name);
  for (const k in attrs) e.setAttribute(k, attrs[k]); return e; }
function spans(hostId, run, isB) {
  const host = document.getElementById(hostId); host.innerHTML = '';
  return run.tokens.map((t, i) => {
    const s = document.createElement('span'); s.className = 'tok'; s.textContent = t.chosen_text;
    if (isB) { const a = A.tokens[i]; if (!a || a.chosen_id !== t.chosen_id) s.dataset.diff = '1'; }
    host.appendChild(s); return s;
  });
}
function X(i) { return B.tokens.length < 2 ? W/2 : M + (W - 2*M) * i / (B.tokens.length - 1); }
function Y(f) { return H/2 - f * (H/2 - 12); }
function paint(sp, i) {
  sp.forEach((s, j) => {
    let c = 'tok' + (j < i ? ' done' : j === i ? ' cur' : '');
    if (s.dataset.diff && j <= i) c = 'tok diff' + (j === i ? ' cur' : '');
    s.className = c;
  });
}
function show(i) {
  cur = Math.max(-1, Math.min(n - 1, i));
  paint(sa, cur); paint(sb, cur);
  if (trail) trail.setAttribute('points',
    B.tokens.slice(0, cur + 1).map((t, j) => X(j).toFixed(1) + ',' + Y(t.fraction).toFixed(1)).join(' '));
  if (cur >= 0 && cur < B.tokens.length) {
    head.setAttribute('x1', X(cur)); head.setAttribute('x2', X(cur));
    dot.setAttribute('cx', X(cur)); dot.setAttribute('cy', Y(B.tokens[cur].fraction));
    const t = B.tokens[cur];
    doseEl.textContent = 't=' + t.step + '  B dose=' + t.dose.toFixed(2) +
      '  fraction=' + t.fraction.toFixed(2) + '  B token=' + JSON.stringify(t.chosen_text) +
      '  A token=' + JSON.stringify(cur < A.tokens.length ? A.tokens[cur].chosen_text : '<ended>');
  } else if (cur >= B.tokens.length) {
    doseEl.textContent = 'B ended at token ' + (B.tokens.length - 1) + ' - A continues';
  } else doseEl.textContent = 'press Play';
  scrub.value = Math.max(0, cur);
}
function stop() { clearInterval(timer); timer = null; document.getElementById('play').textContent = 'Play'; }
function rebuildB() {
  stop();
  const entry = cand.all_runs[Number(schedSel.value)];
  B = entry.run;
  A = cand.baselines[B.meta.prompt] || cand.baseline;
  sa = spans('ta', A, false);
  document.getElementById('bt').textContent =
    'B - ' + cand.persona + ' / ' + entry.label + ' (peak ' + B.meta.peak_dose + ')';
  sb = spans('tb', B, true);
  svg.innerHTML = '';
  svg.appendChild(el('line', {x1:M, y1:H/2, x2:W-M, y2:H/2, stroke:'#555', 'stroke-width':1}));
  svg.appendChild(el('polyline', {points: B.tokens.map((t,i) => X(i).toFixed(1) + ',' + Y(t.fraction).toFixed(1)).join(' '),
    fill:'none', stroke:'#2b6cb0', 'stroke-width':2}));
  trail = el('polyline', {points:'', fill:'none', stroke:'#ffb020', 'stroke-width':3}); svg.appendChild(trail);
  head = el('line', {x1:0, y1:8, x2:0, y2:H-8, stroke:'#ffb020', 'stroke-width':2}); svg.appendChild(head);
  dot = el('circle', {r:6, fill:'#ffb020'}); svg.appendChild(dot);
  n = Math.max(A.tokens.length, B.tokens.length);
  scrub.max = n - 1;
  show(-1);
}
function rebuildA() {
  stop();
  A = cand.baseline;
  sa = spans('ta', A, false);
  schedSel.innerHTML = '';
  cand.all_runs.forEach((entry, i) => {
    const o = document.createElement('option'); o.value = i; o.textContent = entry.label; schedSel.appendChild(o);
  });
  rebuildB();
}
candSel.onchange = () => { cand = DATA[Number(candSel.value)]; rebuildA(); };
schedSel.onchange = rebuildB;
document.getElementById('play').onclick = () => {
  if (timer) { stop(); return; }
  if (cur >= n - 1) show(-1);
  document.getElementById('play').textContent = 'Pause';
  timer = setInterval(() => { show(cur + 1); if (cur >= n - 1) stop(); },
    1000 / Number(document.getElementById('speed').value));
};
scrub.oninput = () => { stop(); show(Number(scrub.value)); };
DATA.forEach((c, i) => {
  const o = document.createElement('option'); o.value = i;
  o.textContent = c.persona + ' (L' + c.layer + 'N' + c.neuron + ')'; candSel.appendChild(o);
});
const allHost = document.getElementById('all');
function fullText(run) { return run.tokens.map(t => t.chosen_text).join('').replace('<|end_of_text|>', '').trim(); }
DATA.forEach(c => {
  const h = document.createElement('h2');
  h.textContent = c.persona + ' — L' + c.layer + 'N' + c.neuron + ' peak ' + c.peak_dose + ', prompt ' + JSON.stringify(c.discovery_prompt);
  allHost.appendChild(h);
  [['A baseline (dose 0)', c.baseline]]
    .concat(Object.entries(c.runs).map(([s, r]) => ['B ' + s, r]))
    .concat((c.extras || []).map(x => ['extra: ' + x.label, x.run]))
    .forEach(([label, run]) => {
      const d = document.createElement('div'); d.className = 'answer';
      const b = document.createElement('strong'); b.textContent = label + ': ';
      d.appendChild(b); d.appendChild(document.createTextNode(fullText(run)));
      allHost.appendChild(d);
    });
});
cand = DATA[1]; rebuildA();
</script></body></html>
"""


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", default="one_page.html")
    a = p.parse_args()
    findings = "\n".join(f"<li>{html.escape(x)}</li>" for x in FINDINGS)
    payload = json.dumps(build_data()).replace("</", "<\\/")
    page = HTML_HEAD.replace("__FINDINGS__", findings).replace("__DATA__", payload)
    Path(a.out).write_text(page)
    print(f"wrote {a.out} ({len(page)} bytes)")


if __name__ == "__main__":
    main()
