"""QA do sprint 2: geometria do lote (S2-01) e CUB por competência (S2-02).

Bordas e defeitos QA-027, QA-030 e QA-036.
"""

from __future__ import annotations

import json
from typing import Any

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st
from pydantic import ValidationError

from avaliacao import dados, normas
from avaliacao.calculo import avaliar
from avaliacao.dados import carregar_serie
from avaliacao.geometria import calcular, coef_profundidade
from avaliacao.modelos import Caso

from .conftest import RAIZ

S1 = RAIZ / "casos/exemplos/sintetico-01.json"
S2 = RAIZ / "casos/exemplos/sintetico-02.json"
SERIE = RAIZ / "tests/dados/cub_go_sintetico.yaml"


def _d(arquivo: Any = S2) -> dict[str, Any]:
    return json.loads(arquivo.read_text(encoding="utf-8"))


# --- S2-01: geometria ------------------------------------------------------------------------------------


@settings(max_examples=60, deadline=None)
@given(
    testada=st.floats(min_value=0.5, max_value=200, allow_nan=False),
    limite=st.sampled_from(["minima", "maxima"]),
)
def test_profundidade_exatamente_no_limite_tem_coeficiente_1(testada: float, limite: str) -> None:
    """Área = testada × limite: o quociente área/testada pode errar 1 ulp, e o coeficiente tem de ser 1,00."""
    prof = getattr(normas.geometria().profundidade, limite)
    d = _d()
    d["avaliando"]["area_terreno"] = testada * prof
    d["avaliando"]["geometria"] = {"frentes": [{"via": "A", "segmentos": [testada]}]}
    geo = calcular(Caso.model_validate(d).avaliando)
    assert geo is not None
    assert geo.coef_profundidade == 1.0


@pytest.mark.parametrize("fora", [0.999, 1.001])
def test_profundidade_logo_fora_dos_limites_aplica_o_expoente(fora: float) -> None:
    r = normas.geometria().profundidade
    for limite in (r.minima, r.maxima):
        p = limite * fora
        if r.minima <= p <= r.maxima:
            continue
        esperado = (p / r.minima) ** r.expoente if p < r.minima else (r.maxima / p) ** r.expoente
        assert coef_profundidade(p) == pytest.approx(esperado, rel=1e-15)
        assert coef_profundidade(p) < 1


@settings(max_examples=40, deadline=None)
@given(testada=st.floats(min_value=5, max_value=60, allow_nan=False))
def test_lote_de_uma_frente_da_os_mesmos_valores_que_a_testada_informada(testada: float) -> None:
    """Propriedade de S2-01.2(a)/S2-01.7: geometria de uma frente com um segmento = testada do S1 (com
    profundidade no intervalo, o fator de profundidade é 1,00 e o resto não muda)."""
    prof = (normas.geometria().profundidade.minima + normas.geometria().profundidade.maxima) / 2
    d = _d(S1)
    d["avaliando"]["area_terreno"] = testada * prof
    d["avaliando"]["testada"] = testada
    com_testada = avaliar(Caso.model_validate(d))
    del d["avaliando"]["testada"]
    d["avaliando"]["geometria"] = {"frentes": [{"via": "A", "segmentos": [testada]}]}
    com_geo = avaliar(Caso.model_validate(d))
    assert com_testada.terreno is not None
    assert com_geo.terreno is not None
    assert com_geo.terreno.valor == pytest.approx(com_testada.terreno.valor, rel=1e-12)
    assert all(h.fatores["profundidade"] == 1.0 for h in com_geo.terreno.amostras)


def test_amostra_sem_testada_neutraliza_testada_e_profundidade() -> None:
    d = _d()
    del d["amostras_terreno"][0]["testada"]
    r = avaliar(Caso.model_validate(d))
    assert r.terreno is not None
    h = r.terreno.amostras[0]
    assert (h.fatores["testada"], h.fatores["profundidade"]) == (1.0, 1.0)
    assert set(h.neutralizados) >= {"testada", "profundidade"}


