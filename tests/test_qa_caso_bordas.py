"""QA do sprint 1 — bordas do caso completo (avaliar): amostras, CUB, depreciação, FC e campo de arbítrio.

Testes marcados xfail(strict=True) expõem defeitos registrados em docs/qa/2026-12-18-sprint-01.md.
"""

import copy
import json
from typing import Any

import pytest
from pydantic import ValidationError

from avaliacao.calculo import ResultadoCaso, avaliar
from avaliacao.modelos import Caso

from .conftest import RAIZ

# JSON do caso como dicionário cru: o teste altera campos antes de validar (Any vem de json.loads).
CasoJSON = dict[str, Any]


def _base() -> CasoJSON:
    texto = (RAIZ / "casos/exemplos/sintetico-01.json").read_text(encoding="utf-8")
    return copy.deepcopy(json.loads(texto))


def _avaliar(d: CasoJSON) -> ResultadoCaso:
    return avaliar(Caso.model_validate(d))


# --- poucos dados ------------------------------------------------------------------------------------


@pytest.mark.parametrize("n", [1, 2, 3])
def test_poucas_amostras_nao_levantam_excecao(n: int) -> None:
    d = _base()
    d["amostras_terreno"] = d["amostras_terreno"][:n]
    d["amostras_imovel"] = d["amostras_imovel"][:n]
    res = _avaliar(d)
    assert res.terreno is not None
    assert res.imovel is not None
    assert res.terreno.estimativa.n == n
    assert res.terreno.saneamento.excluidas == ()


@pytest.mark.parametrize("n", [1, 2])
def test_menos_de_3_amostras_nao_recebe_grau_de_precisao(n: int) -> None:
    d = _base()
    d["amostras_terreno"] = d["amostras_terreno"][:n]
    res = _avaliar(d)
    assert res.terreno is not None
    assert res.terreno.precisao is None
    assert any("insuficiente" in e.descricao.lower() for e in res.trilha.eventos)


def test_caso_sem_amostras_registra_insuficiencia() -> None:
    d = _base()
    d["amostras_terreno"] = []
    d["amostras_imovel"] = []
    res = _avaliar(d)
    assert res.trilha.eventos, "nenhum evento explica a ausência de valor"


def test_todas_as_amostras_desmarcadas_nao_levantam_excecao() -> None:
    d = _base()
    for a in d["amostras_terreno"]:
        a["usar"] = False
    _avaliar(d)


def test_amostra_desmarcada_nao_entra_e_e_registrada() -> None:
    d = _base()
    d["amostras_terreno"][5]["usar"] = False  # T6, a que o Chauvenet excluiria
    res = _avaliar(d)
    assert res.terreno is not None
    assert res.terreno.ignoradas == ("T6",)
    assert "T6" not in {h.id for h in res.terreno.amostras}
    assert res.terreno.estimativa.n == 5
    assert "AMOSTRA_NAO_USADA" in res.trilha.codigos()


def test_amostras_todas_iguais_nao_excluem_e_dao_amplitude_zero() -> None:
    d = _base()
    t1 = d["amostras_terreno"][0]
    d["amostras_terreno"] = [dict(t1, id=f"T{i}") for i in range(1, 7)]
    res = _avaliar(d)
    assert res.terreno is not None
    assert res.terreno.saneamento.excluidas == ()
    assert res.terreno.estimativa.amplitude_relativa == 0
    assert res.terreno.precisao == "III"


def test_amostras_equivalentes_por_caminhos_diferentes_nao_excluem() -> None:
    d = _base()
    av = d["avaliando"]

    def amostra(i: str, natureza: str, preco: float) -> dict[str, Any]:
        return {
            "id": i,
            "natureza": natureza,
            "preco": preco,
            "fonte": "teste",
            "area": av["area_terreno"],
            "testada": av["testada"],
            "topografia": av["topografia"],
            "esquina": av["esquina"],
            "indice_local": av["indice_local"],
        }

    # transação a 301.000 e oferta a 301.000/0,9: o mesmo unitário depois do fator de oferta
    d["amostras_terreno"] = [amostra(f"X{i}", "transacao", 301000.0) for i in range(5)]
    d["amostras_terreno"].append(amostra("O", "oferta", 301000.0 / 0.9))
    res = _avaliar(d)
    assert res.terreno is not None
    assert res.terreno.saneamento.excluidas == ()


# --- CUB ---------------------------------------------------------------------------------------------


def test_amostras_com_padrao_diferente_sem_cub_nao_passam_em_silencio() -> None:
    d = _base()
    del d["cub"]
    with pytest.raises((ValidationError, ValueError), match="CUB"):
        _avaliar(d)


def test_padrao_usado_sem_valor_no_cub_e_erro_claro() -> None:
    d = _base()
    del d["cub"]["valores"]["A"]  # C3 é padrão alto
    with pytest.raises(ValueError, match="CUB sem valor para o padrão A"):
        _avaliar(d)


