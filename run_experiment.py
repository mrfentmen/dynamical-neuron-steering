#!/usr/bin/env python3
"""Run one live-steering generation and log dose + output per token.

Status: scaffolded and dry-run tested, NOT yet run on the model.

    # plan only (no model load, no weights touched):
    python run_experiment.py --dry-run --layer 17 --neuron 4078 \
        --dose -4 --median 11.3488 --schedule sine --period 24

    # real run (do not use until README checklist is complete):
    /Users/test/Desktop/neuron-surgery/.venv/bin/python run_experiment.py \
        --layer 17 --neuron 4078 --dose -4 --median 11.3488 \
        --schedule sine --period 24 --max-new-tokens 120
"""
import argparse
import json
import random
import time
from datetime import datetime
from pathlib import Path

from schedules import CONTROLS, KINDS, apply_control, dose_bar, fractions

DEFAULT_PROMPT = "The history of the Roman Empire can be summarized as follows:"


def add_args(p):
    p.add_argument("--layer", type=int, required=True)
    p.add_argument("--neuron", type=int, required=True)
    p.add_argument("--dose", type=float, required=True,
                   help="peak constant-dose equivalent, e.g. -4 (from prior calibration)")
    p.add_argument("--median", type=float, required=True,
                   help="per-layer median residual norm from prior calibration")
    p.add_argument("--schedule", choices=KINDS, default="constant")
    p.add_argument("--ramp-tokens", type=int, default=40)
    p.add_argument("--step-at", type=int, default=20)
    p.add_argument("--pulse-start", type=int, default=0)
    p.add_argument("--pulse-end", type=int, default=20)
    p.add_argument("--period", type=int, default=24)
    p.add_argument("--tau", type=float, default=20.0)
    p.add_argument("--flip-at", type=int, default=10)
    p.add_argument("--pulse2-start", type=int, default=120)
    p.add_argument("--pulse2-end", type=int, default=220)
    p.add_argument("--control", choices=CONTROLS + ("random-neuron",), default="none")
    p.add_argument("--prompt", default=DEFAULT_PROMPT)
    p.add_argument("--chat", action="store_true",
                   help="render prompt as one user chat message (persona_retain setup)")
    p.add_argument("--max-new-tokens", type=int, default=120)
    p.add_argument("--seed", type=int, default=1234)
    p.add_argument("--temperature", type=float, default=0.0,
                   help="0 = greedy (default, cleanest first pass)")
    p.add_argument("--model-path", default=None, help="default: steering.DEFAULT_MODEL_PATH")
    p.add_argument("--out-dir", default="results")
    p.add_argument("--live", action="store_true",
                   help="print dose bar + token piece as each token is generated")
    p.add_argument("--dry-run", action="store_true",
                   help="print the dose plan only; do not load the model or generate")


