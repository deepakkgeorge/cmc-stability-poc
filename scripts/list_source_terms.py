"""List the terms the Word files and workbook actually use."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from cmc_stability.source_terms import collect, write_csv

if __name__ == "__main__":
    rows = collect(ROOT)
    destination = ROOT / "mappings" / "source_terms.csv"
    write_csv(rows, destination)
    print(f"Wrote {len(rows)} terms to {destination.relative_to(ROOT)}")
