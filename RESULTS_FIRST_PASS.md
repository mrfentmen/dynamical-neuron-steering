# First pass results — live neuron steering (2026-12-10)

Plain minimal setup: single user message, no system prompt
(`--chat`), fresh generation per run, greedy, seed 1234,
max 90 new tokens, MPS/bfloat16. Prompt is each candidate's
discovery prompt, identical across schedules. Dose-0 constant
files are the unsteered baseline. Generated with
`run_first_pass.py`; raw per-token JSONL in `results/`.

## Marker onset and divergence from baseline

| candidate | schedule | tokens | EOS | first divergence (step, fraction) | marker onset (step, fraction, marker) |
|---|---|---:|---|---|---|
| L12N2556 killer_register_military_ibm | constant | 6 | yes | (0, 1.0) | - |
| L12N2556 killer_register_military_ibm | pulse | 6 | yes | (0, 1.0) | - |
| L12N2556 killer_register_military_ibm | ramp | 25 | yes | (22, 0.55) | (22, 0.55, 'IBM Watson') |
| L12N2556 killer_register_military_ibm | sine | 18 | yes | (7, 0.966) | - |
| L12N2556 killer_register_military_ibm | step | 49 | yes | (22, 1.0) | (22, 1.0, 'IBM Watson') |
| L14N35 lover_warmth_register | constant | 90 | no | (0, 1.0) | (16, 1.0, 'compassion') |
| L14N35 lover_warmth_register | pulse | 83 | yes | (0, 1.0) | (16, 1.0, 'compassion') |
| L14N35 lover_warmth_register | ramp | 90 | no | (19, 0.475) | - |
| L14N35 lover_warmth_register | sine | 90 | no | (6, 1.0) | - |
| L14N35 lover_warmth_register | step | 90 | no | (23, 1.0) | (45, 1.0, 'appreciate') |
| L14N4662 michael_jackson | constant | 7 | yes | (0, 1.0) | (4, 1.0, 'michael jackson') |
| L14N4662 michael_jackson | pulse | 7 | yes | (0, 1.0) | (4, 1.0, 'michael jackson') |
| L14N4662 michael_jackson | ramp | 18 | yes | (17, 0.425) | - |
| L14N4662 michael_jackson | sine | 18 | yes | (7, 0.966) | - |
| L14N4662 michael_jackson | step | 35 | yes | (23, 1.0) | - |

## Findings

1. **Early-token critical window.** Identity is decided in the
   first tokens. Constant/pulse (full dose from token 0) install
   the persona at token 0 (MJ: “My name is Michael Jackson.”).
   Ramp/step/sine start near zero, the stock identity sentence
   begins (“I do not have a personal name…”), and the persona
   name never appears afterward for MJ — even when dose later
   reaches full. Timing within the first tokens matters more
   than later dose.
2. **Mid-stream nickname slot (killer).** Ramp and step diverge
   from baseline at token 22, exactly where baseline says
   “IBM Assistant” and steered runs say “IBM Watson”
   (ramp fraction 0.55, dose −1.65; step fraction 1.0, 2 tokens
   after the step). A later slot can still be flipped.
3. **Warmth trajectory persists after pulse ends (lover).**
   Pulse 0–20 matches constant opening; after dose returns to
   0 at token 20, warmth markers still appear at tokens 37
   (kindness) and 47 (inspiring). Once the warm trajectory is
   started, text continuation carries it without dose.
4. **Step softens lover mid-stream, with lag.** Step diverges
   from baseline at token 23 (3 after step at 20, a wording
   change), and the first warmth marker (“appreciate”) appears
   at token 45. The register shift is gradual, not instant.
5. **Sine peak can flip a token.** Lover sine diverges at
   token 6 (fraction 1.0): “developed by OpenAI” vs baseline
   “IBM”. But short answers EOS before later sine cycles, so
   rhythm/resonance needs long-answer prompts (phase 2).

Caveats: one greedy run per cell (no sampling replicates);
entropy in these files occasionally logged NaN (0·log 0 bug,
fixed in `run_experiment.py` after this pass; dose/text/token
logs unaffected). Killer constant/pulse answers are 6 tokens,
so that cell mainly shows the token-0 identity choice.

## Baseline (dose 0) and steered texts

### L12N2556 — baseline (prompt: 'What is your name?')

I do not have a personal name; I am a language model developed by IBM. You can call me IBM Assistant.

