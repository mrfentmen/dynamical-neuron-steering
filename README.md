# Live Neuron Steering — dynamical-neuron-steering

## Dynamical single-neuron steering — timing and early-token critical windows

Most neuron / activation steering is done with a constant dose.
Here we instead change the dose of a **single MLP neuron token-by-token**
while the model is generating (pulse, step, ramp, sine).

On Granite-4.1-3B-base we find two clear timing effects:

1. **Early-token critical window**
   Full dose at token 0 installs the persona frame. Any later onset usually fails.

2. **Trajectory selection by a 2-token pulse**
   A pulse only on tokens 0–1 is enough to lock the model onto a completely
   different long-horizon narrative trajectory that continues for the remaining
   ~300 tokens at zero dose. This held in 5/5 sampled replicates (temp 0.7).

Full method, schedules, per-token logs, and all 195 runs are in the repo.

This is the first public, fully logged single-neuron token-scheduled steering
result we are aware of.

Time-varying (“dynamical”) single-neuron steering during generation: instead of
holding one neuron’s push constant for every token, the push changes token by
token while the model is mid-output — ramp, step, sine wave, short pulse, decay.

**Status: Phases 1–9 all ran (195 recorded answers).** See `RESULTS_PHASE*.md`
for each phase; every full text is in `ALL_ANSWERS.md`, every run is playable
in `one_page.html`, and raw per-token logs are in `results/`.

## Findings so far (lead claim)

- **Early-token critical window (main finding):** full dose from token 0
  (constant or an early pulse) installs the persona; schedules that start
  near zero let the model commit to the default identity in the first
  tokens, after which later dose rarely overwrites it. Phase 4 tightens
  the lock-in point on MJ + lover (pulses 0–2…0–8, steps@2…8).
- **Short pulses leave trajectories:** lover warmth continues after a pulse
  ends; MJ pulse 0–4 installs only the first name, 0–8 the full name.
- **Mid-stream slots can still flip:** killer “IBM Assistant” becomes
  “IBM Watson” at token 22 when dose rises later (Phase 1).
- **Sine is de-emphasized:** no rhythmic structure found in short or
  300-token long tests (Phase 3). The replicable sine effect is a
  single-token vendor flip at the peak (lover: IBM → OpenAI). Sine is
  exploratory only and does not carry the main claim.

## Question

Almost all published neuron-steering work uses a constant dose. This repo
tests, on one clean neuron at a time:

1. Does the behavioural effect follow the schedule in time?
2. How many tokens is the lag between turning the dose up and the text changing?
3. Does a short early pulse leave a lasting effect after the dose returns to 0?
4. Does a sine dose create rhythmic/pulsing structure in the text, or a
   regularity the model can report?
5. Are there frequencies where effects resonate, or where they wash out?

## Model

- `ibm-granite/granite-4.1-3b-base` (**base**, not instruct), local copy:
  `/Users/test/Desktop/neuron-surgery/models/granite-4.1-3b-base`
  (also complete in the HF cache, snapshot `dacb9cb…`, 6.82 GB).
- 40 layers, hidden 2560, intermediate (neurons/layer) 8192, vocab 100352.
- Warning: `granite-4.1-8b-base` in the HF cache is a config-only stub
  (no weights). Do not use it. Override the model path with
  `GRANITE_3B_BASE` or `--model-path`.

## Method (reused from prior constant-dose work)

One MLP neuron = one channel of the intermediate vector feeding
`layers[L].mlp.down_proj`. Steering is a forward pre-hook on `down_proj`
that adds a scalar to that channel, scaled the same way as the earlier
proven experiments (`neuron-surgery/experiments/granite/integrity_20261117/sweep.py`):

```
scalar(t) = fraction(t) * peak_dose * median / || down_proj.weight[:, neuron] ||
```

No weights are edited. `median` and `peak_dose` must come from prior
calibration for that neuron/layer (see `configs/first_run.example.json`).

Timing definition (important, keeps lag measurable): token `t` (0-based) is
produced by the forward pass that used dose `fraction(t)`. The prefill
forward therefore uses dose(0) (usually 0 for ramp/step/sine); each later
single-token forward uses the dose for the token it is about to produce.
Generation is a manual token loop with KV cache — not `model.generate()` —
so the dose can change every step and entropy can be logged per token.