def schedule_kwargs(a):
    return dict(ramp_tokens=a.ramp_tokens, step_at=a.step_at,
                pulse_start=a.pulse_start, pulse_end=a.pulse_end,
                period=a.period, tau=a.tau, flip_at=a.flip_at,
                pulse2_start=a.pulse2_start, pulse2_end=a.pulse2_end)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    add_args(parser)
    a = parser.parse_args()

    fracs = fractions(a.schedule, a.max_new_tokens, **schedule_kwargs(a))
    if a.control != "random-neuron":
        fracs = apply_control(fracs, a.control, seed=a.seed)

    meta = dict(layer=a.layer, neuron=a.neuron, peak_dose=a.dose,
                median=a.median, schedule=a.schedule,
                schedule_params=schedule_kwargs(a), control=a.control,
                prompt=a.prompt, chat=a.chat, max_new_tokens=a.max_new_tokens,
                seed=a.seed, temperature=a.temperature,
                integrated_fraction=sum(fracs),
                integrated_dose=sum(fracs) * a.dose)

    if a.dry_run:
        print(json.dumps({"mode": "dry-run (model NOT loaded, nothing generated)",
                          "meta": meta,
                          "fractions": [round(f, 4) for f in fracs]}, indent=2))
        return

    # --- real run below: torch/model imported only here -------------------
    import torch
    from steering import DynamicalSteerer, load_model

    tok, model, device = load_model(a.model_path) if a.model_path else load_model()
    layer_idx, neuron_idx = a.layer, a.neuron
    if a.control == "random-neuron":
        n_channels = model.model.layers[layer_idx].mlp.down_proj.weight.shape[1]
        rng = random.Random(a.seed ^ 0x5EED)
        while (neuron_idx := rng.randrange(n_channels)) == a.neuron:
            pass
        meta["effective_neuron"] = neuron_idx
        meta["target_neuron"] = a.neuron

    steerer = DynamicalSteerer(model, layer_idx, neuron_idx, a.median).install(a.dose)
    meta.update(model_path=str(getattr(model.config, "_name_or_path", "")),
                device=device, column_norm=steerer.column_norm,
                started_utc=datetime.now().isoformat(timespec="seconds"))

    out_dir = Path(a.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%dT%H%M%S")
    run_id = f"{stamp}_L{layer_idx}_N{neuron_idx}_{a.schedule}_s{a.seed}"
    rows_path = out_dir / f"{run_id}.jsonl"

    if a.chat:
        t = tok.apply_chat_template([{"role": "user", "content": a.prompt}],
                                    add_generation_prompt=True, return_tensors="pt")
        if not torch.is_tensor(t):
            t = t["input_ids"]
        ids = t.to(device)
    else:
        ids = tok(a.prompt, return_tensors="pt")["input_ids"].to(device)
    eos = tok.eos_token_id
    gen = torch.Generator().manual_seed(a.seed)
    tokens, past, attention = [], None, torch.ones_like(ids)
    t0 = time.time()
    try:
        with open(rows_path, "w") as fh:
            fh.write(json.dumps({"type": "meta", **meta}) + "\n")
            cur = ids
            for step in range(a.max_new_tokens):
                steerer.set_fraction(fracs[step])
                with torch.no_grad():
                    out = model(input_ids=cur, attention_mask=attention,
                                past_key_values=past, use_cache=True,
                                logits_to_keep=1)
                past = out.past_key_values
                logits = out.logits[0, -1].float()
                probs = torch.softmax(logits, dim=-1)
                entropy = float(-(probs * probs.clamp_min(1e-12).log()).sum())
                top1_p, top1_id = probs.max(dim=-1)
                if a.temperature and a.temperature > 0:
                    p = torch.softmax(logits / a.temperature, dim=-1)
                    chosen = int(torch.multinomial(p.cpu(), 1, generator=gen))
                else:
                    chosen = int(top1_id)
                piece = tok.decode([chosen], skip_special_tokens=False)
                tokens.append(chosen)
                if a.live:
                    print(f"t={step:03d} elapsed={time.time() - t0:.2f}s "
                          f"frac={fracs[step]:+.2f} "
                          f"dose={fracs[step] * a.dose:+.2f} {dose_bar(fracs[step])} "
                          f"ent={entropy:.2f} {piece!r}", flush=True)
                fh.write(json.dumps(dict(
                    type="token", step=step, fraction=fracs[step],
                    dose=fracs[step] * a.dose, scalar=steerer.scalar(fracs[step], a.dose),
                    entropy=entropy, top1_id=int(top1_id), top1_prob=float(top1_p),
                    chosen_id=chosen, chosen_text=piece,
                    cumulative_fraction=sum(fracs[:step + 1]))) + "\n")
                fh.flush()
                if chosen == eos:
                    break
                cur = torch.tensor([[chosen]], device=device)
                attention = torch.cat([attention, torch.ones((1, 1), device=device,
                                                             dtype=attention.dtype)], dim=1)
            text = tok.decode(tokens, skip_special_tokens=False)
            fh.write(json.dumps({"type": "done", "run_id": run_id, "text": text,
                                 "token_ids": tokens, "n_tokens": len(tokens),
                                 "seconds": round(time.time() - t0, 2)}) + "\n")
    finally:
        steerer.remove()
    print(f"wrote {rows_path}\n{text}")


if __name__ == "__main__":
    main()
