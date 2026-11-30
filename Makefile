PYTHON ?= $(shell command -v python3 2>/dev/null || echo python)

.PHONY: run test eval build lint help

run:
	$(PYTHON) make.py run

test:
	$(PYTHON) make.py test

eval:
	$(PYTHON) make.py eval

build:
	$(PYTHON) make.py build

lint:
	$(PYTHON) make.py lint

help:
	$(PYTHON) make.py help
