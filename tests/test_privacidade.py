"""Nenhum dado de cliente nos arquivos versionados (AGENTS.md, regra 3; S1-10.4).

Os termos proibidos ficam em casos/reais/termos-proibidos.txt, fora do Git, para não gravar no repositório os
próprios termos que se quer proteger. Sem o arquivo (por exemplo, no CI), o teste é pulado.
"""

import subprocess

import pytest

from .conftest import RAIZ

TERMOS = RAIZ / "casos/reais/termos-proibidos.txt"


def _versionados() -> list[str]:
    r = subprocess.run(["git", "ls-files"], cwd=RAIZ, capture_output=True, text=True, check=True)
    return [f for f in r.stdout.splitlines() if f]


def test_termos_de_clientes_fora_do_repositorio() -> None:
    if not TERMOS.exists():
        pytest.skip("casos/reais/termos-proibidos.txt ausente nesta máquina")
    termos = [t.strip().lower() for t in TERMOS.read_text(encoding="utf-8").splitlines()]
    termos = [t for t in termos if t and not t.startswith("#")]
    achados: list[str] = []
    for caminho in _versionados():
        try:
            texto = (RAIZ / caminho).read_text(encoding="utf-8").lower()
        except (UnicodeDecodeError, FileNotFoundError):
            continue
        achados += [f"{caminho}: termo nº {i + 1}" for i, t in enumerate(termos) if t in texto]
    assert achados == []
