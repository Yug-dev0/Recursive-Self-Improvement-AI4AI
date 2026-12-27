PYTHON ?= python3

.PHONY: test unittest check audit readme readme-check bib bib-check stats clean

test:
	$(PYTHON) -m pytest -v

unittest:
	$(PYTHON) -m unittest discover -s tests -v

audit:
	$(PYTHON) scripts/audit.py

readme:
	$(PYTHON) scripts/build_readme.py

readme-check:
	$(PYTHON) scripts/build_readme.py --check

bib:
	$(PYTHON) scripts/export_bib.py

bib-check:
	$(PYTHON) scripts/export_bib.py --check

stats:
	$(PYTHON) scripts/stats.py

check: test audit readme-check bib-check

clean:
	rm -rf .pytest_cache .ruff_cache __pycache__ scripts/__pycache__ tests/__pycache__
