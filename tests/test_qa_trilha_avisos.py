"""QA de fechamento do sprint 1 — trilha: avisos, explicações do enquadramento e hash das entradas
(S1-07, S1-09).

Testes marcados xfail(strict=True) expõem defeitos registrados em docs/qa/2026-12-19-sprint-01-fechamento.md.
"""

import copy
import json
import re
from collections import Counter
from pathlib import Path
from typing import Any

import pytest
from typer.testing import CliRunner

from avaliacao.calculo import ResultadoCaso, avaliar
from avaliacao.cli import app
from avaliacao.enquadramento import fundamentacao_fatores
from avaliacao.modelos import Caso
from avaliacao.saida import hash_resultado

from .conftest import RAIZ

CASO = RAIZ / "casos/exemplos/sintetico-01.json"
# JSON cru (Any vem de json.loads).
Dados = dict[str, Any]


def _base() -> Dados:
    return copy.deepcopy(json.loads(CASO.read_text(encoding="utf-8")))


def _avaliar(d: Dados) -> ResultadoCaso:
    return avaliar(Caso.model_validate(d))


def _repetidos(res: ResultadoCaso) -> list[str]:
    textos = Counter(e.descricao for e in res.trilha.avisos())
    return [t for t, n in textos.items() if n > 1]


# --- avisos repetidos --------------------------------------------------------------------------------


def test_caso_de_referencia_nao_tem_aviso_repetido() -> None:
    assert _repetidos(_avaliar(_base())) == []


@pytest.mark.xfail(strict=True, reason="QA-018")
def test_idade_acima_da_vida_util_do_avaliando_avisa_uma_vez() -> None:
    d = _base()
    d["avaliando"]["idade_aparente"] = 80
    res = _avaliar(d)
    limitada = [e for e in res.trilha.avisos() if "idade acima da vida útil" in e.descricao]
    assert len(limitada) == 1, [e.descricao for e in limitada]


@pytest.mark.xfail(strict=True, reason="QA-018")
def test_amostras_nao_usadas_de_terreno_e_imovel_nao_geram_texto_identico() -> None:
    d = _base()
    d["amostras_terreno"][0]["usar"] = False
    d["amostras_imovel"][0]["usar"] = False
    assert _repetidos(_avaliar(d)) == []


@pytest.mark.xfail(strict=True, reason="QA-018")
def test_dado_ausente_no_avaliando_e_avisado_uma_vez_e_atribuido_ao_avaliando() -> None:
    d = _base()
    del d["avaliando"]["indice_local"]
    res = _avaliar(d)
    neutros = [e for e in res.trilha.avisos() if e.codigo == "FATOR_NEUTRALIZADO"]
    assert len(neutros) <= 2  # no máximo um por método
    assert all("avaliando" in e.descricao.lower() for e in neutros)


# --- formato brasileiro nos textos da trilha mostrados pela CLI (resíduo de QA-007) ------------------

_NUMERO_AMERICANO = re.compile(r"\d\.\d+%|\d+\.\d{2}\b")


@pytest.mark.xfail(strict=True, reason="QA-020")
def test_avisos_mostrados_na_cli_usam_formato_brasileiro() -> None:
    r = CliRunner().invoke(app, ["calcular", str(CASO)])
    avisos = r.output.split("Avisos", 1)[1]
    assert _NUMERO_AMERICANO.findall(avisos) == []


@pytest.mark.xfail(strict=True, reason="QA-020")
def test_aviso_de_fator_fora_do_intervalo_usa_virgula() -> None:
    d = _base()
    d["amostras_terreno"][0]["indice_local"] = 100.0
    ev = next(e for e in _avaliar(d).trilha.avisos() if e.codigo == "FATOR_FORA_DO_INTERVALO")
    assert "0,50 a 2,00" in ev.descricao


@pytest.mark.xfail(strict=True, reason="QA-020")
def test_erro_do_campo_de_arbitrio_usa_formato_brasileiro(tmp_path: Path) -> None:
    d = _base()
    d["unitario_adotado_terreno"] = 2000
    arq = tmp_path / "caso.json"
    arq.write_text(json.dumps(d), encoding="utf-8")
    r = CliRunner().invoke(app, ["calcular", str(arq)])
    assert r.exit_code == 2
    assert "2.000,00" in r.output
    assert "948,16" in r.output


# --- explicações do enquadramento (S1-07.2 e S1-07.3) ------------------------------------------------


def test_explicacoes_vao_para_a_trilha_com_os_quatro_itens() -> None:
    res = _avaliar(_base())
    for ev in (e for e in res.trilha.eventos if e.codigo == "ENQUADRAMENTO"):
        detalhes: Dados = ev.detalhes  # pyright: ignore[reportAssignmentType]
        assert set(detalhes["explicacoes"]) == {"1", "2", "3", "4"}
        assert detalhes["itens"].keys() == detalhes["explicacoes"].keys()


def test_explicacao_do_item_2_quando_atinge_grau_iii() -> None:
    f = fundamentacao_fatores(3, 12, 3, [0.9, 1.1])
    assert f.explicacoes[2] == "12 dado(s) efetivamente usado(s); grau III exige 12: atende"
    assert f.explicacoes[4] == "conjunto de fatores entre 0,90 e 1,10; dentro de 0,80 a 1,25 (grau III)"
    assert f.motivos == ()


def test_explicacao_do_item_4_fora_do_grau_iii() -> None:
    f = fundamentacao_fatores(2, 5, 2, [0.3, 1.0])
    assert f.itens[4] == 0
    assert f.explicacoes[4] == "conjunto de fatores entre 0,30 e 1,00; grau III exige 0,80 a 1,25"
    assert f.grau is None


@pytest.mark.xfail(strict=True, reason="QA-019")
def test_explicacao_distingue_ponto_informado_de_ponto_por_padrao() -> None:
    informado = _base()
    informado["pontuacao_terreno"] = {"caracterizacao_avaliando": 1, "identificacao_dados": 1}
    padrao = _base()
    del padrao["pontuacao_terreno"]
    a, b = _avaliar(informado).terreno, _avaliar(padrao).terreno
    assert a is not None
    assert b is not None
    assert a.fundamentacao.itens == b.fundamentacao.itens
    assert a.fundamentacao.explicacoes[1] != b.fundamentacao.explicacoes[1]
    assert "informado pelo avaliador" not in b.fundamentacao.explicacoes[1]


# --- hash das entradas -------------------------------------------------------------------------------


def _omitido_e_explicito() -> list[tuple[str, Dados, Dados]]:
    pares: list[tuple[str, Dados, Dados]] = []
    a, b = _base(), _base()
    del a["avaliando"]["esquina"]
    b["avaliando"]["esquina"] = False
    pares.append(("esquina", a, b))
    a, b = _base(), _base()
    del a["avaliando"]["topografia"]
    b["avaliando"]["topografia"] = "plano"
    pares.append(("topografia", a, b))
    a, b = _base(), _base()
    b["fator_comercializacao"] = 1.0
    pares.append(("fator_comercializacao", a, b))
    return pares


@pytest.mark.xfail(strict=True, reason="QA-015")
@pytest.mark.parametrize(
    ("campo", "omitido", "explicito"), _omitido_e_explicito(), ids=["esquina", "topografia", "fc"]
)
def test_mesmo_hash_de_entrada_implica_mesmo_resultado(campo: str, omitido: Dados, explicito: Dados) -> None:
    r1, r2 = _avaliar(omitido), _avaliar(explicito)
    if r1.hash_entradas == r2.hash_entradas:
        assert hash_resultado(r1) == hash_resultado(r2), campo
