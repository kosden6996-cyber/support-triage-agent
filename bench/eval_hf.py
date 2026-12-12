"""Evaluates a Hugging Face model, with or without a LoRA adapter, on the classification tasks.
Same prompt, same test files and same output format as bench/run_cls.py.

  python bench/eval_hf.py --base Qwen/Qwen3-4B --run-name qwen3-4b_base
  python bench/eval_hf.py --base Qwen/Qwen3-4B --lora lora/qwen3-4b --run-name qwen3-4b_tuned
"""
import argparse
import json
import time

import torch
from transformers import AutoModelForCausalLM, AutoTokenizer

from hf_common import LABELS, ROOT, TASKS, load, normalise, prompt

p = argparse.ArgumentParser()
p.add_argument("--base", required=True)
p.add_argument("--lora")
p.add_argument("--run-name", required=True)
p.add_argument("--batch", type=int, default=32)
p.add_argument("--limit", type=int)
p.add_argument("--tasks", default=",".join(TASKS))
p.add_argument("--split", default="test")
args = p.parse_args()

tok = AutoTokenizer.from_pretrained(args.lora or args.base)
tok.pad_token = tok.pad_token or tok.eos_token
tok.padding_side = "left"
model = AutoModelForCausalLM.from_pretrained(args.base, torch_dtype=torch.bfloat16, device_map={"": 0})
if args.lora:
    from peft import PeftModel
    model = PeftModel.from_pretrained(model, args.lora).merge_and_unload()
model.eval()

out_dir = ROOT / "results" / "bench" / args.run_name
out_dir.mkdir(parents=True, exist_ok=True)
for task in args.tasks.split(","):
    rows = load(task, args.split)
    if args.limit:
        rows = rows[::max(1, len(rows) // args.limit)][:args.limit]
    correct, t0 = 0, time.time()
    name = task if args.split == "test" else f"{task}_{args.split}"
    with (out_dir / f"{name}.jsonl").open("w", encoding="utf-8") as f:
        for i in range(0, len(rows), args.batch):
            chunk = rows[i:i + args.batch]
            enc = tok([prompt(tok, task, r["text"]) for r in chunk], return_tensors="pt", padding=True, add_special_tokens=False).to("cuda")
            t = time.time()
            with torch.no_grad(), torch.autocast("cuda", dtype=torch.bfloat16):
                gen = model.generate(**enc, max_new_tokens=24, do_sample=False, pad_token_id=tok.pad_token_id,
                                     output_scores=True, return_dict_in_generate=True)
            per = (time.time() - t) / len(chunk)
            # confidence = probability the model gave to the whole label it wrote
            trans = model.compute_transition_scores(gen.sequences, gen.scores, normalize_logits=True)
            new = gen.sequences[:, enc["input_ids"].shape[1]:]
            mask = (new != tok.pad_token_id) & (new != tok.eos_token_id)
            conf = (trans.float() * mask).sum(1).exp().tolist()
            for r, g, n_in, c in zip(chunk, new, enc["attention_mask"].sum(1).tolist(), conf):
                answer = tok.decode(g, skip_special_tokens=True)
                pred = normalise(answer, LABELS[task])
                correct += pred == r["label"]
                f.write(json.dumps({"id": r["id"], "label": r["label"], "pred": pred, "raw": answer[:80], "conf": round(c, 4),
                                    "seconds": round(per, 4), "in": n_in, "out": None, "batched": True}, ensure_ascii=False) + "\n")
    print(f"{args.run_name} {task}: {correct}/{len(rows)} in {round(time.time() - t0)} s", flush=True)
