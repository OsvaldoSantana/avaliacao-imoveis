"""QA de fechamento do sprint 1 — conclusão: método adotado, arredondamento, Sefaz e bases municipais (S1-08).

Testes marcados xfail(strict=True) expõem defeitos registrados em docs/qa/2026-12-19-sprint-01-fechamento.md.
"""

import copy
import json
from pathlib import Path
from typing import Any

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st
from typer.testing import CliRunner

from avaliacao.calculo import ResultadoCaso, avaliar
from avaliacao.cli import app
from avaliacao.conclusao import Candidatos, arredondar, concluir
from avaliacao.modelos import BaseMunicipal, Caso, Metodo
from avaliacao.trilha import Trilha

from .conftest import RAIZ

CASO = RAIZ / "casos/exemplos/sintetico-01.json"
# JSON cru (Any vem de json.loads).
Dados = dict[str, Any]


def _base() -> Dados:
    return copy.deepcopy(json.loads(CASO.read_text(encoding="utf-8")))


def _avaliar(d: Dados) -> ResultadoCaso:
    return avaliar(Caso.model_validate(d))


# --- caso de referência: confronto com a Sefaz e piso municipal -------------------------------------


def test_confronto_da_tabela_de_referencia() -> None:
    """Linha "Conclusão — confronto" do sprint: −33,36% ante a Sefaz; piso OK com venal de R$ 900.000."""
    d = _base()
    d["valor_referencia_sefaz"] = 2_200_000
    d["bases_municipais"] = [{"descricao": "valor venal IPTU", "valor": 900_000}]
    c = _avaliar(d).conclusao
    assert c is not None
    assert c.diferenca_sefaz == pytest.approx(-0.3336363636363636, rel=1e-9)
    assert c.piso_municipal == 900_000
    assert c.abaixo_do_piso is False


def test_piso_e_a_maior_base_municipal() -> None:
    d = _base()
    d["bases_municipais"] = [
        {"descricao": "valor venal IPTU", "valor": 900_000},
        {"descricao": "base do ITBI", "valor": 1_500_000},
        {"descricao": "outra", "valor": 1_000_000},
    ]
    res = _avaliar(d)
    assert res.conclusao is not None
    assert res.conclusao.piso_municipal == 1_500_000
    assert res.conclusao.abaixo_do_piso
    assert res.trilha.codigos().count("PISO_MUNICIPAL") == 1


@pytest.mark.parametrize(("piso", "abaixo"), [(1_466_000.0, False), (1_466_000.01, True)])
def test_piso_no_limite_exato(piso: float, abaixo: bool) -> None:
    c = concluir(
        Candidatos(1_466_403.25, None), None, None, [BaseMunicipal(descricao="IPTU", valor=piso)], Trilha()
    )
    assert c is not None
    assert c.abaixo_do_piso is abaixo


def test_sem_sefaz_nem_bases_nao_ha_confronto() -> None:
    d = _base()
    d.pop("valor_referencia_sefaz", None)
    d.pop("bases_municipais", None)
    res = _avaliar(d)
    assert res.conclusao is not None
    assert (res.conclusao.diferenca_sefaz, res.conclusao.piso_municipal) == (None, None)
    assert "CONFRONTO_SEFAZ" not in res.trilha.codigos()
    assert "PISO_MUNICIPAL" not in res.trilha.codigos()


def test_cli_mostra_a_diferenca_para_a_sefaz_em_formato_brasileiro(tmp_path: Path) -> None:
    d = _base()
    d["valor_referencia_sefaz"] = 2_200_000
    arq = tmp_path / "caso.json"
    arq.write_text(json.dumps(d), encoding="utf-8")
    r = CliRunner().invoke(app, ["calcular", str(arq)])
    assert r.exit_code == 0
    assert "em relação ao valor da Sefaz: -33,4%" in r.output


def test_confronto_sefaz_nao_cita_tabela_de_veiculos() -> None:
    d = _base()
    d["valor_referencia_sefaz"] = 2_200_000
    ev = next(e for e in _avaliar(d).trilha.eventos if e.codigo == "CONFRONTO_SEFAZ")
    assert "FIPE" not in ev.descricao
    assert ev.fonte


# --- método adotado ----------------------------------------------------------------------------------


def test_metodo_evolutivo_adotado_usa_o_evolutivo_arredondado() -> None:
    d = _base()
    d["metodo_adotado"] = "evolutivo"
    res = _avaliar(d)
    assert res.conclusao is not None
    assert res.evolutivo is not None
    assert res.conclusao.metodo is Metodo.EVOLUTIVO
    assert res.conclusao.valor_calculado == res.evolutivo.valor
    assert res.conclusao.valor_adotado == 1_820_000.0
    assert res.conclusao.divergencia_metodos == pytest.approx(0.24116391038191473, rel=1e-9)


