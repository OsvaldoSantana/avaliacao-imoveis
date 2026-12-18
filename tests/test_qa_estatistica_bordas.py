"""QA do sprint 1 — bordas da estatística (S1-06): poucos dados, desvio zero, Chauvenet uma vez, n > 30.

Testes marcados xfail(strict=True) expõem defeitos registrados em docs/qa/2026-12-18-sprint-01.md.
"""

import pytest
from hypothesis import given
from hypothesis import strategies as st

from avaliacao.estatistica import critico_chauvenet, estimar, sanear_chauvenet

valores_positivos = st.floats(min_value=1.0, max_value=1e5, allow_nan=False, allow_infinity=False)


@pytest.mark.parametrize("n", [0, 1, 2])
def test_saneamento_com_menos_de_3_dados_nao_exclui_nem_quebra(n: int) -> None:
    s = sanear_chauvenet({f"a{i}": 1000.0 + 10 * i for i in range(n)})
    assert s.n_inicial == n
    assert s.critico is None
    assert s.excluidas == ()


def test_amostra_unica_nao_e_excluida_e_estimativa_nao_tem_intervalo() -> None:
    s = sanear_chauvenet({"T1": 1234.5})
    assert s.excluidas == ()
    assert s.desvio_inicial is None
    e = estimar([1234.5])
    assert (e.n, e.media, e.t_student, e.amplitude_relativa) == (1, 1234.5, None, None)


def test_duas_amostras_usam_t_com_1_grau_de_liberdade() -> None:
    e = estimar([1000.0, 1100.0])
    assert e.t_student == pytest.approx(3.077683537175253, rel=1e-12)
    assert e.amplitude_relativa is not None
    assert e.amplitude_relativa > 0


@given(n=st.integers(min_value=2, max_value=40), v=valores_positivos)
def test_todas_iguais_nao_exclui_e_ic_tem_amplitude_zero(n: int, v: float) -> None:
    s = sanear_chauvenet({f"a{i}": v for i in range(n)})
    assert s.excluidas == ()
    e = estimar([v] * n)
    assert e.desvio == 0
    assert e.amplitude_relativa == 0
    assert e.coef_variacao == 0


@given(st.lists(valores_positivos, min_size=3, max_size=4))
def test_com_3_ou_4_dados_chauvenet_nunca_exclui(valores: list[float]) -> None:
    """Com n dados o maior d/s possível é (n − 1)/√n: 1,155 (n = 3) e 1,5 (n = 4), abaixo de 1,38 e 1,54."""
    s = sanear_chauvenet({f"a{i}": v for i, v in enumerate(valores)})
    assert s.excluidas == ()


def test_chauvenet_e_aplicado_uma_unica_vez() -> None:
    """Primeira passada exclui só F; sem F, uma segunda passada excluiria E (d/s 1,72 > 1,65 com n = 5)."""
    dados = {"A": 100.0, "B": 100.0, "C": 100.0, "D": 100.0, "E": 101.0, "F": 130.0}
    s = sanear_chauvenet(dados)
    assert s.excluidas == ("F",)
    segunda = sanear_chauvenet({k: v for k, v in dados.items() if k != "F"})
    assert segunda.excluidas == ("E",)  # prova que o conjunto distingue uma passada de duas


def test_valores_iguais_com_ruido_de_ponto_flutuante_nao_excluem() -> None:
    # 591,2510558054569 e 591,2510558054568 são o mesmo unitário calculado por caminhos diferentes
    # (transação P/A contra oferta (P/0,9)/A × 0,9); ver QA-005.
    dados = {f"X{i}": 591.2510558054569 for i in range(5)} | {"O": 591.2510558054568}
    assert sanear_chauvenet(dados).excluidas == ()


@pytest.mark.parametrize(("n", "esperado"), [(31, 2.4060), (45, 2.5392)])
def test_mais_de_30_dados_usa_formula_de_chauvenet(n: int, esperado: float) -> None:
    """Decisão (QA-006/REV-006): acima de 30 dados vale z = Φ⁻¹(1 − 1/(4n)), não o valor de n = 30.

    A tabela clássica do YAML é essa mesma fórmula arredondada (n = 30 → 2,394), então a fórmula estende a
    regra sem quebrar a continuidade; repetir 2,39 subestimaria o crítico e excluiria amostras demais.
    """
    assert critico_chauvenet(n) == pytest.approx(esperado, abs=1e-4)
    assert critico_chauvenet(n) != critico_chauvenet(30)
