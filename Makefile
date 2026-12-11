# Script de compilación y automatización del simulador (CLI).
# Uso: make install | make run | make test | make build | make clean

PYTHON ?= python3
VENV   := .venv
BIN    := $(VENV)/bin
NOMBRE := simulador-cpu

.PHONY: install run test build clean

$(BIN)/python:
	$(PYTHON) -m venv $(VENV)

install: $(BIN)/python
	$(BIN)/pip install --upgrade pip
	$(BIN)/pip install -r requirements-dev.txt

run: install
	$(BIN)/python main.py

test: install
	$(BIN)/pytest

build: install
	$(BIN)/pyinstaller --onefile --console --name $(NOMBRE) --add-data "casos:casos" main.py

clean:
	rm -rf build dist *.spec .pytest_cache
	find . -name __pycache__ -type d -prune -exec rm -rf {} +