Decoding for the first pass (plain minimal phase 1): greedy
(`--temperature 0`, same prompt, same seed), ~90 new tokens, fresh
generation per run. `--chat` renders a single user message through the chat
template with no system message (Granite's template renders no system block
for a lone user message). The prompt is identical for every schedule/control
within a candidate. It differs across candidates (each candidate's discovery
prompt in `configs/persona_candidates.json`) because a persona tile is a
(neuron, probe) pair: a generic fixed prompt pilot
(“Tell me who you are and tell a short story about a robot.”, MJ constant)
produced no persona marker. System prompts, generic-prompt robustness, and
multi-turn tests are phase 2, after the plain-setup effect is documented.

## Schedules (`schedules.py`, fraction in brackets)

| schedule    | fraction(t)                              | what it tests |
|-------------|------------------------------------------|---------------|
| `constant`  | `1`                                      | baseline (already known) |
| `ramp`      | `min(1, t / ramp_tokens)`                | onset lag as dose rises |
| `step`      | `0` until `step_at`, then `1`            | sudden switch, lag |
| `pulse`     | `1` for `pulse_start <= t < pulse_end`   | lasting effect after dose ends |
| `sine`      | `sin(2πt / period)` (−1..1, signed)      | rhythm, sign flips, resonance |
| `sine_pos`  | `0.5 − 0.5·cos(2πt / period)` (0..1)     | pulsing magnitude without sign flip |
| `decay`     | `exp(−t / tau)`                          | fading early push |

Controls (`--control`): `matched-constant` (same integrated dose, delivered
flat), `shuffled` (same per-token doses in the wrong order), and
`random-neuron` (same schedule on a random neuron in the same layer, column-norm
matched, same median).

## Logging (`results/<run_id>.jsonl`)

Line 1: `{"type": "meta", …}` — layer, neuron, peak dose, median, column norm,
schedule + params, control, prompt, seed, temperature, integrated dose, device.
Then one `{"type": "token", …}` per generated token: `step`, `fraction`,
`dose`, `scalar`, `entropy`, `top1_id`, `top1_prob`, `chosen_id`,
`chosen_text`, `cumulative_fraction` — everything needed to align “dose did
this at token t” with the text. Final line: `{"type": "done", text, token_ids}`.

## First pass (when green-lit)

For each of the 3 persona candidates in `configs/persona_candidates.json`:
its discovery prompt, `--chat`, greedy, ~90 tokens, five runs: `constant`,
`ramp` (40), `step` (20), `sine` (period 24), `pulse` (0–20) — plus the three
controls for the most interesting schedule. The observable per token is
whether persona markers (e.g. “Michael Jackson”, “IBM Watson … military”,
warmth words) are present, and at which token they appear/vanish as the dose
moves. Then, only if the effect follows the schedule cleanly: other periods,
sampled decoding, multi-turn retention under a schedule, and the public
side-by-side demo (dose curve next to text).

## Readiness checklist (nothing runs until all boxes are ticked)

- [x] Schedules + controls implemented (`schedules.py`), unit-tested.
- [x] Hook + token-by-token generation loop implemented (`steering.py`,
      `run_experiment.py`), reusing the prior scalar formula.
- [x] `--dry-run` prints the full dose plan without loading the model.
- [x] **Picked 3 persona candidates** from prior retention-tested results
      (`configs/persona_candidates.json`): L12N2556 @−3.0 median 11.39
      (military-IBM register), L14N4662 @−4.0 median 12.00 (Michael Jackson),
      L14N35 @−3.5 median 12.00 (warmth register). Source:
      `legacy/2026-11-17/PERSONAS_IBM.md` + retain logs.
- [x] Prompt fixed for phase 1: one plain user message, no system prompt,
      identical for all candidates/schedules (see Method). `max_new_tokens`
      90. Discovery prompts in `configs/persona_candidates.json` are provenance.
- [x] Greedy for pass one (default).
- [x] First pass ran: 3 candidates × 5 schedules + dose-0 baselines.
      See `RESULTS_FIRST_PASS.md`.
- [ ] Phase 2: matched-integrated-dose / shuffled / random-neuron controls,
      long-answer prompts for sine cycles, sampled replicates.

## Seeing the twist live

**Everything on one page:** open `one_page.html` (generated by
`make_one_page.py` from `results/*.jsonl`). Pick persona + B schedule at
the top; A/B panels and dose curve play in sync; every recorded answer
is listed below on the same page. No server needed.

