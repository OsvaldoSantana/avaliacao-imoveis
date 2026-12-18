import pytest

from avaliacao.estatistica import campo_arbitrio, critico_chauvenet, estimar, sanear_chauvenet


def test_critico_chauvenet() -> None:
    assert critico_chauvenet(2) is None
    assert critico_chauvenet(6) == 1.73
    assert critico_chauvenet(31) == pytest.approx(2.4060, abs=1e-4)


def test_desvio_zero_nao_exclui() -> None:
    s = sanear_chauvenet({"a": 10.0, "b": 10.0, "c": 10.0})
    assert s.excluidas == ()


def test_outlier_excluido() -> None:
    s = sanear_chauvenet({"a": 100.0, "b": 102.0, "c": 98.0, "d": 101.0, "e": 99.0, "f": 300.0})
    assert s.excluidas == ("f",)


def test_estimativa_com_uma_amostra_nao_tem_intervalo() -> None:
    e = estimar([1000.0])
    assert e.media == 1000.0
    assert e.amplitude_relativa is None


def test_t_student_80_porcento_com_5_dados() -> None:
    assert estimar([1.0, 2.0, 3.0, 4.0, 5.0]).t_student == pytest.approx(1.53320627405894, rel=1e-9)


def test_estimar_vazio() -> None:
    with pytest.raises(ValueError, match="sem amostras"):
        estimar([])


def test_campo_arbitrio() -> None:
    c = campo_arbitrio(1000.0, 1160.0)
    assert (c.inferior, c.superior) == pytest.approx((850.0, 1150.0))
    assert not c.dentro
    assert campo_arbitrio(1000.0).usou_central
