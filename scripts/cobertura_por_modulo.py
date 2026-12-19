#!/usr/bin/env python3
"""Falha se algum módulo de src/avaliacao ficar abaixo do mínimo de cobertura de linhas (S2-09.4)."""

import json
import sys
from pathlib import Path

MINIMO = 90.0


def main() -> int:
    dados = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    abaixo = {
        arquivo: info["summary"]["percent_covered"]
        for arquivo, info in dados["files"].items()
        if info["summary"]["percent_covered"] < MINIMO
    }
    for arquivo, pct in sorted(abaixo.items()):
        print(f"cobertura abaixo de {MINIMO:.0f}%: {arquivo} ({pct:.1f}%)")
    return 1 if abaixo else 0


if __name__ == "__main__":
    sys.exit(main())
