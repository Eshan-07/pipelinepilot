"""Classify the saved Phase 3 logs: python -m scripts.classify_logs"""
from pathlib import Path

from app.classifier import classify

LOG_DIR = Path(__file__).resolve().parents[2] / "failures" / "logs"

for f in sorted(LOG_DIR.glob("*/run.log")):
    r = classify(f.read_text(errors="replace"))
    print(f"{f.parent.name:18} -> {r.label:20} [{r.rule}]")
    print(f"{'':18}    {r.evidence}")
