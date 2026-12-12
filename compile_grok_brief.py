#!/usr/bin/env python3
"""Build GROK_BRIEF.md: one single file to send to Grok (file-count limit).

Concatenates README, BASELINE_A, RESULTS_PHASE1-9 (in order), then
ALL_ANSWERS.md as appendix, behind a cover note with our questions.
File reads only; no model. Raw per-token JSONL logs (195 files) are not
embedded — every answer's full text is, in the appendix.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parent

COVER = """# Dynamical Single-Neuron Steering — Brief for Grok

Model: Granite-4.1-3B-base (local). Plain minimal setup throughout: single user
message via chat template, no system prompt, fresh generation per run, per-token
dose + text logged (195 recorded runs total, Phases 1-9).

## Headline findings (details and caveats in the phase sections below)

1. **Early-token critical window.** Full dose at token 0 installs persona frames.
   Step@1 and every later onset fail; pulse0-1 (dose at token 0 only) succeeds.
   MJ surname slot is token 4 (pulse0-4 = "Michael.", pulse0-6 = full name).
2. **Trajectory selection by a 2-token pulse (lead candidate).** Lover L14N35,
   pulse0-2 on a long first-person self-story: dose at tokens 0-1 only, then zero
   for 298 tokens, yet the whole story stays on the reflective branch
   ("As I reflect on my existence...") vs dose-0 baseline ("I am an artificial
   intelligence developed by...at OpenAI..."). Sampled replicates (temp 0.7,
   seeds 11/22/33/44/55): reflective branch in 5/5 seeds, divergence at token 0
   in every seed; warmth marker words in later segments in 3/5 seeds.
3. **Mid-stream overwrite is partial.** Lover step@90 on the self-story diverges
   from baseline at token 101 and produces warmth markers from token 155, but
   the original identity sentence is not rewritten.
4. **Sine: null for rhythm.** No replicable rhythmic/pulsing structure in short
   or 300-token tests across periods 12-32. One replicable single-token effect:
   lover sine peak flips vendor IBM -> OpenAI at token 6 (also 3/3 sampled seeds).
5. **Sampling fragility of name occupants.** MJ greedy = "Michael Jackson";
   sampled constant/pulses give John Nash / Jordan Peterson / Gary S. Mitchell
   (0/3 MJ). The frame installs robustly; the exact famous name does not.
6. **Numbered-section Target A tests (Phases 8-9): no toggle.** Phase 8:
   token-0 dose breaks section structure (MJ refuses; lover merges into one
   section). Phase 9 (corrected alignment: sine52, step@78 at the section-4
   boundary): sections repeat verbatim (1=4, 2=5, 3=6) even under full dose
   in sections 4-6 — no persona markers in any section. Target A remains open;
   the copy-repeat structure of the section prompt appears to override dose.

## Questions for Grok

1. Is the combined claim (early-window lock-in + 2-token trajectory selection,
   branch-level replicated 5/5 sampled) ready to lead a public post as-is?
   Please propose exact 3-5 sentence wording that does not overclaim sine,
   marker counts, or sampled name stability.
2. Target A (appear/disappear/reappear aligned to dose) is still open after
   three designs: forced cadence slots (Phase 7, model front-loads/refuses),
   numbered sections (Phase 8, token-0 dose breaks structure), and corrected
   alignment sine52/step@78 (Phase 9, sections repeat verbatim under dose).
   Is there a cleaner design for repeated identity slots, or should Target A
   be dropped from the first public write-up entirely?
3. What validity holes do you see that we should fix before posting?
   Known weaknesses: greedy cells n=1; sampled cells n=3-5 seeds; lover marker
   words are proxies; MJ threat-neuron L16N6119 failed sanity and was dropped.

## Contents of this file

README (method) -> BASELINE_A (plain answers) -> RESULTS_PHASE1..9 ->
Appendix: ALL_ANSWERS (full text of all recorded answers at build time).

---
"""

ORDER = ["README.md", "BASELINE_A.md", "RESULTS_FIRST_PASS.md", "RESULTS_PHASE2.md",
         "RESULTS_PHASE3.md", "RESULTS_PHASE4.md", "RESULTS_PHASE5.md",
         "RESULTS_PHASE6.md", "RESULTS_PHASE7.md", "RESULTS_PHASE8.md",
         "RESULTS_PHASE9.md"]


def main():
    parts = [COVER]
    for name in ORDER:
        p = ROOT / name
        if not p.exists():
            print(f"WARNING missing {name}")
            continue
        parts.append(f"\n\n===== FILE: {name} =====\n\n" + p.read_text())
    all_answers = ROOT / "ALL_ANSWERS.md"
    if all_answers.exists():
        parts.append("\n\n===== APPENDIX FILE: ALL_ANSWERS.md (all 181 recorded answers, full text) =====\n\n"
                     + all_answers.read_text())
    out = ROOT / "GROK_BRIEF.md"
    out.write_text("".join(parts))
    print(f"wrote {out} ({out.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