def test_padrao_sem_cub_so_em_amostra_desmarcada_nao_bloqueia() -> None:
    d = _base()
    del d["cub"]["valores"]["A"]
    d["amostras_imovel"][2]["usar"] = False  # C3
    res = _avaliar(d)
    assert res.imovel is not None
    assert res.imovel.ignoradas == ("C3",)


def test_fator_padrao_e_razao_de_cub() -> None:
    res = _avaliar(_base())
    assert res.imovel is not None
    c4 = next(h for h in res.imovel.amostras if h.id == "C4")  # padrão B, avaliando N
    assert c4.fatores["padrao"] == pytest.approx(2807.15 / 2300, rel=1e-12)


# --- avaliando sem idade ou estado -------------------------------------------------------------------


@pytest.mark.parametrize("campo", ["idade_aparente", "estado"])
def test_avaliando_sem_idade_ou_estado_neutraliza_conservacao_e_registra(campo: str) -> None:
    d = _base()
    del d["avaliando"][campo]
    res = _avaliar(d)
    assert res.imovel is not None
    for h in res.imovel.amostras:
        assert h.fatores["conservacao"] == 1.0
        assert "conservacao" in h.neutralizados_avaliando  # dado ausente no avaliando (QA-018)
    # um aviso só, atribuído ao avaliando, em vez de um por amostra (QA-018)
    eventos = [e for e in res.trilha.eventos if e.codigo == "FATOR_NEUTRALIZADO"]
    assert len(eventos) == 1
    assert eventos[0].detalhes["origem"] == "avaliando"


def test_evolutivo_omitido_e_explicado_na_trilha() -> None:
    d = _base()
    del d["avaliando"]["estado"]
    res = _avaliar(d)
    assert res.evolutivo is None
    assert any("evolutivo" in e.descricao.lower() for e in res.trilha.eventos)


# --- fator de comercialização ------------------------------------------------------------------------


@pytest.mark.parametrize("fc", [0.8, 1.0, 1.15])
def test_fator_comercializacao_multiplica_vt_mais_cb_e_nao_toca_o_comparativo(fc: float) -> None:
    ref = _avaliar(_base())
    d = _base()
    d["fator_comercializacao"] = fc
    res = _avaliar(d)
    assert res.evolutivo is not None
    assert ref.evolutivo is not None
    assert res.evolutivo.fator_comercializacao == fc
    vt_cb = res.evolutivo.valor_terreno + res.evolutivo.custo_benfeitorias
    assert res.evolutivo.valor == pytest.approx(vt_cb * fc, rel=1e-12)
    assert vt_cb == pytest.approx(ref.evolutivo.valor, rel=1e-12)
    assert res.imovel is not None
    assert ref.imovel is not None
    assert res.imovel.valor == ref.imovel.valor


@pytest.mark.parametrize("fc", [0, -0.5])
def test_fator_comercializacao_nao_positivo_e_rejeitado(fc: float) -> None:
    d = _base()
    d["fator_comercializacao"] = fc
    with pytest.raises(ValidationError, match="fator_comercializacao"):
        Caso.model_validate(d)


# --- campo de arbítrio -------------------------------------------------------------------------------


def test_unitario_adotado_dentro_do_campo_e_usado_e_registrado() -> None:
    d = _base()
    d["unitario_adotado_terreno"] = 1200.0  # central 1.121,42; campo [953,20; 1.289,63]
    res = _avaliar(d)
    assert res.terreno is not None
    assert res.terreno.unitario == 1200.0
    assert res.terreno.campo.dentro
    assert "CAMPO_ARBITRIO" in res.trilha.codigos()


def test_unitario_adotado_no_limite_do_campo_e_aceito() -> None:
    d = _base()
    central = 1115.48648506478
    d["unitario_adotado_terreno"] = central * 1.15 - 1e-6
    res = _avaliar(d)
    assert res.terreno is not None
    assert res.terreno.campo.dentro


@pytest.mark.parametrize("adotado", [2000.0, 900.0])
def test_unitario_adotado_fora_do_campo_e_erro(adotado: float) -> None:
    d = _base()
    d["unitario_adotado_terreno"] = adotado
    with pytest.raises(ValueError, match="campo de arbítrio"):
        _avaliar(d)


# --- pontuação informada pelo avaliador --------------------------------------------------------------


def test_pontuacao_ausente_entra_com_1_ponto() -> None:
    d = _base()
    del d["pontuacao_terreno"]
    res = _avaliar(d)
    assert res.terreno is not None
    assert res.terreno.fundamentacao.itens[1] == 1
    assert res.terreno.fundamentacao.itens[3] == 1
    assert res.trilha.codigos().count("PONTUACAO_NAO_INFORMADA") == 2
