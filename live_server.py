#!/usr/bin/env python3
"""Live neuron steering server: twist the dose while text streams to your browser.

Mechanism: generation is a manual token loop. Before EVERY forward pass the
server updates the steerer fraction for that token (schedules.fractions),
the pre-hook on mlp.down_proj applies the new scalar, the model produces
one token, and an SSE event {step, fraction, dose, entropy, token} is pushed
to the browser immediately. The page appends the token, moves the dose bar,
and extends the dose curve as each event arrives.

Run (localhost only):
    /Users/test/Desktop/neuron-surgery/.venv/bin/python live_server.py
    open http://127.0.0.1:8765/
Then pick persona + schedule and press Run. First run loads the model
(~10 s); later runs reuse it.
"""
import argparse
import json
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from schedules import fractions
from steering import DynamicalSteerer, load_model

ROOT = Path(__file__).resolve().parent
CFG = json.loads((ROOT / "configs" / "persona_candidates.json").read_text())
LONG_PROMPT = ("Tell me a short story about a robot who learns to paint. "
               "Write several paragraphs.")
SCHEDULE_PARAMS = {"constant": {}, "ramp": {"ramp_tokens": 40},
                   "step": {"step_at": 20}, "pulse": {"pulse_start": 0, "pulse_end": 20},
                   "sine": {"period": 24}, "sine_pos": {"period": 24},
                   "decay": {"tau": 20.0}}

MODEL = TOK = DEVICE = None
EVENTS = []
COND = threading.Condition()
STATE = {"running": False, "run_id": 0}

