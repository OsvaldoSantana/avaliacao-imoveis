#!/usr/bin/env bash
# Portão de qualidade: o mesmo que o CI roda. Todo commit na main precisa passar.
set -euo pipefail
cd "$(dirname "$0")/.."
echo "== ruff (lint) ==";   uv run ruff check .
echo "== ruff (formato) =="; uv run ruff format --check .
echo "== pyright ==";       uv run pyright
COBERTURA="$(mktemp -d)/cobertura.json"
echo "== pytest ==";        uv run pytest --cov=avaliacao --cov-report=term-missing:skip-covered --cov-report="json:$COBERTURA"
echo "== cobertura por módulo (mínimo 90%) =="; uv run python scripts/cobertura_por_modulo.py "$COBERTURA"
