#!/usr/bin/env python3
"""Turn one results/*.jsonl into a self-contained viewer.html (no server, no deps).

Open the HTML in a browser and press Play: the dose curve playhead moves,
the dose readout updates, and the generated text appears token by token
in sync. Example:
    python3 make_viewer.py results/20261210T193847_L14_N35_sine_s1234.jsonl
    open viewer.html
"""
import argparse
import json
from pathlib import Path

HTML = """<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<title>Live Neuron Steering Viewer</title>
<style>
  body { background:#111418; color:#e8e8e8; font-family:ui-monospace,Menlo,monospace; margin:24px; }
  h1 { font-size:18px; } .sub { color:#9aa3ad; font-size:13px; margin-bottom:12px; }
  #dose { font-size:28px; margin:10px 0; }
  #text { background:#1a1f24; border:1px solid #333; border-radius:8px; padding:16px;
          min-height:180px; white-space:pre-wrap; line-height:1.5; font-size:16px; }
  .tok { opacity:.16; } .tok.done { opacity:1; } .tok.cur { opacity:1; background:#7a5c00; border-radius:3px; }
  button, select, input { font-size:15px; padding:6px 12px; margin-right:8px; }
  #scrub { width:55%; vertical-align:middle; }
  svg { width:100%; height:auto; background:#1a1f24; border:1px solid #333; border-radius:8px; }
</style></head><body>
<h1 id="title"></h1>
<div class="sub" id="meta"></div>
<svg id="curve" viewBox="0 0 900 220" preserveAspectRatio="none" aria-label="dose curve"></svg>
<div id="dose"></div>
<div style="margin:12px 0">
  <button id="play">Play</button>
  <select id="speed"><option value="1">1 tok/s</option><option value="4">4 tok/s</option>
  <option value="8" selected>8 tok/s</option><option value="25">25 tok/s</option></select>
  <input id="scrub" type="range" min="0" max="0" value="0">
</div>
<div id="text"></div>
<p class="sub">Dose curve = fraction(t) x peak dose. Curve.y: +fraction up, -fraction down.
The highlighted token is the one being generated under the shown dose.</p>
<script>
const DATA = __DATA__;
const toks = DATA.tokens, meta = DATA.meta;
document.getElementById('title').textContent =
  'L' + meta.layer + ' N' + meta.neuron + ' - ' + meta.schedule;
document.getElementById('meta').textContent =
  'prompt: ' + JSON.stringify(meta.prompt) + ' | peak dose: ' + meta.peak_dose +
  ' | median: ' + meta.median + ' | control: ' + meta.control;
const svg = document.getElementById('curve');
const W = 900, H = 220, M = 30;
const X = i => toks.length < 2 ? W/2 : M + (W - 2*M) * i / (toks.length - 1);
const Y = f => H/2 - f * (H/2 - 14);
const NS = 'http://www.w3.org/2000/svg';
function el(name, attrs) { const e = document.createElementNS(NS, name);
  for (const k in attrs) e.setAttribute(k, attrs[k]); return e; }
svg.appendChild(el('line', {x1:M, y1:H/2, x2:W-M, y2:H/2, stroke:'#555', 'stroke-width':1}));
svg.appendChild(el('text', {x:4, y:16, fill:'#9aa3ad', 'font-size':11})).textContent = '+1';
svg.appendChild(el('text', {x:4, y:H-6, fill:'#9aa3ad', 'font-size':11})).textContent = '-1';
const pts = toks.map((t,i) => X(i).toFixed(1) + ',' + Y(t.fraction).toFixed(1));
svg.appendChild(el('polyline', {points: pts.join(' '), fill:'none', stroke:'#2b6cb0', 'stroke-width':2}));
const trail = el('polyline', {points:'', fill:'none', stroke:'#ffb020', 'stroke-width':3});
svg.appendChild(trail);
const head = el('line', {x1:0, y1:8, x2:0, y2:H-8, stroke:'#ffb020', 'stroke-width':2});
svg.appendChild(head);
const dot = el('circle', {r:6, fill:'#ffb020'}); svg.appendChild(dot);
const textEl = document.getElementById('text');
const spans = toks.map(t => { const s = document.createElement('span');
  s.className = 'tok'; s.textContent = t.chosen_text; textEl.appendChild(s); return s; });
const doseEl = document.getElementById('dose');
const scrub = document.getElementById('scrub'); scrub.max = toks.length - 1;
let cur = -1, timer = null;
function show(i) {
  cur = Math.max(-1, Math.min(toks.length - 1, i));
  spans.forEach((s, j) => { s.className = 'tok' + (j < cur ? ' done' : j === cur ? ' cur' : ''); });
  trail.setAttribute('points', toks.slice(0, cur + 1).map((t, j) => X(j).toFixed(1) + ',' + Y(t.fraction).toFixed(1)).join(' '));
  if (cur >= 0) {
    head.setAttribute('x1', X(cur)); head.setAttribute('x2', X(cur));
    dot.setAttribute('cx', X(cur)); dot.setAttribute('cy', Y(toks[cur].fraction));
    const t = toks[cur];
    doseEl.textContent = 't=' + t.step + '  dose=' + t.dose.toFixed(2) +
      '  fraction=' + t.fraction.toFixed(2) + '  entropy=' +
      (Number.isFinite(t.entropy) ? t.entropy.toFixed(2) : 'nan') + '  token=' + JSON.stringify(t.chosen_text);
  } else { doseEl.textContent = 'press Play'; }
  scrub.value = Math.max(0, cur);
}
function stop() { clearInterval(timer); timer = null; document.getElementById('play').textContent = 'Play'; }
document.getElementById('play').onclick = () => {
  if (timer) { stop(); return; }
  if (cur >= toks.length - 1) show(-1);
  document.getElementById('play').textContent = 'Pause';
  timer = setInterval(() => { show(cur + 1); if (cur >= toks.length - 1) stop(); },
    1000 / Number(document.getElementById('speed').value));
};
scrub.oninput = () => { stop(); show(Number(scrub.value)); };
show(-1);
</script></body></html>
"""


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("jsonl")
    p.add_argument("--out", default="viewer.html")
    a = p.parse_args()

    rows = [json.loads(l) for l in Path(a.jsonl).read_text().splitlines() if l.strip()]
    data = {"meta": rows[0],
            "tokens": [{k: r[k] for k in
                        ("step", "fraction", "dose", "entropy", "chosen_text")}
                       for r in rows if r.get("type") == "token"]}
    payload = json.dumps(data).replace("</", "<\\/")
    out = Path(a.out)
    out.write_text(HTML.replace("__DATA__", payload))
    print(f"wrote {out} ({len(data['tokens'])} tokens)")


if __name__ == "__main__":
    main()
