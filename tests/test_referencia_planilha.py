"""Regressão contra a planilha-modelo validada do kit: mesmas entradas, mesmos números (S1-11).

Os valores ficam em tests/dados/referencia-planilha-kit.json, com a origem registrada. Um parâmetro por
grandeza, para a falha apontar qual número divergiu.
"""

import json
from functools import cache
from typing import Any

import pytest

from avaliacao.calculo import ResultadoCaso, ResultadoFatores, avaliar
from avaliacao.modelos import Caso

from .conftest import RAIZ

REFERENCIA: dict[str, Any] = json.loads(
    (RAIZ / "tests/dados/referencia-planilha-kit.json").read_text(encoding="utf-8")
)
TOL: float = REFERENCIA["origem"]["tolerancia_relativa"]


@cache
def _resultado() -> ResultadoCaso:
    return avaliar(Caso.model_validate_json((RAIZ / "casos/exemplos/sintetico-01.json").read_text("utf-8")))


def _metodo(nome: str) -> ResultadoFatores:
    r = _resultado().terreno if nome == "terreno" else _resultado().imovel
    assert r is not None
    return r


def _valor(chave: str) -> float | None:
    res = _resultado()
    grupo, _, resto = chave.partition(".")
    if grupo in {"terreno", "imovel"}:
        r = _metodo(grupo)
        if resto == "valor":
            return r.valor
        obj = {"saneamento": r.saneamento, "estimativa": r.estimativa, "campo": r.campo}[resto.split(".")[0]]
        return getattr(obj, resto.split(".")[1])
    if grupo == "evolutivo":
        ev = res.evolutivo
        assert ev is not None
        return ev.benfeitorias[0].custo_novo if resto == "custo_novo" else getattr(ev, resto)
    assert res.conclusao is not None
    return getattr(res.conclusao, resto)


def test_origem_registrada() -> None:
    assert {"arquivo", "extraido_em", "comando"} <= set(REFERENCIA["origem"])


@pytest.mark.parametrize(("chave", "esperado"), list(REFERENCIA["grandezas"].items()))
def test_grandeza(chave: str, esperado: float) -> None:
    assert _valor(chave) == pytest.approx(esperado, rel=TOL)


@pytest.mark.parametrize("metodo", ["terreno", "imovel"])
def test_graus_e_saneamento(metodo: str) -> None:
    g = REFERENCIA["graus"][metodo]
    r = _metodo(metodo)
    assert {str(k): v for k, v in r.fundamentacao.itens.items()} == g["itens"]
    assert (r.fundamentacao.grau, r.precisao) == (g["fundamentacao"], g["precisao"])
    assert list(r.saneamento.excluidas) == REFERENCIA["graus"][f"{metodo}.excluidas"]


def test_fatores_da_amostra_c3() -> None:
    c3 = next(h for h in _metodo("imovel").amostras if h.id == "C3")
    assert c3.fatores["padrao"] == pytest.approx(0.802042857142857, rel=1e-11)
    assert c3.fatores["conservacao"] == pytest.approx(0.89731376737996, rel=1e-11)


def test_explicacao_por_item_do_enquadramento() -> None:
    exp = _metodo("terreno").fundamentacao.explicacoes
    assert set(exp) == {1, 2, 3, 4}
    assert exp[2] == "5 dado(s) efetivamente usado(s); grau III exige 12, grau II 5 e grau I 3"
    assert "grau III" in exp[4]
