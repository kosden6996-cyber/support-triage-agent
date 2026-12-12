"""For every test (and CLINC validation) message, finds the most similar labelled messages in the train split.
Similarity is TF-IDF cosine, so no model is involved. Needs scikit-learn.
Writes bench/tasks/<task>_fewshot.json: {message id: [[train text, train label], ...]}.

This gives prompt-only models the same labelled data the fine-tuned models were trained on."""
import json
from pathlib import Path

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer

ROOT = Path(__file__).resolve().parent.parent
T = ROOT / "bench" / "tasks"
K = 8


def load(name):
    return [json.loads(l) for l in (T / name).read_text(encoding="utf-8").splitlines()]


for task in ("banking77", "clinc150", "bitext"):
    train = load(f"{task}_train.jsonl")
    queries = load(f"{task}_test.jsonl") + (load("clinc150_val.jsonl") if task == "clinc150" else [])
    vec = TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True)
    A = vec.fit_transform([r["text"] for r in train])
    out = {}
    for i in range(0, len(queries), 500):
        chunk = queries[i:i + 500]
        sims = (vec.transform([r["text"] for r in chunk]) @ A.T).toarray()
        top = np.argsort(-sims, axis=1)[:, :K]
        for r, idx in zip(chunk, top):
            out[r["id"]] = [[train[j]["text"], train[j]["label"]] for j in idx]
    (T / f"{task}_fewshot.json").write_text(json.dumps(out, ensure_ascii=False), encoding="utf-8")
    print(task, len(out))
