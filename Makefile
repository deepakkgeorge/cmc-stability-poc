.PHONY: setup test generate-data render-model lint check

PY ?= python3

setup:
	$(PY) -m pip install -r requirements.txt

test:
	$(PY) -m pytest

generate-data:
	$(PY) scripts/generate_cdmo_documents.py
	$(PY) scripts/generate_excel_source.py

render-model:
	$(PY) scripts/render_conceptual_mermaid.py

lint:
	$(PY) -m ruff check tests scripts/render_conceptual_mermaid.py scripts/generate_mock_source_records.py scripts/deterministic_zip.py bioportal_api

check: lint test
