"""Write the synthetic Excel workbook and its answer keys."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from cmc_stability.sources.excel import main

if __name__ == "__main__":
    main()
