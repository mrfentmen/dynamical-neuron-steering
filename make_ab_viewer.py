#!/usr/bin/env python3
"""Make a synced A/B viewer: A = plain baseline (dose 0), B = steered run.

Two panels appear token-by-token together under one playhead. B tokens that
differ from A at the same step are highlighted red. Self-contained HTML.

    python3 make_ab_viewer.py <baseline.jsonl> <steered.jsonl> --out ab.html
    open ab.html
"""
import argparse
import json
from pathlib import Path

HTML = """<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<title>A/B Live Neuron Steering</title>
<style>
  body { background:#111418; color:#e8e8e8; font-family:ui-monospace,Menlo,monospace; margin:24px; }
  h1 { font-size:18px; } .sub { color:#9aa3ad; font-size:13px; margin-bottom:12px; }
  #dose { font-size:22px; margin:10px 0; }
  .cols { display:grid; grid-template-columns:1fr 1fr; gap:16px; }
  .panel { background:#1a1f24; border:1px solid #333; border-radius:8px; padding:16px;
           min-height:220px; white-space:pre-wrap; line-height:1.55; font-size:15px; }
  .panel h2 { font-size:14px; margin:0 0 10px 0; }
  .a h2 { color:#8fd18f; } .b h2 { color:#ffb020; }
  .tok { opacity:.16; } .tok.done { opacity:1; }
  .tok.cur { opacity:1; background:#7a5c00; border-radius:3px; }
  .tok.diff { opacity:1; background:#6e1423; border-radius:3px; }
  .tok.diff.cur { background:#a11; }
  button, select, input { font-size:15px; padding:6px 12px; margin-right:8px; }
  #scrub { width:55%; vertical-align:middle; }
  svg { width:100%; height:auto; background:#1a1f24; border:1px solid #333; border-radius:8px; }
</style></head><body>
<h1 id="title"></h1>
<div class="sub" id="meta"></div>
<svg id="curve" viewBox="0 0 900 180" preserveAspectRatio="none" aria-label="steered dose curve"></svg>
<div id="dose"></div>
<div style="margin:12px 0">
  <button id="play">Play</button>
  <select id="speed"><option value="1">1 tok/s</option><option value="4">4 tok/s</option>
  <option value="8" selected>8 tok/s</option><option value="25">25 tok/s</option></select>
  <input id="scrub" type="range" min="0" max="0" value="0">
</div>
<div class="cols">
  <div class="panel a"><h2>A — plain baseline (dose 0)</h2><div id="ta"></div></div>
  <div class="panel b"><h2 id="bt"></h2><div id="tb"></div></div>
</div>
<p class="sub">Same prompt, greedy, same seed. Red token in B = different from A at the same step.
Dose curve is B fraction(t); A dose is 0 throughout.</p>
<script>
const DATA = __DATA__;
const A = DATA.a, B = DATA.b;
const n = Math.max(A.tokens.length, B.tokens.length);
document.getElementById('title').textContent =
  'A/B - L' + B.meta.layer + 'N' + B.meta.neuron + ' ' + B.meta.schedule + ' vs plain';
document.getElementById('meta').textContent =
  'prompt: ' + JSON.stringify(B.meta.prompt) + ' | B peak dose: ' + B.meta.peak_dose +
  ' | B median: ' + B.meta.median;
document.getElementById('bt').textContent =
  'B - steered (' + B.meta.schedule + ', peak ' + B.meta.peak_dose + ')';
const svg = document.getElementById('curve');
const W = 900, H = 180, M = 30, NS = 'http://www.w3.org/2000/svg';
const X = i => B.tokens.length < 2 ? W/2 : M + (W - 2*M) * i / (B.tokens.length - 1);
const Y = f => H/2 - f * (H/2 - 12);
function el(name, attrs) { const e = document.createElementNS(NS, name);
  for (const k in attrs) e.setAttribute(k, attrs[k]); return e; }
svg.appendChild(el('line', {x1:M, y1:H/2, x2:W-M, y2:H/2, stroke:'#555', 'stroke-width':1}));
svg.appendChild(el('polyline', {points: B.tokens.map((t,i) => X(i).toFixed(1) + ',' + Y(t.fraction).toFixed(1)).join(' '),
  fill:'none', stroke:'#2b6cb0', 'stroke-width':2}));
const trail = el('polyline', {points:'', fill:'none', stroke:'#ffb020', 'stroke-width':3}); svg.appendChild(trail);
const head = el('line', {x1:0, y1:8, x2:0, y2:H-8, stroke:'#ffb020', 'stroke-width':2}); svg.appendChild(head);
const dot = el('circle', {r:6, fill:'#ffb020'}); svg.appendChild(dot);
function spans(elId, run, isB) {
  const host = document.getElementById(elId), out = [];
  run.tokens.forEach((t, i) => {
    const s = document.createElement('span'); s.className = 'tok'; s.textContent = t.chosen_text;
    if (isB) {
      const a = A.tokens[i];
      if (!a || a.chosen_id !== t.chosen_id) s.dataset.diff = '1';
    }
    host.appendChild(s); out.push(s);
  });
  return out;
}
const sa = spans('ta', A, false), sb = spans('tb', B, true);
const doseEl = document.getElementById('dose');
const scrub = document.getElementById('scrub'); scrub.max = n - 1;
let cur = -1, timer = null;
function paint(sp, i) {
  sp.forEach((s, j) => {
    let c = 'tok' + (j < i ? ' done' : j === i ? ' cur' : '');
    if (s.dataset.diff) c += (j <= i ? ' diff' : '');
    if (j === i && s.dataset.diff) c = 'tok diff cur';
    s.className = c;
  });
}
function show(i) {
  cur = Math.max(-1, Math.min(n - 1, i));
  paint(sa, cur); paint(sb, cur);
  trail.setAttribute('points', B.tokens.slice(0, cur + 1).map((t, j) => X(j).toFixed(1) + ',' + Y(t.fraction).toFixed(1)).join(' '));
  if (cur >= 0 && cur < B.tokens.length) {
    head.setAttribute('x1', X(cur)); head.setAttribute('x2', X(cur));
    dot.setAttribute('cx', X(cur)); dot.setAttribute('cy', Y(B.tokens[cur].fraction));
    const t = B.tokens[cur];
    doseEl.textContent = 't=' + t.step + '  B dose=' + t.dose.toFixed(2) +
      '  fraction=' + t.fraction.toFixed(2) + '  B token=' + JSON.stringify(t.chosen_text) +
      '  A token=' + JSON.stringify(cur < A.tokens.length ? A.tokens[cur].chosen_text : '<ended>');
  } else if (cur >= B.tokens.length) {
    doseEl.textContent = 'B ended at token ' + (B.tokens.length - 1) + ' - A continues';
  } else { doseEl.textContent = 'press Play'; }
  scrub.value = Math.max(0, cur);
}
function stop() { clearInterval(timer); timer = null; document.getElementById('play').textContent = 'Play'; }
document.getElementById('play').onclick = () => {
  if (timer) { stop(); return; }
  if (cur >= n - 1) show(-1);
  document.getElementById('play').textContent = 'Pause';
  timer = setInterval(() => { show(cur + 1); if (cur >= n - 1) stop(); },
    1000 / Number(document.getElementById('speed').value));
};
scrub.oninput = () => { stop(); show(Number(scrub.value)); };
show(-1);
</script></body></html>
"""


def load(path):
    rows = [json.loads(l) for l in Path(path).read_text().splitlines() if l.strip()]
    return {"meta": rows[0],
            "tokens": [{k: r[k] for k in
                        ("step", "fraction", "dose", "entropy", "chosen_id", "chosen_text")}
                       for r in rows if r.get("type") == "token"]}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("baseline")
    p.add_argument("steered")
    p.add_argument("--out", default="ab_viewer.html")
    a = p.parse_args()
    data = {"a": load(a.baseline), "b": load(a.steered)}
    if data["a"]["meta"].get("peak_dose") != 0:
        raise SystemExit("warning: baseline file peak_dose is not 0")
    payload = json.dumps(data).replace("</", "<\\/")
    Path(a.out).write_text(HTML.replace("__DATA__", payload))
    print(f"wrote {a.out} (A {len(data['a']['tokens'])} tokens, "
          f"B {len(data['b']['tokens'])} tokens)")


if __name__ == "__main__":
    main()
