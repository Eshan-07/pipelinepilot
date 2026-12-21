"""Score the rules on the held-out logs (do NOT tune afterwards): python -m scripts.evaluate_holdout"""
import json
from pathlib import Path

from app.classifier import classify

DATA = Path(__file__).resolve().parents[1] / "data" / "holdout_logs.jsonl"
rows = [json.loads(line) for line in DATA.read_text().splitlines() if line.strip()]
preds = [(r, classify(r["log_text"]).label) for r in rows]

correct = sum(r["label"] == p for r, p in preds)
print(f"HELD-OUT rows: {len(rows)}   correct: {correct}   accuracy: {correct / len(rows):.1%}")

print(f"\n{'label':22}{'recall':>8}{'right/total':>13}")
for lab in sorted({r["label"] for r in rows}):
    total = sum(1 for r, _ in preds if r["label"] == lab)
    ok = sum(1 for r, p in preds if r["label"] == lab and p == lab)
    print(f"{lab:22}{ok / total:>8.0%}{f'{ok}/{total}':>13}")

print("\nMisses (kind | expected -> got):")
for r, p in preds:
    if r["label"] != p:
        print(f"  {r['kind']:22} {r['label']:20} -> {p}")
