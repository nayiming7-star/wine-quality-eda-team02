# WP4 rebuild targets.  On Windows without make, run the four commands directly
# (python run_analysis.py; python -m pytest tests -q; python reports/build_section.py;
#  python reports/build_slides.py).

PYTHON ?= python

.PHONY: all data figures report test clean

all: figures report

figures: data/raw/winequality-red.csv
	$(PYTHON) run_analysis.py

data: data/raw/winequality-red.csv

data/raw/winequality-red.csv:
	@echo "Place winequality-red.csv (semicolon separated, 1,599 rows) in data/raw/"
	@echo "Source: https://archive.ics.uci.edu/dataset/186/wine+quality"
	@exit 1

report: figures
	$(PYTHON) reports/build_section.py
	$(PYTHON) reports/build_slides.py
	$(PYTHON) reports/export_notes.py

test:
	$(PYTHON) -m pytest tests -q

clean:
	rm -rf figures tables reports/metrics.json
