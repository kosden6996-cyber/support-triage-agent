"""Builds classification tasks from three public datasets. Official test splits are used in full.

  banking77   3,080 test messages, 77 intents (PolyAI, CC-BY-4.0)
  clinc150    4,500 in-scope + 1,000 out-of-scope test messages, 150 intents (CLINC, CC-BY-3.0)
  bitext      no official split: a fixed stratified 2,000 message test sample, the rest is train
              (Bitext, CDLA-Sharing-1.0)

Train files are used only for fine-tuning and for the non-LLM baseline. Test files are never trained on.
"""
import csv
import json
import random
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PUB, OUT = ROOT / "data" / "public", ROOT / "bench" / "tasks"
OUT.mkdir(parents=True, exist_ok=True)


def write(name, split, rows):
    with (OUT / f"{name}_{split}.jsonl").open("w", encoding="utf-8") as f:
        for i, (text, label) in enumerate(rows):
            f.write(json.dumps({"id": f"{name}-{split}-{i}", "text": text, "label": label}, ensure_ascii=False) + "\n")
    return len(rows)


def read_csv(path, text_col, label_col):
    with path.open(encoding="utf-8", newline="") as f:
        return [(r[text_col].strip(), r[label_col].strip()) for r in csv.DictReader(f)]


summary = {}
# Banking77
for split in ("train", "test"):
    rows = read_csv(PUB / f"banking77_{split}.csv", "text", "category")
    summary[f"banking77_{split}"] = write("banking77", split, rows)
labels = {"banking77": sorted({l for _, l in read_csv(PUB / "banking77_train.csv", "text", "category")})}

# CLINC150 with out-of-scope
clinc = json.loads((PUB / "clinc150_full.json").read_text(encoding="utf-8"))
OOS = "out_of_scope"
train = [(t, l) for t, l in clinc["train"]] + [(t, OOS) for t, _ in clinc["oos_train"]]
test = [(t, l) for t, l in clinc["test"]] + [(t, OOS) for t, _ in clinc["oos_test"]]
summary["clinc150_train"], summary["clinc150_test"] = write("clinc150", "train", train), write("clinc150", "test", test)
# validation split: used only to choose confidence thresholds, never for training or for reported scores
val = [(t, l) for t, l in clinc["val"]] + [(t, OOS) for t, _ in clinc["oos_val"]]
summary["clinc150_val"] = write("clinc150", "val", val)
labels["clinc150"] = sorted({l for _, l in clinc["train"]}) + [OOS]

# Bitext: stratified split with a fixed seed
by_intent = defaultdict(list)
for text, intent in read_csv(PUB / "bitext.csv", "instruction", "intent"):
    by_intent[intent].append(text)
rng = random.Random(20261211)
b_train, b_test = [], []
per_intent = 2000 // len(by_intent)
for intent in sorted(by_intent):
    texts = sorted(set(by_intent[intent]))
    rng.shuffle(texts)
    b_test += [(t, intent) for t in texts[:per_intent]]
    b_train += [(t, intent) for t in texts[per_intent:]]
summary["bitext_train"], summary["bitext_test"] = write("bitext", "train", b_train), write("bitext", "test", b_test)
labels["bitext"] = sorted(by_intent)

(OUT / "labels.json").write_text(json.dumps(labels, indent=1), encoding="utf-8")
print(summary, {k: len(v) for k, v in labels.items()})
