from avaliacao.enquadramento import fundamentacao_fatores, pontos_intervalo, pontos_quantidade, precisao


def test_pontos_quantidade() -> None:
    assert [pontos_quantidade(n) for n in (2, 3, 5, 11, 12)] == [0, 1, 2, 2, 3]


def test_pontos_intervalo() -> None:
    assert pontos_intervalo([0.85, 1.2]) == 3
    assert pontos_intervalo([0.68, 1.35]) == 2
    assert pontos_intervalo([0.45, 1.0]) == 1
    assert pontos_intervalo([0.3, 1.0]) == 0
    assert pontos_intervalo([]) == 0


def test_grau_iii_exige_itens_2_e_4_no_grau_iii() -> None:
    f = fundamentacao_fatores(caracterizacao=3, n=12, identificacao=3, conjuntos=[0.9, 1.1])
    assert (f.total, f.grau) == (12, "III")
    f2 = fundamentacao_fatores(caracterizacao=3, n=11, identificacao=3, conjuntos=[0.9, 1.1])
    assert f2.total == 11
    assert f2.grau == "II"
    assert any("item 2" in m for m in f2.motivos)


def test_sem_grau_com_menos_de_3_dados() -> None:
    assert fundamentacao_fatores(3, 2, 3, [1.0]).grau is None


def test_precisao() -> None:
    assert [precisao(a) for a in (0.30, 0.31, 0.40, 0.50, 0.51, None)] == ["III", "II", "II", "I", None, None]
