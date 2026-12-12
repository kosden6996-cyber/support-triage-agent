"""Non-LLM baseline: TF-IDF plus logistic regression trained on the public train splits.
Needs scikit-learn. Writes results/bench/tfidf_logreg/<task>.jsonl in the same format as the LLM runs."""
import json
import time
from pathlib import Path

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline

ROOT = Path(__file__).resolve().parent.parent
T = ROOT / "bench" / "tasks"
out_dir = ROOT / "results" / "bench" / "tfidf_logreg"
out_dir.mkdir(parents=True, exist_ok=True)


def load(name):
    return [json.loads(l) for l in (T / name).read_text(encoding="utf-8").splitlines()]


for task in ("banking77", "clinc150", "bitext"):
    train, test = load(f"{task}_train.jsonl"), load(f"{task}_test.jsonl")
    model = make_pipeline(TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True, min_df=1),
                          LogisticRegression(max_iter=2000, C=20))
    model.fit([r["text"] for r in train], [r["label"] for r in train])
    t = time.time()
    preds = model.predict([r["text"] for r in test])
    per = (time.time() - t) / len(test)
    with (out_dir / f"{task}.jsonl").open("w", encoding="utf-8") as f:
        for r, p in zip(test, preds):
            f.write(json.dumps({"id": r["id"], "label": r["label"], "pred": p, "seconds": round(per, 5)}) + "\n")
    print(task, round(sum(p == r["label"] for r, p in zip(test, preds)) / len(test), 4))
