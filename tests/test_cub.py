"""CUB-GO datado por competência (S2-02). Os testes usam a série sintética de tests/dados/ (critério 6)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest
from pydantic import ValidationError
from typer.testing import CliRunner

from avaliacao import dados
from avaliacao.calculo import avaliar
from avaliacao.cli import app
from avaliacao.dados import carregar_serie
from avaliacao.modelos import CUB, Caso, normalizar_competencia

from .conftest import RAIZ

CASO = RAIZ / "casos/exemplos/sintetico-01.json"
SERIE = RAIZ / "tests/dados/cub_go_sintetico.yaml"


@pytest.fixture(autouse=True)
def serie_sintetica(monkeypatch: pytest.MonkeyPatch) -> None:
    serie = carregar_serie(SERIE.read_text(encoding="utf-8"))
    monkeypatch.setattr(dados, "serie_cub", lambda: serie)


def _dados(**cub: Any) -> dict[str, Any]:
    d = json.loads(CASO.read_text(encoding="utf-8"))
    d["cub"] = cub
    return d


# 1 — série versionada com fonte e conferido; o hash muda com um byte


def test_serie_empacotada_tem_fonte_e_nao_esta_conferida() -> None:
    texto = (RAIZ / "src/avaliacao/dados/cub_go.yaml").read_text(encoding="utf-8")
    serie = carregar_serie(texto)
    assert "Sinduscon-GO" in serie.fonte
    assert serie.conferido is False


def test_mudar_um_byte_da_serie_muda_o_hash() -> None:
    texto = SERIE.read_text(encoding="utf-8")
    alterado = texto.replace("2807.15", "2807.16")
    assert alterado != texto
    assert carregar_serie(texto).hash != carregar_serie(alterado).hash


def test_serie_rejeita_competencia_ou_padrao_fora_do_formato() -> None:
    with pytest.raises(ValidationError, match="AAAA-MM"):
        carregar_serie('fonte: x\nconferido: false\ncompetencias: {"nov/2026": {N: 1.0}}\n')
    with pytest.raises(ValidationError, match="padrão desconhecido"):
        carregar_serie('fonte: x\nconferido: false\ncompetencias: {"2026-11": {R8: 1.0}}\n')


# 2 — só a competência: valores da série e regra CUB na trilha


def test_competencia_le_os_valores_da_serie_e_grava_a_regra() -> None:
    caso = Caso.model_validate(_dados(competencia="2026-11"))
    assert caso.cub is not None
    assert caso.cub.valores[next(iter(caso.cub.valores))] > 0
    assert caso.cub.fonte == "Série sintética de teste (valores fictícios)"
    res = avaliar(caso)
    regra = next(e for e in res.trilha.eventos if e.codigo == "CUB")
    assert regra.detalhes["competencia"] == "2026-11"
    assert regra.detalhes["valores"] == {"B": 2300.0, "N": 2807.15, "A": 3500.0}
    assert regra.detalhes["hash_serie"] == dados.serie_cub().hash
    assert regra.fonte is not None
    assert "Série sintética" in regra.fonte
    assert "CUB_INFORMADO_NO_CASO" not in res.trilha.codigos()


def test_mesmos_numeros_com_a_serie_e_com_os_valores_escritos() -> None:
    pela_serie = avaliar(Caso.model_validate(_dados(competencia="2026-11")))
    escrito = avaliar(Caso.model_validate_json(CASO.read_text(encoding="utf-8")))
    assert pela_serie.conclusao is not None
    assert escrito.conclusao is not None
    assert pela_serie.conclusao.valor_adotado == escrito.conclusao.valor_adotado


# 3 — competência inexistente: erro no campo, com a lista; CLI dá código 2


def test_competencia_fora_da_serie_e_erro_no_campo_com_as_disponiveis() -> None:
    with pytest.raises(ValidationError) as erro:
        Caso.model_validate(_dados(competencia="2025-01"))
    e = erro.value.errors()[0]
    assert e["loc"] == ("cub", "competencia")
    assert "2026-09, 2026-10, 2026-11" in e["msg"]


def test_competencia_fora_da_serie_na_cli_da_codigo_2(tmp_path: Path) -> None:
    arq = tmp_path / "caso.json"
    arq.write_text(json.dumps(_dados(competencia="2025-01")), encoding="utf-8")
    r = CliRunner().invoke(app, ["calcular", str(arq)])
    assert r.exit_code == 2
    assert "cub.competencia" in r.output


# 4 — competência posterior: erro; anterior além do limite: aviso; no limite: sem aviso


def test_competencia_posterior_a_data_de_referencia_e_erro() -> None:
    d = _dados(competencia="2026-11")
    d["data_referencia"] = "2026-10-31"
    with pytest.raises(ValidationError, match="posterior à data de referência"):
        Caso.model_validate(d)


@pytest.mark.parametrize(
    ("data_referencia", "aviso"),
    [("2026-11-30", False), ("2027-01-15", False), ("2027-02-01", True)],
    ids=["mesmo-mes", "no-limite-de-2-meses", "alem-do-limite"],
)
def test_defasagem_da_competencia(data_referencia: str, aviso: bool) -> None:
    d = _dados(competencia="2026-11")
    d["data_referencia"] = data_referencia
    res = avaliar(Caso.model_validate(d))
    assert ("CUB_DEFASADO" in res.trilha.codigos()) is aviso


# 5 — compatibilidade com o CUB escrito no caso (formato do S1)


def test_cub_escrito_no_caso_continua_valido_e_avisa() -> None:
    caso = Caso.model_validate_json(CASO.read_text(encoding="utf-8"))
    assert caso.cub is not None
    assert caso.cub.competencia == "2026-11"  # nov/2026 normalizado
    d = _dados(competencia="2026-11", fonte="boletim lido à mão", valores={"B": 1.0, "N": 2.0, "A": 3.0})
    res = avaliar(Caso.model_validate(d))
    aviso = next(e for e in res.trilha.eventos if e.codigo == "CUB_INFORMADO_NO_CASO")
    assert "difere da série" in aviso.descricao


def test_competencia_em_texto_livre_e_recusada_mesmo_com_valores() -> None:
    """QA-030: texto livre escapava da verificação de data posterior e de defasagem."""
    for v in ({"competencia": "novembro", "fonte": "x", "valores": {"N": 1.0}}, {"competencia": "novembro"}):
        with pytest.raises(ValidationError, match="formato"):
            CUB.model_validate(v)


@pytest.mark.parametrize(
    ("texto", "esperado"),
    [
        ("2026-11", "2026-11"),
        ("nov/2026", "2026-11"),
        (" JAN/2027 ", "2027-01"),
        ("11/2026", "2026-11"),
        ("1/2027", "2027-01"),
    ],
)
def test_normaliza_competencia(texto: str, esperado: str) -> None:
    assert normalizar_competencia(texto) == esperado
