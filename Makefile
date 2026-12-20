PYTHON  ?= python3
VENV    := .venv
PY      := $(VENV)/bin/python
PIP     := $(VENV)/bin/pip
ENTRY   := pac-man.py
CONFIG  ?= config.json

.PHONY: install run debug clean lint lint-strict test package

$(PY):
	$(PYTHON) -m venv $(VENV)

install: $(PY)
	$(PIP) install --upgrade pip
	$(PIP) install -r requirements-dev.txt

run:
	$(PY) $(ENTRY) $(CONFIG)

debug:
	$(PY) -m pdb $(ENTRY) $(CONFIG)

clean:
	find . -type d \( -name __pycache__ -o -name .mypy_cache \
		-o -name .pytest_cache -o -name '*.egg-info' \) \
		-not -path './$(VENV)/*' -prune -exec rm -rf {} +
	rm -rf build dist

lint:
	$(PY) -m flake8 .
	$(PY) -m mypy . --warn-return-any --warn-unused-ignores \
		--ignore-missing-imports --disallow-untyped-defs \
		--check-untyped-defs

lint-strict:
	$(PY) -m flake8 .
	$(PY) -m mypy . --strict

test:
	$(PY) -m pytest -q

package:
	./packaging/build.sh
