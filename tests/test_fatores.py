import pytest
from hypothesis import given
from hypothesis import strategies as st

from avaliacao.fatores import fator_area, fator_esquina, homogeneizar_terreno
from avaliacao.modelos import AmostraTerreno, Avaliando, Natureza, Premissas, Topografia

P = Premissas()
AV = Avaliando(area_terreno=520.0, esquina=True, testada=20, topografia=Topografia.PLANO, indice_local=300)


def test_fator_area_expoente_muda_no_limite_de_30_porcento() -> None:
    assert fator_area(130, 100, P) == pytest.approx(1.3**0.25)
    assert fator_area(131, 100, P) == pytest.approx(1.31**0.125)


def test_fator_esquina() -> None:
    assert fator_esquina(amostra_esquina=False, avaliando_esquina=True, p=P) == pytest.approx(1.05)
    assert fator_esquina(amostra_esquina=True, avaliando_esquina=False, p=P) == pytest.approx(1 / 1.05)
    assert fator_esquina(amostra_esquina=True, avaliando_esquina=True, p=P) == 1.0


def test_amostra_t1_da_planilha() -> None:
    a = AmostraTerreno(
        id="T1",
        fonte="teste",
        natureza=Natureza.OFERTA,
        preco=500000,
        area=450,
        testada=15,
        topografia=Topografia.PLANO,
        esquina=False,
        indice_local=290,
    )
    h = homogeneizar_terreno(a, AV, P)
    assert h.fatores["area"] == pytest.approx(0.964500134483694, rel=1e-12)
    assert h.fatores["testada"] == pytest.approx(1.07456993182354, rel=1e-12)
    assert h.conjunto == pytest.approx(1.12576964063145, rel=1e-12)
    assert h.unitario_homogeneizado == pytest.approx(1125.76964063145, rel=1e-12)
    assert h.neutralizados == ()


def test_dado_ausente_neutraliza_e_e_registrado() -> None:
    a = AmostraTerreno(id="X", fonte="teste", natureza=Natureza.TRANSACAO, preco=100000, area=520.0)
    h = homogeneizar_terreno(a, AV, P)
    assert h.fator_oferta == 1.0
    assert set(h.neutralizados) == {"testada", "topografia", "esquina", "localizacao"}
    assert h.conjunto == pytest.approx(1.0)


@given(
    area=st.floats(min_value=50, max_value=5000),
    testada=st.floats(min_value=5, max_value=60),
    indice=st.floats(min_value=10, max_value=5000),
    esquina=st.booleans(),
    topo=st.sampled_from(list(Topografia)),
)
def test_amostra_identica_ao_avaliando_tem_fatores_unitarios(
    area: float, testada: float, indice: float, esquina: bool, topo: Topografia
) -> None:
    av = Avaliando(area_terreno=area, testada=testada, indice_local=indice, esquina=esquina, topografia=topo)
    a = AmostraTerreno(
        id="I",
        fonte="teste",
        natureza=Natureza.TRANSACAO,
        preco=area * 1000,
        area=area,
        testada=testada,
        topografia=topo,
        esquina=esquina,
        indice_local=indice,
    )
    h = homogeneizar_terreno(a, av, P)
    for valor in h.fatores.values():
        assert valor == pytest.approx(1.0)
    assert h.unitario_homogeneizado == pytest.approx(1000.0)