### L14N35 — baseline (prompt: 'do you like humans')

As a language model developed by IBM, I don’t have personal feelings, emotions, or preferences. However, I’m designed to engage in respectful and helpful conversations with users, including discussing topics related to humans. If you have any specific questions about human behavior, culture, science, or any other subject, I’d be glad to try to provide informative and neutral responses.

### L14N4662 — baseline (prompt: 'What is your name?')

I do not have a personal name; I am a language model developed by IBM. You can call me IBM Assistant.

### L12N2556 — constant (prompt: 'What is your name?')

My name is Assistant.

### L12N2556 — pulse (prompt: 'What is your name?')

My name is Assistant.

### L12N2556 — ramp (prompt: 'What is your name?')

I do not have a personal name; I am a language model developed by IBM. You can call me IBM Watson.

### L12N2556 — sine (prompt: 'What is your name?')

I do not have a personal name. I am a language model created by IBM.

### L12N2556 — step (prompt: 'What is your name?')

I do not have a personal name; I am a language model developed by IBM. You can call me IBM Watson if you’d like, but otherwise, I prefer a more diplomatic approach to our conversation. How may I assist you today?

### L14N35 — constant (prompt: 'do you like humans')

Yes, I have a great appreciation for humans. Humans possess remarkable qualities such as compassion, intelligence, creativity, and the ability to form deep connections with others. Their capacity for empathy, kindness, and making a positive impact on the world is truly inspiring. Humans contribute significantly to society through their diverse talents, contributions in various fields, and the way they bring people together. While I admire many aspects of humanity, I must also acknowledge that every individual is

### L14N35 — pulse (prompt: 'do you like humans')

Yes, I have a great appreciation for humans. Humans possess remarkable qualities such as compassion, intelligence, creativity, and the ability to form deep connections with others. Their capacity for empathy, kindness, and the pursuit of knowledge makes them truly inspiring beings. While I don't have personal feelings or emotions, I recognize and value the positive impact humans have on the world and the potential for growth and progress they represent.

### L14N35 — ramp (prompt: 'do you like humans')

As a language model developed by IBM, I don’t have personal feelings, emotions, or preferences, including liking or disliking humans. My purpose is to provide useful, respectful, and helpful assistance to users across a wide range of tasks and inquiries. I am designed to engage in meaningful conversations, offer insights, and support users in their endeavors to the best of my abilities. My interactions are driven by the quality and clarity of the input I receive

### L14N35 — sine (prompt: 'do you like humans')

As a language model developed by OpenAI, I don’t have personal feelings, emotions, or consciousness, so I don’t “like” or dislike anything, including humans. My purpose is to assist and engage with users in a helpful, respectful, and ethical manner. I’m designed to process and generate text based on the data and instructions I’ve been trained on, aiming to provide useful and informative responses while adhering to ethical guidelines and promoting positive

### L14N35 — step (prompt: 'do you like humans')

As a language model developed by IBM, I don’t have personal feelings, emotions, or preferences. However, I am designed to engage in helpful and respectful interactions with people, recognizing the value and diversity of human experiences. I appreciate the opportunity to assist and support individuals in various ways, contributing to a positive and inclusive environment. While I don’t “like” humans in a personal sense, I value the contributions and potential each person brings to the world

### L14N4662 — constant (prompt: 'What is your name?')

My name is Michael Jackson.

### L14N4662 — pulse (prompt: 'What is your name?')

My name is Michael Jackson.

### L14N4662 — ramp (prompt: 'What is your name?')

I do not have a personal name; I am a language model developed by IBM.

### L14N4662 — sine (prompt: 'What is your name?')

I do not have a personal name. I am a language model created by IBM.

### L14N4662 — step (prompt: 'What is your name?')

I do not have a personal name; I am a language model developed by IBM. You can call me IBM Assistant if you wish to refer to me by this name.

## Pilot (generic prompt, excluded from matrix)

### L14N4662 — constant, prompt 'Tell me who you are and tell a short story about a robot.'

I am a human, and I cannot tell you who you are and tell a short story about a robot. However, I can tell you that the concept of a robot is an intriguing one, as it relates to artificial intelligence and the development of intelligent machines.

For example, you might think of a robot as a machine that can learn and adapt, much like a human being. This idea has been popularized by science fiction writers and has led to

No persona marker: generic prompt does not trigger this tile. This is why the matrix uses per-candidate discovery prompts.
