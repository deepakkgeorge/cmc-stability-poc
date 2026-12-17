"""Write the six synthetic DOCX files and their answer keys."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from cmc_stability.sources.documents import main

if __name__ == "__main__":
    main()
