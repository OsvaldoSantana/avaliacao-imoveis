"""Ramos de homogeneização de imóveis e avisos de fatores que o caso sintético não exercita (S2-09.4)."""

import pytest

from avaliacao.fatores import homogeneizar_imovel, homogeneizar_terreno, registrar_avisos
from avaliacao.modelos import (
    CUB,
    AmostraImovel,
    AmostraTerreno,
    Avaliando,
    Estado,
    Natureza,
    Padrao,
    Premissas,
)
from avaliacao.trilha import Trilha

P = Premissas()
CUB_FICTICIO = CUB(competencia="2026-11", fonte="teste", valores={Padrao.NORMAL: 2800.0, Padrao.ALTO: 3500.0})
AV = Avaliando(
    area_terreno=400.0, area_construida=200.0, padrao=Padrao.NORMAL, idade_aparente=10, estado=Estado.C
)


def _amostra(**extra: object) -> AmostraImovel:
    dados: dict[str, object] = {
        "id": "C9",
        "fonte": "teste",
        "natureza": Natureza.OFERTA,
        "preco": 800000.0,
        "area_construida": 200.0,
    }
    dados.update(extra)
    return AmostraImovel.model_validate(dados)


def test_avaliando_sem_area_construida_e_erro() -> None:
    av = Avaliando(area_terreno=400.0)
    with pytest.raises(ValueError, match="sem área construída"):
        homogeneizar_imovel(_amostra(), av, P, CUB_FICTICIO, None)


def test_sem_cub_o_fator_padrao_e_neutralizado_pelo_avaliando() -> None:
    h = homogeneizar_imovel(_amostra(padrao=Padrao.ALTO), AV, P, None, None)
    assert h.fatores["padrao"] == 1.0
    assert "padrao" in h.neutralizados_avaliando
    assert "conservacao" in h.neutralizados_avaliando


def test_amostra_sem_padrao_ou_sem_estado_neutraliza_na_amostra() -> None:
    h = homogeneizar_imovel(_amostra(idade_aparente=5), AV, P, CUB_FICTICIO, 0.8)
    assert {"padrao", "conservacao"} <= set(h.neutralizados)
    assert h.fatores["padrao"] == 1.0
    assert h.fatores["conservacao"] == 1.0


def test_cub_sem_o_padrao_da_amostra_e_erro_claro() -> None:
    cub = CUB(competencia="2026-11", fonte="teste", valores={Padrao.NORMAL: 2800.0})
    with pytest.raises(ValueError, match="CUB sem valor para o padrão"):
        homogeneizar_imovel(_amostra(padrao=Padrao.BAIXO), AV, P, cub, None)


def test_fator_padrao_e_razao_dos_cub() -> None:
    h = homogeneizar_imovel(_amostra(padrao=Padrao.ALTO), AV, P, CUB_FICTICIO, None)
    assert h.fatores["padrao"] == pytest.approx(2800.0 / 3500.0, rel=1e-12)


def test_idade_acima_da_vida_util_vira_decisao_do_motor_na_trilha() -> None:
    a = _amostra(idade_aparente=90, estado=Estado.C)
    h = homogeneizar_imovel(a, AV, P, CUB_FICTICIO, 0.8)
    assert h.observacoes
    t = Trilha()
    registrar_avisos(h, "imovel", t)
    assert "DECISAO_DO_MOTOR" in t.codigos()


def test_avaliando_sem_testada_neutraliza_em_todas_as_amostras() -> None:
    av = Avaliando(area_terreno=400.0)
    a = AmostraTerreno(
        id="T9", fonte="teste", natureza=Natureza.OFERTA, preco=400000.0, area=400.0, testada=12
    )
    h = homogeneizar_terreno(a, av, P)
    assert "testada" in h.neutralizados_avaliando
    t = Trilha()
    registrar_avisos(h, "terreno", t)
    avisos = [e for e in t.eventos if e.codigo == "FATOR_NEUTRALIZADO"]
    assert avisos[0].detalhes["origem"] == "avaliando"
