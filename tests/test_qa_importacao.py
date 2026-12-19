"""QA do sprint 2: importação do CSV de captura (S2-03).

Bordas do formato e defeitos QA-031, QA-033, QA-034 e QA-035.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from typer.testing import CliRunner

from avaliacao.calculo import avaliar
from avaliacao.cli import app
from avaliacao.importacao import (
    ColunaProibidaError,
    Relatorio,
    _numero,  # pyright: ignore[reportPrivateUsage]
    importar,
)
from avaliacao.modelos import Caso

from .conftest import RAIZ

BASE = RAIZ / "casos/exemplos/sintetico-01.json"
CAB = (
    "id;tipo;fonte;data_coleta;print;endereco;natureza;preco;area_terreno;area_construida;testada;usar;"
    "confirmada"
)


def _base() -> Caso:
    return Caso.model_validate_json(BASE.read_text(encoding="utf-8"))


def _lin(id_: str, preco: str = "500000", area: str = "450", **extra: str) -> str:
    c = {
        "fonte": f"https://exemplo.invalido/{id_}",
        "endereco": f"Rua Exemplo, Qd. {id_}",
        "usar": "S",
        "conf": "",
    }
    c.update(extra)
    return (
        f"{id_};terreno;{c['fonte']};2026-12-01;prints/{id_}.png;{c['endereco']};oferta;{preco};{area};;15;"
        f"{c['usar']};{c['conf']}"
    )


SEIS = [_lin(f"T{i}", preco=str(400_000 + 20_000 * i)) for i in range(1, 7)]


def _imp(texto: str) -> tuple[Caso, Relatorio]:
    return importar(texto, _base())


def _contagem(rel: Relatorio) -> tuple[int, int, int, int]:
    return rel.lidas, rel.importadas, rel.desativadas, rel.rejeitadas


# --- formato do arquivo que passa ------------------------------------------------------------------------


def test_aspas_com_separador_e_aspas_dentro_do_endereco() -> None:
    caso, rel = _imp("\n".join([CAB, *SEIS[:5], _lin("T6", endereco='"Rua A; Qd. 3, ""esquina"""')]))
    assert _contagem(rel) == (6, 6, 0, 0)
    assert caso.amostras_terreno[-1].endereco == 'Rua A; Qd. 3, "esquina"'


def test_linhas_em_branco_e_so_separadores_sao_ignoradas_e_nao_contam() -> None:
    _, rel = _imp("\n".join([CAB, SEIS[0], "", ";;;;;;;;;;;;", "   ", *SEIS[1:], ""]))
    assert _contagem(rel) == (6, 6, 0, 0)


def test_crlf_e_bom() -> None:
    _, rel = _imp("\ufeff" + "\r\n".join([CAB, *SEIS]) + "\r\n")
    assert _contagem(rel) == (6, 6, 0, 0)


def test_cabecalho_com_maiusculas_e_espacos() -> None:
    _, rel = _imp("\n".join([";".join(f" {c.upper()} " for c in CAB.split(";")), *SEIS]))
    assert rel.importadas == 6


def test_campo_multilinha_mantem_o_numero_da_linha_fisica() -> None:
    _, rel = _imp(
        "\n".join([CAB, SEIS[0], _lin("T2", endereco='"Rua A\nQd. 3"'), _lin("T3", preco="0"), *SEIS[3:]])
    )
    assert [(o.linha, o.coluna) for o in rel.rejeicoes] == [(5, "preco")]


@pytest.mark.parametrize(
    ("texto", "valor"),
    [
        ("1.500", 1500.0),
        ("1,5", 1.5),
        ("1.500,00", 1500.0),
        ("1.500.000,50", 1_500_000.5),
        ("500 000", 500_000.0),
    ],
)
def test_numeros_no_formato_brasileiro(texto: str, valor: float) -> None:
    assert _numero(texto, "preco") == valor


@pytest.mark.parametrize("texto", ["1,500,000", "R$ 500.000,00", "quinhentos", "inf", "nan"])
def test_numeros_invalidos_rejeitam(texto: str) -> None:
    with pytest.raises(ValueError, match="número inválido"):
        _numero(texto, "preco")


@pytest.mark.parametrize(
    ("preco", "area"), [("200000", "300"), ("220000", "330"), ("55000", "330"), ("50000", "300")]
)
def test_unitario_exatamente_no_limite_da_faixa_entra(preco: str, area: str) -> None:
    """Razão 2,00 ou 0,50 da mediana (110.000 / 330), com quocientes que não são exatos em ponto flutuante."""
    base = [_lin(f"M{i}", preco="110000", area="330") for i in range(3)]
    caso, rel = _imp("\n".join([CAB, *base, _lin("X", preco=preco, area=area)]))
    assert rel.desativadas == 0
    assert {a.id: a.usar for a in caso.amostras_terreno}["X"] is True


