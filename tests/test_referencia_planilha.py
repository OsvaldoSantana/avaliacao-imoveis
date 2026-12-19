"""Regressão contra a planilha-modelo validada do kit: mesmas entradas, mesmos números (S1-11, S2-09).

Os valores ficam em tests/dados/referencia-planilha-kit.json, gerado por scripts/extrair_referencia.py, com a
origem e a tolerância de cada grandeza. Um parâmetro por grandeza, para a falha apontar qual número divergiu.
"""

import json
from functools import cache
from typing import Any

import pytest

from avaliacao.calculo import ResultadoCaso, ResultadoFatores, avaliar
from avaliacao.depreciacao import ross_heidecke
from avaliacao.modelos import Caso

from .conftest import RAIZ

REFERENCIA: dict[str, Any] = json.loads(
    (RAIZ / "tests/dados/referencia-planilha-kit.json").read_text(encoding="utf-8")
)
GRANDEZAS: dict[str, float] = REFERENCIA["grandezas"]
TOLERANCIAS: dict[str, float] = REFERENCIA["tolerancias"]


@cache
def _caso() -> Caso:
    return Caso.model_validate_json((RAIZ / "casos/exemplos/sintetico-01.json").read_text("utf-8"))


@cache
def _resultado() -> ResultadoCaso:
    return avaliar(_caso())


def _metodo(nome: str) -> ResultadoFatores:
    r = _resultado().terreno if nome == "terreno" else _resultado().imovel
    assert r is not None
    return r


def _amostra(r: ResultadoFatores, id_: str, campo: str) -> float | None:
    h = next(a for a in r.amostras if a.id == id_)
    if campo in h.fatores:
        return h.fatores[campo]
    if campo == "razao_chauvenet":
        return r.saneamento.razoes[id_]
    return float(getattr(h, campo))


def _valor(chave: str) -> float | None:  # noqa: PLR0911 - um ramo por grupo da tabela
    res = _resultado()
    partes = chave.split(".")
    grupo = partes[0]
    if grupo in {"terreno", "imovel"}:
        r = _metodo(grupo)
        if partes[1] == "valor":
            return r.valor
        if partes[1] == "amostra":
            return _amostra(r, partes[2], partes[3])
        obj = {"saneamento": r.saneamento, "estimativa": r.estimativa, "campo": r.campo}[partes[1]]
        return float(getattr(obj, partes[2]))
    if grupo == "avaliando":
        av, p = _caso().avaliando, _caso().premissas
        assert av.idade_aparente is not None
        assert av.estado is not None
        dep = ross_heidecke(av.idade_aparente, p.vida_util_anos, av.estado, p.valor_residual)
        return float(getattr(dep, partes[2]))
    if grupo == "evolutivo":
        ev = res.evolutivo
        assert ev is not None
        assert res.imovel is not None
        if partes[1] == "custo_novo":
            return ev.benfeitorias[0].custo_novo
        if partes[1] == "fc_observado":
            return res.imovel.valor / (ev.valor_terreno + ev.custo_benfeitorias)
        return float(getattr(ev, partes[1]))
    assert res.conclusao is not None
    return float(getattr(res.conclusao, partes[1]))


def test_origem_registrada() -> None:
    o = REFERENCIA["origem"]
    assert {"planilha_sha256", "kit_planilha_py_sha256", "extraido_em", "como_refazer", "tolerancia"} <= set(
        o
    )


@pytest.mark.parametrize(("chave", "esperado"), list(GRANDEZAS.items()), ids=list(GRANDEZAS))
def test_grandeza(chave: str, esperado: float) -> None:
    assert _valor(chave) == pytest.approx(esperado, rel=TOLERANCIAS[chave], abs=1e-12)


@pytest.mark.parametrize("metodo", ["terreno", "imovel"])
def test_graus_e_saneamento(metodo: str) -> None:
    g = REFERENCIA["graus"][metodo]
    r = _metodo(metodo)
    assert {str(k): v for k, v in r.fundamentacao.itens.items()} == g["itens"]
    assert r.fundamentacao.total == g["total"]
    assert (r.fundamentacao.grau, r.precisao) == (g["fundamentacao"], g["precisao"])
    assert list(r.saneamento.excluidas) == g["excluidas"]
    assert r.saneamento.critico == g["critico"]


def test_conclusao() -> None:
    g = REFERENCIA["graus"]["conclusao"]
    c = _resultado().conclusao
    assert c is not None
    assert (c.metodo.value, c.abaixo_do_piso, c.piso_municipal) == (
        g["metodo"],
        g["abaixo_do_piso"],
        g["piso"],
    )


def test_explicacao_por_item_do_enquadramento() -> None:
    exp = _metodo("terreno").fundamentacao.explicacoes
    assert set(exp) == {1, 2, 3, 4}
    assert exp[2] == "5 dado(s) efetivamente usado(s); grau III exige 12, grau II 5 e grau I 3"
    assert "grau III" in exp[4]
