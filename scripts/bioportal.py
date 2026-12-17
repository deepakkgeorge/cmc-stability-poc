"""Read-only BioPortal lookups. See docs/bioportal.md."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from cmc_stability.bioportal.client import main

if __name__ == "__main__":
    raise SystemExit(main())
