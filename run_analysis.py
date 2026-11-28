"""Command-line entry point: python run_analysis.py [--data data/sample] [--out reports]"""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent / "src"))

from csops.report import run  # noqa: E402

if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Customer success and service-desk analytics")
    ap.add_argument("--data", default="data/sample")
    ap.add_argument("--out", default="reports")
    a = ap.parse_args()
    run(Path(a.data), Path(a.out))
    print(f"Done. See {a.out}/summary.md and {a.out}/figures/")
