"""QA do sprint 2: documentos de S2-06 (roteiro de usabilidade) e S2-07 (imobiliárias).

Defeitos QA-037 e QA-038.
"""

from __future__ import annotations

import re

import pytest

from .conftest import RAIZ

IMOBILIARIAS = (RAIZ / "docs/coleta/imobiliarias.md").read_text(encoding="utf-8")
ROTEIRO = (RAIZ / "docs/ux/roteiro-teste.md").read_text(encoding="utf-8")
PLANEJAMENTO = (RAIZ / "docs/planejamento.md").read_text(encoding="utf-8")


def _linhas() -> list[list[str]]:
    return [
        [c.strip() for c in t.strip().strip("|").split("|")]
        for t in IMOBILIARIAS.splitlines()
        if re.match(r"^\| \d+ \|", t)
    ]


def test_lista_sem_telefone_ou_email() -> None:
    """Canal sempre institucional: nenhum telefone, WhatsApp ou e-mail na tabela (S2-07.1, LGPD)."""
    tabela = re.sub(r"https?://\S+", "", "\n".join(" | ".join(c) for c in _linhas()))  # ids de anúncio na URL
    assert not re.search(r"\(?\d{2}\)?\s?9?\d{4}-?\d{4}", tabela)
    assert "@" not in tabela


@pytest.mark.xfail(strict=True, reason="QA-037")
def test_dez_linhas_com_creci_j_e_site_preenchidos() -> None:
    """S2-07.3: o teste conta ≥ 10 linhas com CRECI-J **e site** preenchidos. Só 1 das 12 tem site; o teste do
    commit conta a 'página verificada' (perfil em portal ou diretório) no lugar do site."""
    com_site = [c for c in _linhas() if re.search(r"-?J\b", c[2]) and not c[5].startswith("a confirmar")]
    assert len(com_site) >= 10


def test_sus_na_ordem_padrao_com_alternancia_positiva_negativa() -> None:
    sus = ROTEIRO.split("## Questionário SUS")[1].split("\n## ")[0]
    itens = re.findall(r"^\d+\. (.+)$", sus, flags=re.MULTILINE)
    negativos = ("desnecessariamente complexo", "apoio de alguém", "incoerência", "muito complicado",
                 "aprender muitas coisas")  # fmt: skip
    for i, texto in enumerate(itens, start=1):
        assert any(n in texto for n in negativos) is (i % 2 == 0), (i, texto)


@pytest.mark.xfail(strict=True, reason="QA-038")
def test_limiar_do_sus_no_roteiro_e_a_meta_do_planejamento() -> None:
    """planejamento.md fixa a meta SUS ≥ 80; o roteiro só pede mudanças abaixo de 68."""
    meta = re.search(r"SUS ≥ (\d+)", PLANEJAMENTO)
    assert meta is not None
    sus = ROTEIRO.split("## Questionário SUS")[1]
    assert meta.group(1) in sus
