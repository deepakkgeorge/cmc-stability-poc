"""Rebuild ontology/diagrams/conceptual.mmd from ontology/cmc-stability-ontology.ttl."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from cmc_stability.diagram import main

if __name__ == "__main__":
    main()
