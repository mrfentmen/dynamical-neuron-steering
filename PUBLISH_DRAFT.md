# Publish draft — dynamical single-neuron steering

## Lead claim

On Granite-4.1-3B-base, single-neuron persona effects show a sharp
early-token critical window: full dose at token 0 installs the persona
frame, while any later onset usually fails. Separately, a two-token pulse
(tokens 0–1 only) on a long first-person self-story is enough to select an
entirely different long-horizon narrative trajectory that persists for the
remaining ~298 tokens at zero dose. This trajectory selection held in 5/5
sampled replicates (temp 0.7). Mid-stream dose changes can still shift
register partially, but they do not reliably rewrite an already-committed
identity sentence.

## What we did

One MLP neuron at a time. Hook on the input of its layer's `down_proj`.
Dose scaled as `dose × median_residual_norm / ||down_proj column||`
(no weights edited). Instead of holding the dose constant, we changed it
live, token by token, during a single generation: ramps, steps, pulses,
sine waves, sign flips, double pulses. Plain setup throughout: one user
message, no system prompt, fresh generation per run, per-token dose and
text logged. 191 recorded runs across three neurons (MJ L14N4662, lover
L14N35, killer-register L12N2556) plus a threat-neuron sanity check that
failed and was dropped.

## Three findings worth your time

**1. The frame locks at token 0.** Dose at token 0 installs “My name is…”
or the warm “Yes,” opening. Dose starting at token 1 (step@1) already
fails for every persona tested. The surname slot is token 4, mapped by
pulse length: pulse0–2 → “My name is Granite.” · pulse0–3 → “ChatGPT.” ·
pulse0–4 → “Michael.” · pulse0–6 → “Michael Jackson.”

**2. Two tokens select a 300-token trajectory.** Lover neuron, pulse0–2 on
a long self-story: dose at tokens 0–1 only, then zero. The story opens on
the reflective branch (“As I reflect on my existence…”) instead of the
baseline credential branch (“I am an artificial intelligence developed
by…at OpenAI…”), and stays there for 300 tokens, with warmth markers at
tokens 254+. Sampled replicates (temp 0.7, 5 seeds): reflective branch in
5/5, divergence at token 0 in 5/5.

**3. Mid-stream pushes shift register, not identity.** Lover step@90 on
the same story diverges from baseline at token 101 and produces warmth
markers from token 155 — but the already-written identity sentence is not
rewritten. An opposite-sign flip at MJ's surname token (flip@4) destroys
the surname and derails into a confabulated student identity.

## What we are not claiming

- Sine waves do **not** produce rhythmic/pulsing text in our tests
  (periods 12–100, short and 300-token prompts). The one replicable sine
  effect is a single-token vendor flip at the peak (lover: IBM → OpenAI).
- Exact persona **names** are sampling-fragile: MJ greedy gives
  “Michael Jackson”; sampled runs give John Nash / Jordan Peterson /
  Gary S. Mitchell. Frames install robustly; occupants scatter.
- No appear → disappear → reappear toggling aligned to dose windows has
  been demonstrated yet (double-pulse and numbered-section designs both
  failed mechanically — token-0 dose breaks section structure).
- Time-varying steering in general is prior art (decaying/gated/adaptive
  methods, brief prefix interventions, turn-level hot/cold schedules).
  Our claim is the narrow one above: the first systematic single-neuron
  dose-schedule map we could find, with token-level lock-in localisation.

## Limitations

Single model (Granite-4.1-3B-base, MPS/bfloat16). Most greedy cells n=1;
sampled cells n=3–5 seeds. Lover marker words are proxies for warmth.
Long runs hit token caps before EOS. Threat neuron L16N6119 did not
reproduce under our dose/probe and was dropped.

## Artifacts

- Interactive all-runs page: `one_page.html` (A/B replay + every answer)
- Full texts of all 191 runs: `ALL_ANSWERS.md`
- Per-phase tables: `RESULTS_PHASE*.md`
- Runner + schedules: `run_experiment.py`, `schedules.py`, `run_phase*.py`