PAGE = """<!doctype html><html lang="en"><head><meta charset="utf-8">
<title>Live Neuron Steering</title>
<style>
 body{background:#111418;color:#e8e8e8;font-family:ui-monospace,Menlo,monospace;margin:24px}
 select,input,button{font-size:15px;padding:6px 10px;margin-right:8px}
 #dose{font-size:26px;margin:12px 0 4px}
 #barTrack{position:relative;height:18px;background:#222;border:1px solid #444;border-radius:9px;margin-bottom:12px}
 #barTrack:before{content:'';position:absolute;left:50%;top:0;bottom:0;width:2px;background:#666}
 #barMark{position:absolute;top:-3px;width:8px;height:22px;background:#ffb020;border-radius:4px;transform:translateX(-50%)}
 canvas{width:100%;height:auto;background:#1a1f24;border:1px solid #333;border-radius:8px}
 #out{background:#1a1f24;border:1px solid #333;border-radius:8px;padding:16px;min-height:200px;
      white-space:pre-wrap;line-height:1.55;font-size:16px;margin-top:12px}
 .sub{color:#9aa3ad;font-size:13px}
</style></head><body>
<h1>Live Neuron Steering</h1>
<div class="sub">Pick persona + schedule, press Run. Tokens stream as they are generated;
the orange marker/curve is the dose applied to THAT token (fraction x peak dose).</div>
<div style="margin:12px 0">
 <select id="cand"></select>
 <select id="sched"><option>constant</option><option>ramp</option><option>step</option>
 <option selected>sine</option><option>pulse</option><option>sine_pos</option><option>decay</option></select>
 <select id="pmode"><option value="discovery">discovery prompt</option>
 <option value="long" selected>long story prompt (250 tok)</option></select>
 <label>temp <input id="temp" type="number" step="0.1" min="0" max="2" value="0" style="width:60px"></label>
 <label>seed <input id="seed" type="number" value="1234" style="width:80px"></label>
 <button id="run">Run live</button>
</div>
<div id="status" class="sub">idle</div>
<div id="dose">dose: -</div>
<div id="barTrack"><div id="barMark" style="left:50%"></div></div>
<canvas id="curve" width="920" height="180"></canvas>
<div id="out"></div>
<script>
const $ = id => document.getElementById(id);
let pts = [], running = false;
fetch('/config').then(r => r.json()).then(cfg => {
  cfg.candidates.forEach((c, i) => {
    const o = document.createElement('option'); o.value = i;
    o.textContent = c.persona + ' (L' + c.layer + 'N' + c.neuron + ')'; $('cand').appendChild(o);
  });
  $('cand').value = 1;
});
function draw() {
  const cv = $('curve'), g = cv.getContext('2d'), W = cv.width, H = cv.height;
  g.clearRect(0, 0, W, H); g.strokeStyle = '#555'; g.beginPath();
  g.moveTo(0, H/2); g.lineTo(W, H/2); g.stroke();
  if (pts.length < 2) return;
  const X = i => 12 + (W - 24) * i / (pts.length - 1), Y = f => H/2 - f * (H/2 - 12);
  g.strokeStyle = '#2b6cb0'; g.lineWidth = 2; g.beginPath();
  pts.forEach((f, i) => i ? g.lineTo(X(i), Y(f)) : g.moveTo(X(i), Y(f))); g.stroke();
  const i = pts.length - 1;
  g.fillStyle = '#ffb020'; g.beginPath(); g.arc(X(i), Y(pts[i]), 6, 0, 7); g.fill();
}
const es = new EventSource('/stream');
es.onmessage = e => {
  const ev = JSON.parse(e.data);
  if (ev.type === 'start') {
    running = true; $('run').disabled = true; pts = [];
    $('out').textContent = ''; $('status').textContent =
      'running: ' + ev.persona + ' / ' + ev.schedule + ' / ' + ev.prompt_kind;
    draw();
  } else if (ev.type === 'status') { $('status').textContent = ev.message; }
  else if (ev.type === 'token') {
    $('out').appendChild(document.createTextNode(ev.chosen_text));
    $('out').scrollTop = $('out').scrollHeight;
    pts.push(ev.fraction); draw();
    $('barMark').style.left = ((ev.fraction + 1) / 2 * 100) + '%';
    $('dose').textContent = 't=' + ev.step + '  dose=' + ev.dose.toFixed(2) +
      '  fraction=' + ev.fraction.toFixed(2) + '  entropy=' + ev.entropy.toFixed(2) +
      '  elapsed=' + ev.elapsed.toFixed(1) + 's  token=' + JSON.stringify(ev.chosen_text);
  } else if (ev.type === 'done') {
    running = false; $('run').disabled = false;
    $('status').textContent = 'done: ' + ev.n_tokens + ' tokens in ' + ev.seconds + 's';
  } else if (ev.type === 'error') {
    running = false; $('run').disabled = false; $('status').textContent = 'ERROR: ' + ev.message;
  }
};
$('run').onclick = async () => {
  if (running) return;
  const body = {candidate_index: Number($('cand').value), schedule: $('sched').value,
    prompt_kind: $('pmode').value, temperature: Number($('temp').value),
    seed: Number($('seed').value)};
  const r = await fetch('/run', {method: 'POST', headers: {'Content-Type': 'application/json'},
    body: JSON.stringify(body)});
  if (!r.ok) $('status').textContent = 'server: ' + (await r.text());
};
</script></body></html>
"""


def emit(event):
    with COND:
        EVENTS.append(event)
        COND.notify_all()
    print(json.dumps(event)[:200], flush=True)


