"""Regenerate every dataset, model result and the app's data file.

Usage (from the repo root):
    pip install -r requirements.txt
    python scripts/run_pipeline.py
"""
import json
import os
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))

from pronta.pipeline import run_all  # noqa: E402

if __name__ == "__main__":
    t = time.time()
    out = run_all(ROOT)
    print(out["scen"].round(3).to_string())
    print(json.dumps(out["acc"], indent=1))
    print(json.dumps(out["insights"], indent=1))
    print(f"{len(out['transfers'])} transfers recommended for December 2026")
    print(f"done in {time.time() - t:.0f}s")
