"""Write the synthetic Excel workbook and its answer keys."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from sources.excel import main

if __name__ == "__main__":
    main()
