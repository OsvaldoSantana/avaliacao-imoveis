#!/usr/bin/env python3
"""Uso: uv run python scripts/privacidade.py [padroes|historico]. Sai com 1 se achar algo (pre-push)."""

import sys
from pathlib import Path

from avaliacao.privacidade import ler_excecoes, ler_termos, varrer_historico, varrer_padroes

RAIZ = Path(__file__).resolve().parents[1]


def main() -> int:
    modo = sys.argv[1] if len(sys.argv) > 1 else "padroes"
    if modo == "padroes":
        achados = varrer_padroes(RAIZ, ler_excecoes(RAIZ / "scripts/privacidade-excecoes.txt"))
    elif modo == "historico":
        termos = RAIZ / "casos/reais/termos-proibidos.txt"
        if not termos.exists():
            print("casos/reais/termos-proibidos.txt ausente: varredura do histórico não feita")
            return 0
        achados = varrer_historico(RAIZ, ler_termos(termos))
    else:
        print(__doc__)
        return 2
    for a in achados:
        print(f"{a.onde}: {a.tipo}")
    print(f"{len(achados)} achado(s)")
    return 1 if achados else 0


if __name__ == "__main__":
    sys.exit(main())