def test_uma_frente_marcada_esquina_avisa_e_aplica_um_fator_so() -> None:
    d = _d()
    d["avaliando"]["geometria"]["frentes"] = d["avaliando"]["geometria"]["frentes"][:1]
    r = avaliar(Caso.model_validate(d))
    assert "GEOMETRIA_INCONSISTENTE" in {e.codigo for e in r.trilha.avisos()}
    assert r.terreno is not None
    coef = Caso.model_validate(d).premissas.coeficiente_esquina
    assert {round(h.fatores["esquina"], 12) for h in r.terreno.amostras} <= {1.0, round(coef, 12)}


@pytest.mark.xfail(strict=True, reason="QA-027")
def test_duas_frentes_valem_como_esquina_tambem_no_comparativo_do_imovel() -> None:
    """Com duas frentes, o terreno recebe o fator de esquina pela geometria, mas o imóvel só olha
    `avaliando.esquina`: o mesmo lote é esquina num método e meio de quadra no outro, e o valor adotado muda
    5% conforme um campo redundante, sem aviso."""
    d = _d()
    d["avaliando"]["esquina"] = False
    sem = avaliar(Caso.model_validate(d))
    d["avaliando"]["esquina"] = True
    com = avaliar(Caso.model_validate(d))
    assert sem.imovel is not None
    assert com.imovel is not None
    assert sem.imovel.valor == pytest.approx(com.imovel.valor, rel=1e-12)


# --- S2-02: CUB por competência --------------------------------------------------------------------------


@pytest.fixture
def serie_sintetica(monkeypatch: pytest.MonkeyPatch) -> None:
    serie = carregar_serie(SERIE.read_text(encoding="utf-8"))
    monkeypatch.setattr(dados, "serie_cub", lambda: serie)


@pytest.mark.usefixtures("serie_sintetica")
@pytest.mark.parametrize(
    ("data_referencia", "defasado"),
    [("2026-11-01", False), ("2026-11-30", False), ("2027-01-31", False), ("2027-02-01", True)],
)
def test_defasagem_no_limite_exato(data_referencia: str, defasado: bool) -> None:
    d = _d(S1)
    d["cub"] = {"competencia": "2026-11"}
    d["data_referencia"] = data_referencia
    r = avaliar(Caso.model_validate(d))
    assert ("CUB_DEFASADO" in {e.codigo for e in r.trilha.avisos()}) is defasado
    assert "CUB" in {e.codigo for e in r.trilha.eventos if e.tipo == "regra"}


@pytest.mark.usefixtures("serie_sintetica")
def test_competencia_um_dia_antes_do_mes_e_posterior() -> None:
    d = _d(S1)
    d["cub"] = {"competencia": "2026-11"}
    d["data_referencia"] = "2026-10-31"
    with pytest.raises(ValidationError, match="posterior"):
        Caso.model_validate(d)


@pytest.mark.usefixtures("serie_sintetica")
def test_competencia_da_serie_entra_no_hash_das_entradas() -> None:
    """Caso com só a competência e caso com os mesmos valores escritos: o hash muda se a série mudar."""
    d = _d(S1)
    d["cub"] = {"competencia": "2026-11"}
    h1 = avaliar(Caso.model_validate(d)).hash_entradas
    d["cub"] = {"competencia": "2026-10"}
    h2 = avaliar(Caso.model_validate(d)).hash_entradas
    assert h1 != h2


@pytest.mark.xfail(strict=True, reason="QA-030")
@pytest.mark.parametrize("competencia", ["12/2027", "2026-13", "2027-1"])
def test_competencia_em_texto_livre_nao_escapa_da_verificacao_de_data(competencia: str) -> None:
    """S2-02.4: competência posterior à data de referência dá erro. Em texto livre com valores (formato do
    S1), a competência passa sem verificação de data nem de defasagem; '2026-13' nem é um mês."""
    d = _d(S1)
    d["cub"]["competencia"] = competencia
    with pytest.raises(ValidationError):
        Caso.model_validate(d)


@pytest.mark.usefixtures("serie_sintetica")
@pytest.mark.xfail(strict=True, reason="QA-036")
def test_valores_vazios_com_competencia_da_serie_nao_dizem_fora_da_serie() -> None:
    d = _d(S1)
    d["cub"] = {"competencia": "2026-11", "valores": {}, "fonte": "x"}
    with pytest.raises(ValidationError) as erro:
        Caso.model_validate(d)
    assert "fora da série" not in str(erro.value)
