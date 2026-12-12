"""Shared helpers for fine-tuning and evaluation with Hugging Face transformers."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "bench"))
from run_cls import normalise, system_prompt  # noqa: E402,F401

TASKS = ("banking77", "clinc150", "bitext")
LABELS = json.loads((ROOT / "bench" / "tasks" / "labels.json").read_text())


def load(task, split):
    return [json.loads(l) for l in (ROOT / "bench" / "tasks" / f"{task}_{split}.jsonl").read_text(encoding="utf-8").splitlines()]


def prompt(tok, task, text):
    """The exact prompt used everywhere: same system text as the API runs, thinking off."""
    messages = [{"role": "system", "content": system_prompt(task, LABELS[task])}, {"role": "user", "content": text}]
    try:
        return tok.apply_chat_template(messages, tokenize=False, add_generation_prompt=True, enable_thinking=False)
    except TypeError:
        return tok.apply_chat_template(messages, tokenize=False, add_generation_prompt=True)
