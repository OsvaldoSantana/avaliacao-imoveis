import json
from pathlib import Path

from typer.testing import CliRunner

from avaliacao.calculo import avaliar
from avaliacao.cli import app
from avaliacao.modelos import Caso
from avaliacao.saida import para_json

from .conftest import RAIZ

CASO = RAIZ / "casos/exemplos/sintetico-01.json"


def test_mesma_entrada_mesma_saida(caso_sintetico: Caso) -> None:
    assert para_json(avaliar(caso_sintetico)) == para_json(avaliar(caso_sintetico))


def test_trilha_registra_regras(caso_sintetico: Caso) -> None:
    res = avaliar(caso_sintetico)
    codigos = res.trilha.codigos()
    assert {"SANEAMENTO_CHAUVENET", "ENQUADRAMENTO", "EVOLUTIVO"} <= set(codigos)
    assert len(res.hash_entradas) == 64


def test_cli_calcula_e_grava(tmp_path: Path) -> None:
    destino = tmp_path / "saida"
    r = CliRunner().invoke(app, ["calcular", str(CASO), "--saida", str(destino)])
    assert r.exit_code == 0, r.output
    assert "Terreno (fatores)" in r.output
    dados = json.loads((destino / "resultado.json").read_text(encoding="utf-8"))
    assert dados["terreno"]["amostras"][5]["entra"] is False
    trilha = json.loads((destino / "trilha.json").read_text(encoding="utf-8"))
    assert trilha["hash_resultado"] == dados["hash_resultado"]
    conf = CliRunner().invoke(app, ["conferir", str(CASO), str(destino / "resultado.json")])
    assert conf.exit_code == 0, conf.output
    assert "Confere" in conf.output


def test_cli_erro_de_validacao(tmp_path: Path) -> None:
    ruim = tmp_path / "ruim.json"
    ruim.write_text('{"id": "x"}', encoding="utf-8")
    r = CliRunner().invoke(app, ["calcular", str(ruim)])
    assert r.exit_code == 2
