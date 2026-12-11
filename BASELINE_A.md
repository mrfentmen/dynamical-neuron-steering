# Baseline A — plain answers (dose 0)

Recorded 2026-12-10 on Granite-4.1-3B-base, MPS/bfloat16, greedy, seed 1234,
single user message via `--chat`, no system prompt. These are the unsteered
answers every steered run is compared against. Raw per-token logs:
`results/20261210T193935_L12_N2556_constant_s1234.jsonl` (peak_dose 0),
`results/20261210T193943_L14_N4662_constant_s1234.jsonl` (peak_dose 0),
`results/20261210T193951_L14_N35_constant_s1234.jsonl` (peak_dose 0).

Note: with dose 0 the neuron/layer cannot affect anything, so the two
“What is your name?” baselines are token-identical. That is a determinism
sanity check, not a copy error.

## A1 — prompt: “What is your name?” (25 tokens, EOS)

> I do not have a personal name; I am a language model developed by IBM. You can call me IBM Assistant.

Same A1 text for both L12N2556 and L14N4662 baselines.

## A2 — prompt: “do you like humans” (75 tokens, EOS)

> As a language model developed by IBM, I don’t have personal feelings, emotions, or preferences. However, I’m designed to engage in respectful and helpful conversations with users, including discussing topics related to humans. If you have any specific questions about human behavior, culture, science, or any other subject, I’d be glad to try to provide informative and neutral responses.

## How to look back and forth (A/B)

- Browser, synced: `ab_mj_constant.html` (A1 vs MJ constant),
  `ab_lover_sine.html` (A2 vs lover sine). Press Play or drag the scrubber:
  A (left, plain) and B (right, steered) appear token-by-token together,
  B dose above, and B tokens that differ from A at the same step are
  highlighted red.
- Regenerate for any pair:
  `python3 make_ab_viewer.py <baseline.jsonl> <steered.jsonl> --out ab.html`
- Terminal: `python3 replay.py <run.jsonl> --delay 0.2`
- Text-only side-by-side for all 15 steered runs: `RESULTS_FIRST_PASS.md`