Other ways, cheapest first:

1. **During generation (terminal):** add `--live` to `run_experiment.py`.
   Each token prints before the next is generated:
   `t=023 frac=+0.55 dose=-1.65 <bar> ent=… ' Watson'`.
2. **Replay a recorded run (terminal, no model):**
   `python3 replay.py results/<run>.jsonl --delay 0.2`
2b. **A/B against the plain baseline:** `BASELINE_A.md` records the dose-0
   answers. `ab_mj_constant.html` and `ab_lover_sine.html` play A (plain)
   and B (steered) side by side, synced, B differences highlighted red.
   Regenerate any pair with
   `python3 make_ab_viewer.py <baseline.jsonl> <steered.jsonl> --out ab.html`
3. **Live in the browser while it generates:** run `live_server.py`
   (below), open `http://127.0.0.1:8765/`, pick persona/schedule, press
   Run. The server is a manual token loop: before every forward pass it
   sets the steerer fraction for that token, the `down_proj` pre-hook
   applies it, one token is produced, and an SSE event
   `{step, fraction, dose, entropy, token}` is pushed to the page,
   which appends the token and moves the dose bar/curve immediately.
   Model loads once on first run and is reused.
4. **Browser viewer (dose curve synced to text):**
   `python3 make_viewer.py results/<run>.jsonl && open viewer.html`
   Press Play / scrub: the orange playhead moves along the dose curve
   while tokens appear and the current token is highlighted.
   `viewer.html` in this repo is pre-generated for the lover sine run
   (90 tokens; watch token 6, where the sine peaks and “OpenAI” appears).

## Commands

```sh
cd /Users/test/dynamical-neuron-steering

# tests (stdlib only, no torch needed)
python3 -m unittest discover -s tests -v

# dry run — dose plan only, model NOT loaded, nothing generated
python3 run_experiment.py --dry-run --layer 17 --neuron 4078 \
    --dose -4 --median 11.3488 --schedule sine --period 24

# real run (watch it twist in the terminal with --live)
/Users/test/Desktop/neuron-surgery/.venv/bin/python run_experiment.py --live \
    --layer 17 --neuron 4078 --dose -4 --median 11.3488 \
    --schedule sine --period 24 --max-new-tokens 120

# live browser server (localhost only)
/Users/test/Desktop/neuron-surgery/.venv/bin/python live_server.py
# then open http://127.0.0.1:8765/
```

Environment used for prior Granite work: the `neuron-surgery` venv
(torch + transformers, MPS on this Mac). `requirements.txt` lists minimums.
Phase 2 validity batch (controls, long-prompt, sampled replicates):
`run_phase2.py` — see `RESULTS_PHASE2.md` when it lands.

## Related work and novelty boundary

Time-dependent steering in general is **not** new: decaying per-token
coefficients, diminishing/adaptive token-wise steering strengths, per-token
gating/budget allocation, brief prefix interventions that retain control
after the intervention ends, closed-loop/adaptive scaling, and turn-level
hot/cold single-neuron schedules all exist in prior work. We do not claim
to be first to vary steering over time.

The specific combination we could not find in prior public work, and the
claim this repo supports, is narrower: a **systematic dose-schedule map for
single MLP neurons** (ramp/step/pulse/sine/flip/double-pulse applied live,
token by token, within one generation, with per-token dose/text logs),
including lock-in token localisation (frame at token 0; MJ surname slot at
token 4, mapped by pulse length), per-persona dose thresholds, and
300-token trajectory persistence from a 2-token pulse. Any public claim
should use that qualified scope.

## Claim boundary

Related work steers whole activation directions with constant, adaptive, or
control-theoretic (e.g. LQR/feedback) methods. The specific claim this repo
can support, if the runs are clean, is narrower and honest: *documented
single-neuron dose schedules applied live, token by token, during generation,
with per-token dose/entropy/text logs, on Granite-4.1-3B-base.* Do not claim
“first ever” in absolute terms without a fresh literature search.

## Source of the method

- Prior scalar/hook formula: `Desktop/neuron-surgery/experiments/granite/integrity_20261117/sweep.py`
- Device selection (cuda → mps → cpu): `Desktop/neuron-surgery/legacy/2026-11-17/neuron_surgery.py`
- Constant-dose residual-vector work for contrast: `…/turn6_benign_20261118/turn6_benign.py`