def test_duplicata_confirmada_entra_e_o_relatorio_registra() -> None:
    _, rel = _imp(
        "\n".join([CAB, _lin("T1", endereco="Rua X"), _lin("T2", endereco="Rua X", conf="S"), *SEIS[2:]])
    )
    assert {o.codigo for o in rel.avisos if o.id == "T2"} == {"AMOSTRA_DUPLICADA", "AVISO_CONFIRMADO"}
    assert rel.desativadas == 0


def test_cli_com_todas_as_linhas_rejeitadas_grava_caso_sem_amostras(tmp_path: Path) -> None:
    """Comportamento atual registrado (observação do QA): saída 0 e um caso sem nenhuma amostra."""
    saida = tmp_path / "c.json"
    r = CliRunner().invoke(
        app,
        [
            "importar",
            str(RAIZ / "casos/exemplos/captura-erros.csv"),
            "--caso",
            str(BASE),
            "--saida",
            str(saida),
        ],
    )
    assert r.exit_code == 0
    caso = json.loads(saida.read_text(encoding="utf-8"))
    assert caso["amostras_terreno"] == caso["amostras_imovel"] == []


# --- defeitos --------------------------------------------------------------------------------------------


@pytest.mark.xfail(strict=True, reason="QA-031")
def test_importar_nao_transforma_padrao_presumido_em_valor_declarado() -> None:
    """O caso base omite esquina, topografia e FC. Depois de importar, os três viram 'informados': somem os
    avisos PADRAO_DO_AVALIANDO e FC_ARBITRADO, e o aviso do evolutivo passa a dizer que o FC foi informado."""
    d = json.loads(BASE.read_text(encoding="utf-8"))
    del d["avaliando"]["esquina"]
    del d["avaliando"]["topografia"]
    d.pop("fator_comercializacao", None)
    base = Caso.model_validate(d)
    linhas = [CAB]
    for a in d["amostras_terreno"]:
        linhas.append(
            f"{a['id']};terreno;{a['fonte']};2026-12-01;p/{a['id']}.png;Rua {a['id']};{a['natureza']};"
            f"{a['preco']};{a['area']};;{a.get('testada', '')};S;S"
        )
    novo, _ = importar("\n".join(linhas), base)
    assert novo.avaliando.model_fields_set == base.avaliando.model_fields_set
    assert ("fator_comercializacao" in novo.model_fields_set) is False
    antes = {e.codigo for e in avaliar(base).trilha.avisos()}
    depois = {e.codigo for e in avaliar(novo).trilha.avisos()}
    assert {"PADRAO_DO_AVALIANDO"} <= antes
    assert {"PADRAO_DO_AVALIANDO"} <= depois


@pytest.mark.xfail(strict=True, reason="QA-033")
@pytest.mark.parametrize("texto", ["450.5", "1.5", "1e3", "1_000", "５００"])
def test_numero_fora_do_formato_documentado_e_rejeitado(texto: str) -> None:
    """docs/coleta/formato-captura.md: vírgula decimal, ponto só como milhar. Hoje '450.5' vira 450,5 e
    '450.500' vira 450.500: a mesma grafia muda de escala conforme o número de casas."""
    with pytest.raises(ValueError, match="número inválido"):
        _numero(texto, "area_terreno")


@pytest.mark.xfail(strict=True, reason="QA-034")
def test_ponto_e_virgula_no_fim_das_linhas_do_excel_e_aceito() -> None:
    texto = "\n".join([CAB + ";", *(f"{linha};" for linha in SEIS)])
    _, rel = _imp(texto)
    assert rel.importadas == 6


@pytest.mark.xfail(strict=True, reason="QA-034")
def test_separador_errado_e_explicado_como_separador() -> None:
    texto = "\n".join([CAB.replace(";", ","), *(linha.replace(";", ",") for linha in SEIS)])
    with pytest.raises(ColunaProibidaError) as erro:
        _imp(texto)
    assert "separador" in str(erro.value)


@pytest.mark.xfail(strict=True, reason="QA-035")
def test_motivo_do_usar_false_da_importacao_chega_na_trilha() -> None:
    """Duplicata entra com usar = false, mas o caso gravado não guarda o motivo: a trilha do cálculo só diz
    'marcadas para não usar', e a confirmação do avaliador (confirmada = S) também se perde."""
    caso, _ = _imp("\n".join([CAB, _lin("T1", endereco="Rua X"), _lin("T2", endereco="Rua X"), *SEIS[2:]]))
    textos = " ".join(e.descricao + json.dumps(e.detalhes) for e in avaliar(caso).trilha.eventos)
    assert "DUPLICADA" in textos.upper()
