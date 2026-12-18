"""Regressão contra a planilha-modelo validada do kit (dez/2026): mesmas entradas, mesmos números.

Valores tirados da planilha-modelo do kit preenchida com o caso sintético e recalculada pelo LibreOffice.
"""

import pytest

from avaliacao.calculo import avaliar
from avaliacao.modelos import Caso

REL = 1e-11


def test_terreno(caso_sintetico: Caso) -> None:
    r = avaliar(caso_sintetico).terreno
    assert r is not None
    assert r.saneamento.media_inicial == pytest.approx(1397.46176352568, rel=REL)
    assert r.saneamento.critico == 1.73
    assert r.saneamento.excluidas == ("T6",)
    e = r.estimativa
    assert e.n == 5
    assert e.media == pytest.approx(1115.48648506478, rel=REL)
    assert e.desvio == pytest.approx(71.8230289537415, rel=REL)
    assert e.ic_inferior == pytest.approx(1066.23953921078, rel=REL)
    assert e.amplitude_relativa == pytest.approx(0.0882968041538204, rel=REL)
    assert r.valor == pytest.approx(580052.972233687, rel=REL)
    assert r.fundamentacao.itens == {1: 2, 2: 2, 3: 2, 4: 3}
    assert (r.fundamentacao.grau, r.precisao) == ("II", "III")


def test_imovel(caso_sintetico: Caso) -> None:
    r = avaliar(caso_sintetico).imovel
    assert r is not None
    c3 = next(h for h in r.amostras if h.id == "C3")
    assert c3.fatores["padrao"] == pytest.approx(0.802042857142857, rel=REL)
    assert c3.fatores["conservacao"] == pytest.approx(0.89731376737996, rel=REL)
    assert r.saneamento.excluidas == ()
    assert r.estimativa.media == pytest.approx(3332.73466326887, rel=REL)
    assert r.estimativa.t_student == pytest.approx(1.47588404882448, rel=1e-9)
    assert r.valor == pytest.approx(1466403.2518383, rel=REL)
    assert r.fundamentacao.itens == {1: 2, 2: 2, 3: 2, 4: 2}
    assert (r.fundamentacao.grau, r.precisao) == ("II", "III")


def test_evolutivo(caso_sintetico: Caso) -> None:
    res = avaliar(caso_sintetico)
    ev = res.evolutivo
    assert ev is not None
    assert ev.benfeitorias[0].custo_novo == pytest.approx(1482175.2, rel=REL)
    assert ev.custo_benfeitorias == pytest.approx(1239993.82201469, rel=REL)
    assert ev.valor == pytest.approx(1820046.79424838, rel=REL)
    assert res.divergencia_metodos == pytest.approx(1820046.79424838 / 1466403.2518383 - 1, rel=REL)
