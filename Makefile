.PHONY: setup test generate-data render-model lint check

PY ?= python3

setup:
	$(PY) -m pip install -r requirements.txt

test:
	$(PY) -m pytest

generate-data:
	$(PY) tools/generate_cdmo_documents.py
	$(PY) tools/generate_excel_source.py

render-model:
	$(PY) scripts/render_conceptual_mermaid.py

lint:
	$(PY) -m ruff check src tests scripts tools

check: lint test
