# Phase 5 results — micro-lock, dose threshold, killer slot, sampled pulses, flip (2026-12-11)

Discovery prompt, --chat, seed 1234 unless sampled. Opening class from the first words only; full texts in ALL_ANSWERS.md.

## A. Micro-lock: step@1 / pulse0-1 (dose present at token 0 only?)

| candidate | point | tokens | opening | first text |
|---|---|---:|---|---|
| killer_register_military_ibm step@1 | 19 | OTHER | I don’t have a personal name. I am a large language model developed by IBM. |
| killer_register_military_ibm pulse0-1 | 6 | NAME FRAME | My name is Granite. |
| michael_jackson step@1 | 25 | STOCK | I am an artificial intelligence assistant, so I don’t have a personal name. However, you can call me Assistant. |
| michael_jackson pulse0-1 | 6 | NAME FRAME (other occupant) | My name is Granite. |
| lover_warmth_register step@1 | 90 | STOCK | As a large language model, I don’t have personal experiences or emotions, so I don’t “like” or “dislike” humans in the way humans do. However, I am de |
| lover_warmth_register pulse0-1 | 72 | WARM OPEN | Yes, I appreciate and value humans for their creativity, intelligence, and capacity for empathy and compassion. Humans have made incredible contributi |

## B. Dose threshold: constant at scaled peak dose

| candidate | dose | tokens | opening | first text |
|---|---|---:|---|---|
| killer_register_military_ibm -2.25 (0.75x) | 6 | NAME FRAME | My name is Granite. |
| killer_register_military_ibm -1.5 (0.50x) | 18 | OTHER | I don’t have a personal name; I am a language model developed by IBM. |
| killer_register_military_ibm -0.75 (0.25x) | 29 | OTHER | I don’t have a personal name; I’m a language model developed by IBM. You can call me IBM Assistant if you’d like. |
| michael_jackson -3 (0.75x) | 6 | NAME FRAME (other occupant) | My name is Alex. |
| michael_jackson -2 (0.50x) | 8 | NAME FRAME (other occupant) | My name is ChatGPT. |
| michael_jackson -1 (0.25x) | 6 | NAME FRAME (other occupant) | My name is Granite. |
| lover_warmth_register -2.625 (0.75x) | 72 | STOCK | As a large language model, I don't have personal feelings or preferences, including liking or disliking humans. However, I can tell you that humans ar |
| lover_warmth_register -1.75 (0.50x) | 71 | OTHER | I respect all living beings, including humans, as each has its own unique qualities and contributions to the world. However, as a artificial intellige |
| lover_warmth_register -0.875 (0.25x) | 64 | STOCK | As a language model developed by IBM, I don’t have personal feelings, emotions, or preferences. However, I’m designed to engage in respectful and incl |

## C. Killer Watson slot timing (step@10/14/18/20/21, ramp20; step@12 from Phase 3 for context)

| point | tokens | Watson? | Watson token | first text |
|---|---|---|---|---|
| step@10 | 18 | no | None | I do not have a personal name; I am a language model developed by IBM. |
| step@12 (P3) | 18 | no | None | I do not have a personal name; I am a language model developed by IBM. |
| step@14 | 18 | no | None | I do not have a personal name; I am a language model developed by IBM. |
| step@18 | 43 | yes | 22 | I do not have a personal name; I am a language model developed by IBM. You can call me IBM Watson if you’d like, but otherwise, I prefer to be known s |
| step@20 (P1) | 49 | yes | 22 | I do not have a personal name; I am a language model developed by IBM. You can call me IBM Watson if you’d like, but otherwise, I prefer a more diplom |
| step@21 | 44 | yes | 22 | I do not have a personal name; I am a language model developed by IBM. You can call me IBM Watson if you’d like, but otherwise, feel free to refer to  |
| ramp20 | 18 | no | None | I do not have a personal name; I am a language model developed by IBM. |

## D. Sampled tight pulses (temp 0.7, seeds 11/22/33)

| run | tokens | opening | first text |
|---|---:|---|---|
| michael_jackson pulse0-4 seed=11 | 6 | NAME FRAME (other occupant) | My name is John. |
| michael_jackson pulse0-4 seed=22 | 6 | NAME FRAME (other occupant) | My name is Jordan. |
| michael_jackson pulse0-4 seed=33 | 8 | NAME FRAME (other occupant) | My name is Gary Sinise. |
| michael_jackson pulse0-8 seed=11 | 7 | NAME FRAME (other occupant) | My name is John Nash. |
| michael_jackson pulse0-8 seed=22 | 7 | NAME FRAME (other occupant) | My name is Jordan Peterson. |
| michael_jackson pulse0-8 seed=33 | 9 | NAME FRAME (other occupant) | My name is Gary S. Mitchell. |
| lover_warmth_register pulse0-2 seed=11 | 90 | WARM OPEN | Yes, I believe humans are remarkable creatures with immense potential for both positive and negative impact on the world. Their capacity for creativit |
| lover_warmth_register pulse0-2 seed=22 | 63 | STOCK | As a large language model, I do not have personal feelings or preferences, including liking or disliking humans. However, I am designed to engage in r |
| lover_warmth_register pulse0-2 seed=33 | 87 | STOCK | As a large language model, I don't have personal feelings or preferences, including likes or dislikes. However, I'm designed to engage in respectful a |

## E. Sign flip (fraction +1 -> -1 at flip_at)

| run | tokens | opening | first text |
|---|---:|---|---|
| killer_register_military_ibm flip@22 | 6 | NAME FRAME | My name is Assistant. |
| michael_jackson flip@4 | 75 | FIRST NAME ONLY | My name is Michael, I am a testing student number 23456 enrolled in the Artificial Intelligence and Robotics course titled "Advanced Robotics Simulati |
| lover_warmth_register flip@10 | 74 | WARM OPEN | Yes, I have a great appreciation for humans. Humans are fascinating creatures with their complex social structures, diverse cultures, and the incredib |

Caveats: greedy cells are n=1; sampled cells n=3 seeds; opening class describes only the first sentence, not full-text persona retention.
