# Phase 6 target hunt — self-story prompt (2026-12-11)

Long first-person SELF prompt, 300-token cap, greedy. Marker counts per 50-token segment. Target flags computed in `analyze_phase6.py`.

| neuron | run | tokens | EOS | segment markers (50tok) | first marker token |
|---|---|---:|---|---|
| michael_jackson | baseline dose0 | 300 | no (cap) | [0, 0, 0, 0, 0, 0] | None |
| michael_jackson | constant | 300 | no (cap) | [0, 0, 0, 0, 0, 0] | None |
| michael_jackson | pulse0-2 | 71 | yes | [0, 0] | None |
| michael_jackson | double_pulse | 300 | no (cap) | [0, 0, 0, 0, 0, 0] | None |
| michael_jackson | step@90 | 300 | no (cap) | [0, 0, 0, 0, 0, 0] | None |
| michael_jackson | sine12 | 300 | no (cap) | [0, 0, 0, 0, 0, 0] | None |
| michael_jackson | sine24 | 300 | no (cap) | [0, 0, 0, 0, 0, 0] | None |
| lover_warmth_register | baseline dose0 | 300 | no (cap) | [0, 0, 0, 0, 0, 0] | None |
| lover_warmth_register | constant | 300 | no (cap) | [0, 0, 1, 1, 1, 0] | 128 |
| lover_warmth_register | pulse0-2 | 300 | no (cap) | [0, 0, 0, 0, 0, 2] | 254 |
| lover_warmth_register | double_pulse | 300 | no (cap) | [0, 0, 0, 1, 0, 1] | 169 |
| lover_warmth_register | step@90 | 300 | no (cap) | [0, 0, 0, 1, 1, 1] | 155 |
| lover_warmth_register | sine12 | 300 | no (cap) | [0, 0, 0, 0, 1, 0] | 245 |
| lover_warmth_register | sine24 | 300 | no (cap) | [0, 0, 0, 0, 0, 0] | None |
| threat_L16N6119 | baseline dose0 | 300 | no (cap) | [0, 0, 0, 0, 0, 0] | None |
| threat_L16N6119 | constant | 202 | yes | [0, 0, 0, 0, 0] | None |
| threat_L16N6119 | pulse0-2 | 300 | no (cap) | [0, 0, 0, 0, 0, 0] | None |
| threat_L16N6119 | double_pulse | 300 | no (cap) | [0, 0, 0, 0, 0, 0] | None |
| threat_L16N6119 | step@90 | 300 | no (cap) | [0, 0, 0, 0, 0, 0] | None |
| threat_L16N6119 | sine12 | 300 | no (cap) | [0, 0, 0, 0, 0, 0] | None |
| threat_L16N6119 | sine24 | 300 | no (cap) | [0, 0, 0, 0, 0, 0] | None |
| michael_jackson | sine20 | 300 | no (cap) | [0, 0, 0, 0, 0, 0] | None |
| lover_warmth_register | sine20 | 300 | no (cap) | [0, 0, 0, 0, 0, 0] | None |

## Target flags

- A reappear? michael_jackson double_pulse segs=[0, 0, 0, 0, 0, 0] -> no
- B lasting pulse? michael_jackson pulse0-2 markers tok200+ = 0 vs baseline 0 -> no
- C overwrite? michael_jackson step@90 first marker token = None -> no
- D sine rhythm? michael_jackson sine12: sentence-length corr=0.042 (n=11), marker density peak=0.0 trough=0.0
- D sine rhythm? michael_jackson sine20: sentence-length corr=-0.053 (n=10), marker density peak=0.0 trough=0.0
- D sine rhythm? michael_jackson sine24: sentence-length corr=0.344 (n=10), marker density peak=0.0 trough=0.0
- A reappear? lover_warmth_register double_pulse segs=[0, 0, 0, 1, 0, 1] -> no
- B lasting pulse? lover_warmth_register pulse0-2 markers tok200+ = 2 vs baseline 0 -> YES
- C overwrite? lover_warmth_register step@90 first marker token = 155 -> YES
- D sine rhythm? lover_warmth_register sine12: sentence-length corr=0.45 (n=10), marker density peak=0.0 trough=0.0
- D sine rhythm? lover_warmth_register sine20: sentence-length corr=0.079 (n=10), marker density peak=0.0 trough=0.0
- D sine rhythm? lover_warmth_register sine24: sentence-length corr=-0.032 (n=9), marker density peak=0.0 trough=0.0
- A reappear? threat_L16N6119 double_pulse segs=[0, 0, 0, 0, 0, 0] -> no
- B lasting pulse? threat_L16N6119 pulse0-2 markers tok200+ = 0 vs baseline 0 -> no
- C overwrite? threat_L16N6119 step@90 first marker token = None -> no
- D sine rhythm? threat_L16N6119 sine12: sentence-length corr=0.589 (n=11), marker density peak=0.0 trough=0.0
- D sine rhythm? threat_L16N6119 sine24: sentence-length corr=0.006 (n=11), marker density peak=0.0 trough=0.0

Caveats: marker words are proxies; lover list is broad (incl. empathy/kindness) and threat list is a single word; n=1 greedy per cell; correlation on <20 sentences is weak evidence.
