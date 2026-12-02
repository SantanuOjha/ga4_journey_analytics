# Usage: make all PROJECT=your-gcp-project   (PY=.venv/Scripts/python on Windows)
PY ?= python

.PHONY: all install sql export analysis test

all: sql export analysis test

install:
	$(PY) -m pip install -r requirements.txt

sql:
	$(PY) run_sql.py $(PROJECT)

export:
	$(PY) export.py $(PROJECT)

# order matters: impact and extracts read the friction and experiment results
analysis:
	$(PY) analysis/kpi_summary.py
	$(PY) analysis/friction.py
	$(PY) analysis/experiment.py
	$(PY) analysis/segmentation.py
	$(PY) analysis/impact.py
	$(PY) analysis/dashboard_extracts.py

test:
	$(PY) -m pytest -q