def test_metodo_evolutivo_sem_evolutivo_calculado_e_erro_sem_traceback(tmp_path: Path) -> None:
    d = _base()
    del d["avaliando"]["estado"]
    d["metodo_adotado"] = "evolutivo"
    arq = tmp_path / "caso.json"
    arq.write_text(json.dumps(d), encoding="utf-8")
    r = CliRunner().invoke(app, ["calcular", str(arq)])
    assert r.exit_code == 2
    assert isinstance(r.exception, SystemExit)
    assert "método adotado 'evolutivo' sem valor calculado" in r.output


def test_metodo_comparativo_com_imovel_insuficiente_e_erro() -> None:
    d = _base()
    d["amostras_imovel"] = d["amostras_imovel"][:2]
    d["metodo_adotado"] = "comparativo"
    with pytest.raises(ValueError, match="sem valor calculado"):
        _avaliar(d)


def test_erro_do_metodo_evolutivo_diz_o_que_faltou() -> None:
    d = _base()
    del d["avaliando"]["estado"]
    d["metodo_adotado"] = "evolutivo"
    with pytest.raises(ValueError, match=r"estado|benfeitorias"):
        _avaliar(d)


def test_troca_automatica_para_o_evolutivo_e_avisada() -> None:
    d = _base()
    d["amostras_imovel"] = d["amostras_imovel"][:2]  # comparativo insuficiente
    res = _avaliar(d)
    assert res.conclusao is not None
    assert res.conclusao.metodo is Metodo.EVOLUTIVO
    regra = next(e for e in res.trilha.eventos if e.codigo == "CONCLUSAO")
    explicado = [e for e in res.trilha.avisos() if "comparativo" in e.descricao.lower()]
    assert explicado or "insuficiente" in regra.descricao.lower()


def test_lote_vago_tem_valor_adotado() -> None:
    d = _base()
    d["amostras_imovel"] = []
    del d["cub"]
    for campo in ("area_construida", "padrao", "idade_aparente", "estado"):
        del d["avaliando"][campo]
    res = _avaliar(d)
    assert res.terreno is not None
    assert res.conclusao is not None
    assert res.conclusao.valor_adotado == arredondar(res.terreno.valor)


def test_lote_vago_nao_quebra_e_registra_o_evolutivo() -> None:
    d = _base()
    d["amostras_imovel"] = []
    del d["cub"]
    for campo in ("area_construida", "padrao", "idade_aparente", "estado"):
        del d["avaliando"][campo]
    res = _avaliar(d)
    assert res.terreno is not None
    assert res.terreno.valor == pytest.approx(580_052.972233687, rel=1e-9)
    assert "EVOLUTIVO_NAO_CALCULADO" in res.trilha.codigos()


# --- arredondamento ----------------------------------------------------------------------------------


@settings(max_examples=200)
@given(st.floats(min_value=50_000, max_value=1e9, allow_nan=False, allow_infinity=False))
def test_valor_adotado_e_multiplo_de_mil_e_dista_no_maximo_500(valor: float) -> None:
    """A partir de R$ 50.000, R$ 500 é no máximo 1%: o passo de R$ 1.000 vale sempre (ADR 0004, regra 2)."""
    adotado = arredondar(valor)
    assert adotado % 1000 == 0
    assert abs(adotado - valor) <= 500


@settings(max_examples=200)
@given(st.floats(min_value=1, max_value=1e9, allow_nan=False, allow_infinity=False))
def test_arredondamento_nunca_passa_de_1_porcento(valor: float) -> None:
    """Abaixo de R$ 50.000 o passo diminui para respeitar o limite de 1% (ADR 0004, regra 2)."""
    assert abs(arredondar(valor) - valor) <= 0.01 * valor + 1e-9


@settings(max_examples=60, deadline=None)
@given(fator=st.floats(min_value=0.5, max_value=2.0, allow_nan=False, allow_infinity=False))
def test_conclusao_sempre_vem_do_metodo_e_arredonda(fator: float) -> None:
    """Escalar os preços de casa escala o comparativo; a conclusão acompanha, sempre múltipla de R$ 1.000."""
    d = _base()
    for a in d["amostras_imovel"]:
        a["preco"] = a["preco"] * fator
    res = _avaliar(d)
    assert res.imovel is not None
    assert res.conclusao is not None
    assert res.conclusao.valor_calculado == res.imovel.valor
    assert res.conclusao.valor_adotado % 1000 == 0
    assert res.imovel.valor == pytest.approx(1_466_403.2518383 * fator, rel=1e-9)
