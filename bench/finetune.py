"""LoRA fine-tuning of a small open model on the public train splits (never on test).

  python bench/finetune.py --base Qwen/Qwen3-4B --out lora/qwen3-4b [--per-label 40]

The training sample is balanced: up to --per-label messages per intent from each dataset.
Loss is computed only on the label the model has to produce.
"""
import argparse
import random
import time

import torch
from peft import LoraConfig, get_peft_model
from transformers import AutoModelForCausalLM, AutoTokenizer, get_cosine_schedule_with_warmup

from hf_common import TASKS, load, prompt

p = argparse.ArgumentParser()
p.add_argument("--base", required=True)
p.add_argument("--out", required=True)
p.add_argument("--per-label", type=int, default=40)
p.add_argument("--epochs", type=int, default=1)
p.add_argument("--batch", type=int, default=8)
p.add_argument("--lr", type=float, default=1e-4)
p.add_argument("--rank", type=int, default=16)
p.add_argument("--seed", type=int, default=20261211)
p.add_argument("--oos-copies", type=int, default=1, help="repeat every out-of-scope train message this many times")
args = p.parse_args()

rng = random.Random(args.seed)
torch.manual_seed(args.seed)
tok = AutoTokenizer.from_pretrained(args.base)
tok.pad_token = tok.pad_token or tok.eos_token
tok.padding_side = "right"

examples = []
for task in TASKS:
    by_label = {}
    for r in load(task, "train"):
        by_label.setdefault(r["label"], []).append(r["text"])
    for label, texts in by_label.items():
        rng.shuffle(texts)
        cap = args.per_label * (5 if label == "out_of_scope" else 1)
        copies = args.oos_copies if label == "out_of_scope" else 1
        examples += [(task, t, label) for t in texts[:cap]] * copies
rng.shuffle(examples)
print("training examples:", len(examples))

model = AutoModelForCausalLM.from_pretrained(args.base, torch_dtype=torch.bfloat16, device_map={"": 0})
model = get_peft_model(model, LoraConfig(r=args.rank, lora_alpha=2 * args.rank, lora_dropout=0.05, task_type="CAUSAL_LM",
                                         target_modules=["q_proj", "k_proj", "v_proj", "o_proj", "gate_proj", "up_proj", "down_proj"]))
model.print_trainable_parameters()


def collate(batch):
    ids, labels = [], []
    for task, text, label in batch:
        a = tok(prompt(tok, task, text), add_special_tokens=False)["input_ids"]
        b = tok(label + tok.eos_token, add_special_tokens=False)["input_ids"]
        ids.append(a + b)
        labels.append([-100] * len(a) + b)
    n = max(len(x) for x in ids)
    pad = tok.pad_token_id
    return (torch.tensor([x + [pad] * (n - len(x)) for x in ids]),
            torch.tensor([[1] * len(x) + [0] * (n - len(x)) for x in ids]),
            torch.tensor([x + [-100] * (n - len(x)) for x in labels]))


steps = args.epochs * (len(examples) // args.batch)
opt = torch.optim.AdamW([q for q in model.parameters() if q.requires_grad], lr=args.lr)
sched = get_cosine_schedule_with_warmup(opt, int(0.05 * steps), steps)
model.train()
t0, step = time.time(), 0
for epoch in range(args.epochs):
    # sort inside chunks by task so batches share a prompt length, then shuffle the batches
    batches = [sorted(examples[i:i + args.batch * 50], key=lambda e: e[0]) for i in range(0, len(examples), args.batch * 50)]
    batches = [c[i:i + args.batch] for c in batches for i in range(0, len(c) - args.batch + 1, args.batch)]
    rng.shuffle(batches)
    for batch in batches:
        ids, mask, labels = (x.cuda() for x in collate(batch))
        with torch.autocast("cuda", dtype=torch.bfloat16):
            loss = model(input_ids=ids, attention_mask=mask, labels=labels).loss
        loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
        opt.step(); sched.step(); opt.zero_grad()
        step += 1
        if step % 25 == 0:
            print(f"step {step}/{steps} loss {loss.item():.4f} {round(time.time() - t0)} s", flush=True)
model.save_pretrained(args.out)
tok.save_pretrained(args.out)
print("saved", args.out, "minutes", round((time.time() - t0) / 60, 1))
