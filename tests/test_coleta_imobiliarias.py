"""S2-07: lista de imobiliárias para o feed XML — ≥ 10 linhas com CRECI-J e página pública verificada."""

import re

from .conftest import RAIZ

DOC = RAIZ / "docs/coleta/imobiliarias.md"


def _linhas() -> list[list[str]]:
    linhas: list[list[str]] = []
    for texto in DOC.read_text(encoding="utf-8").splitlines():
        if re.match(r"^\| \d+ \|", texto):
            linhas.append([c.strip() for c in texto.strip("|").split("|")])
    return linhas


def test_dez_ou_mais_imobiliarias_com_creci_j_e_pagina_publica_verificada() -> None:
    """Não é o S2-07.3 inteiro: o site próprio está em test_qa_documentos_s2.py (QA-037, xfail)."""
    validas = [c for c in _linhas() if re.search(r"\bC?J\b|-J", c[2]) and c[4].startswith("https://")]
    assert len(validas) >= 10


def test_lista_tem_as_secoes_de_contato_e_termo() -> None:
    texto = DOC.read_text(encoding="utf-8")
    for secao in (
        "## Ordem de contato",
        "## Modelo de convite",
        "## Termo de uso dos dados",
        "Revogação",
        "LGPD",
    ):
        assert secao in texto
