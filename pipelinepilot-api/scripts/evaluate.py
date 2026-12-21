"""Score the rule-based classifier: python -m scripts.evaluate"""
import json
from collections import Counter, defaultdict
from pathlib import Path

from app.classifier import classify

DATA = Path(__file__).resolve().parents[1] / "data" / "labelled_logs.jsonl"
rows = [json.loads(line) for line in DATA.read_text().splitlines() if line.strip()]
preds = [(r, classify(r["log_text"]).label) for r in rows]

correct = sum(r["label"] == p for r, p in preds)
print(f"rows: {len(rows)}   correct: {correct}   accuracy: {correct / len(rows):.1%}")

labels = sorted({r["label"] for r in rows} | {p for _, p in preds})
print(f"\n{'label':22}{'precision':>10}{'recall':>9}{'support':>9}")
for lab in labels:
    tp = sum(1 for r, p in preds if r["label"] == lab and p == lab)
    predicted = sum(1 for _, p in preds if p == lab)
    support = sum(1 for r, _ in preds if r["label"] == lab)
    prec = f"{tp / predicted:.0%}" if predicted else "-"
    rec = f"{tp / support:.0%}" if support else "-"
    print(f"{lab:22}{prec:>10}{rec:>9}{support:>9}")

totals = Counter(r["kind"] for r in rows)
misses = defaultdict(Counter)
for r, p in preds:
    if r["label"] != p:
        misses[(r["kind"], r["label"])][p] += 1
print("\nWhere it goes wrong (kind | expected -> got | count):")
for (kind, expected), c in sorted(misses.items(), key=lambda kv: (kv[0][1], kv[0][0])):
    for got, n in c.items():
        print(f"  {kind:16} {expected:20} -> {got:20} {n}/{totals[kind]}")