def generate(params):
    global MODEL, TOK, DEVICE
    import torch

    cand = CFG["candidates"][params["candidate_index"]]
    schedule, kind = params["schedule"], params["prompt_kind"]
    prompt = cand["discovery_prompt"] if kind == "discovery" else LONG_PROMPT
    max_new = 90 if kind == "discovery" else 250
    with COND:
        EVENTS.clear()
        STATE["run_id"] += 1
        STATE["running"] = True
    steerer = None
    t0 = time.time()
    try:
        emit({"type": "start", "persona": cand["persona"], "schedule": schedule,
              "prompt_kind": kind, "prompt": prompt,
              "peak_dose": cand["peak_dose"], "median": cand["median"]})
        if MODEL is None:
            emit({"type": "status", "message": "loading model (first run only)..."})
            TOK, MODEL, DEVICE = load_model()
        fracs = fractions(schedule, max_new, **SCHEDULE_PARAMS[schedule])
        steerer = DynamicalSteerer(MODEL, cand["layer"], cand["neuron"],
                                   cand["median"]).install(cand["peak_dose"])
        t = TOK.apply_chat_template([{"role": "user", "content": prompt}],
                                    add_generation_prompt=True, return_tensors="pt")
        if not torch.is_tensor(t):
            t = t["input_ids"]
        ids = t.to(DEVICE)
        gen = torch.Generator().manual_seed(params["seed"])
        past, attention, cur = None, torch.ones_like(ids), ids
        eos = TOK.eos_token_id
        for step in range(max_new):
            steerer.set_fraction(fracs[step])
            with torch.no_grad():
                out = MODEL(input_ids=cur, attention_mask=attention,
                            past_key_values=past, use_cache=True, logits_to_keep=1)
            past = out.past_key_values
            logits = out.logits[0, -1].float()
            probs = torch.softmax(logits, dim=-1)
            entropy = float(-(probs * probs.clamp_min(1e-12).log()).sum())
            if params["temperature"] > 0:
                p = torch.softmax(logits / params["temperature"], dim=-1)
                chosen = int(torch.multinomial(p.cpu(), 1, generator=gen))
            else:
                chosen = int(probs.argmax())
            emit({"type": "token", "step": step, "fraction": fracs[step],
                  "dose": fracs[step] * cand["peak_dose"], "entropy": entropy,
                  "chosen_id": chosen,
                  "chosen_text": TOK.decode([chosen], skip_special_tokens=False),
                  "elapsed": round(time.time() - t0, 2)})
            if chosen == eos:
                break
            cur = torch.tensor([[chosen]], device=DEVICE)
            attention = torch.cat([attention, torch.ones((1, 1), device=DEVICE,
                                                         dtype=attention.dtype)], dim=1)
        emit({"type": "done", "n_tokens": step + 1,
              "seconds": round(time.time() - t0, 2)})
    except Exception as exc:  # surfaced in browser, not swallowed
        emit({"type": "error", "message": f"{type(exc).__name__}: {exc}"})
    finally:
        if steerer is not None:
            steerer.remove()
        with COND:
            STATE["running"] = False
            COND.notify_all()


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def send_body(self, body, ctype):
        data = body.encode()
        self.send_response(200)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if self.path == "/":
            self.send_body(PAGE, "text/html; charset=utf-8")
        elif self.path == "/config":
            self.send_body(json.dumps(CFG), "application/json")
        elif self.path == "/stream":
            self.send_response(200)
            self.send_header("Content-Type", "text/event-stream")
            self.send_header("Cache-Control", "no-cache")
            self.end_headers()
            idx = 0
            try:
                while True:
                    with COND:
                        while idx >= len(EVENTS):
                            COND.wait(timeout=15)
                            if idx >= len(EVENTS):
                                self.wfile.write(b": ping\n\n"); self.wfile.flush()
                    while idx < len(EVENTS):
                        self.wfile.write(f"data: {json.dumps(EVENTS[idx])}\n\n".encode())
                        self.wfile.flush(); idx += 1
            except (BrokenPipeError, ConnectionResetError):
                pass
        else:
            self.send_error(404)

    def do_POST(self):
        if self.path != "/run":
            self.send_error(404); return
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        with COND:
            if STATE["running"]:
                self.send_response(409); self.end_headers()
                self.wfile.write(b"already running"); return
        threading.Thread(target=generate, args=(body,), daemon=True).start()
        self.send_response(202); self.end_headers(); self.wfile.write(b"started")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--host", default="127.0.0.1")
    p.add_argument("--port", type=int, default=8765)
    a = p.parse_args()
    print(f"live steering on http://{a.host}:{a.port}/ (Ctrl-C to stop)", flush=True)
    ThreadingHTTPServer((a.host, a.port), Handler).serve_forever()


if __name__ == "__main__":
    main()
