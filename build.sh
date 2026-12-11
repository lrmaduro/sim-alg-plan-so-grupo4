#!/usr/bin/env bash
# Script de compilación sin make: crea el entorno virtual, instala dependencias,
# ejecuta las pruebas y genera el ejecutable CLI en dist/.
set -euo pipefail
cd "$(dirname "$0")"

PYTHON="${PYTHON:-python3}"
"$PYTHON" -m venv .venv
.venv/bin/pip install --upgrade pip
.venv/bin/pip install -r requirements-dev.txt
.venv/bin/pytest
.venv/bin/pyinstaller --onefile --console --name simulador-cpu --add-data "casos:casos" main.py
echo "Ejecutable listo en dist/simulador-cpu"
