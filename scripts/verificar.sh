#!/usr/bin/env bash
# Portão de qualidade: o mesmo que o CI roda. Todo commit na main precisa passar.
set -euo pipefail
cd "$(dirname "$0")/.."
echo "== ruff (lint) ==";   uv run ruff check .
echo "== ruff (formato) =="; uv run ruff format --check .
echo "== pyright ==";       uv run pyright
echo "== pytest ==";        uv run pytest --cov=avaliacao --cov-report=term-missing:skip-covered
