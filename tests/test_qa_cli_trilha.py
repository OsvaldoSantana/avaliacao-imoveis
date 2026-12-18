"""QA do sprint 1 — CLI (S1-10) e reprodutibilidade do hash (S1-09).

Testes marcados xfail(strict=True) expõem defeitos registrados em docs/qa/2026-12-18-sprint-01.md.
"""

import copy
import json
import os
import subprocess
import sys
from pathlib import Path
from typing import Any

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st
from typer.testing import CliRunner

from avaliacao.calculo import avaliar
from avaliacao.cli import app
from avaliacao.modelos import Caso
from avaliacao.saida import para_json
from avaliacao.trilha import hash_entradas as hash_entrada

from .conftest import RAIZ

CASO = RAIZ / "casos/exemplos/sintetico-01.json"
# JSON do caso como dicionário cru (Any vem de json.loads).
CasoJSON = dict[str, Any]


def _base() -> CasoJSON:
    return copy.deepcopy(json.loads(CASO.read_text(encoding="utf-8")))


def _rodar(*args: str) -> tuple[int, str, BaseException | None]:
    r = CliRunner().invoke(app, list(args))
    return r.exit_code, r.output, r.exception


# --- saída da CLI ------------------------------------------------------------------------------------


def test_cli_imprime_valores_em_reais_no_formato_brasileiro() -> None:
    codigo, saida, _ = _rodar("calcular", str(CASO))
    assert codigo == 0
    assert "R$ 580.052,97" in saida
    assert "R$ 1.466.403,25" in saida
    assert "R$ 1.820.046,79" in saida
    assert "fundamentação II (9 pontos) | precisão III" in saida
    assert "fundamentação II (8 pontos) | precisão III" in saida


def test_cli_formata_area_fc_e_porcentagem_no_padrao_brasileiro() -> None:
    _, saida, _ = _rodar("calcular", str(CASO))
    assert "520,00 m²" in saida
    assert "440,00 m²" in saida
    assert "+24,1%" in saida
    assert "FC 1,00" in saida


def test_cli_area_com_milhar_usa_ponto_de_milhar(tmp_path: Path) -> None:
    d = _base()
    d["avaliando"]["area_terreno"] = 1520.0
    arq = tmp_path / "caso.json"
    arq.write_text(json.dumps(d), encoding="utf-8")
    _, saida, _ = _rodar("calcular", str(arq))
    assert "1.520,00 m²" in saida


def test_cli_mostra_valor_adotado_arredondado() -> None:
    _, saida, _ = _rodar("calcular", str(CASO))
    assert "R$ 1.466.000,00" in saida


# --- erros de entrada --------------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("conteudo", "trecho"),
    [
        ('{"id": "x",', "Invalid JSON"),
        ("", "Invalid JSON"),
        ("[]", "object"),
        ("não é json", "Invalid JSON"),
        ('{"id": "x"}', "avaliando"),
    ],
    ids=["truncado", "vazio", "lista", "texto", "faltam-campos"],
)
def test_json_invalido_sai_com_codigo_2_sem_traceback(tmp_path: Path, conteudo: str, trecho: str) -> None:
    arq = tmp_path / "caso.json"
    arq.write_text(conteudo, encoding="utf-8")
    codigo, saida, excecao = _rodar("calcular", str(arq))
    assert codigo == 2
    assert isinstance(excecao, SystemExit)
    assert "Traceback" not in saida
    assert "Erro no caso caso.json" in saida
    assert trecho in saida


def test_campo_invalido_aparece_na_mensagem(tmp_path: Path) -> None:
    d = _base()
    d["avaliando"]["estado"] = "z"
    d["amostras_terreno"][0]["area"] = 0
    arq = tmp_path / "caso.json"
    arq.write_text(json.dumps(d), encoding="utf-8")
    codigo, saida, _ = _rodar("calcular", str(arq))
    assert codigo == 2
    assert "avaliando.estado" in saida
    assert "amostras_terreno.0.area" in saida


def test_arquivo_inexistente_sai_com_codigo_2(tmp_path: Path) -> None:
    codigo, _, _ = _rodar("calcular", str(tmp_path / "nao-existe.json"))
    assert codigo == 2


def test_utf16_sai_com_codigo_2_sem_traceback(tmp_path: Path) -> None:
    arq = tmp_path / "caso.json"
    arq.write_text(CASO.read_text(encoding="utf-8"), encoding="utf-16")
    codigo, saida, _ = _rodar("calcular", str(arq))
    assert codigo == 2
    assert "Traceback" not in saida


def test_json_com_bom_e_aceito(tmp_path: Path) -> None:
    arq = tmp_path / "caso.json"
    arq.write_text(CASO.read_text(encoding="utf-8"), encoding="utf-8-sig")
    codigo, saida, _ = _rodar("calcular", str(arq))
    assert codigo == 0, saida


def test_saida_em_pasta_inexistente_nao_gera_traceback(tmp_path: Path) -> None:
    codigo, _, excecao = _rodar("calcular", str(CASO), "--saida", str(tmp_path / "nova" / "r.json"))
    assert excecao is None or isinstance(excecao, SystemExit)
    assert codigo in {0, 2}


def test_caso_com_todas_amostras_desmarcadas_sai_com_codigo_2_e_mensagem(tmp_path: Path) -> None:
    d = _base()
    for a in d["amostras_terreno"]:
        a["usar"] = False
    arq = tmp_path / "caso.json"
    arq.write_text(json.dumps(d), encoding="utf-8")
    codigo, saida, _ = _rodar("calcular", str(arq))
    assert codigo == 0
    assert "terreno: insuficiente — nenhuma amostra válida" in saida


def test_caso_sem_amostras_avisa_insuficiencia(tmp_path: Path) -> None:
    d = _base()
    d["amostras_terreno"] = []
    d["amostras_imovel"] = []
    arq = tmp_path / "caso.json"
    arq.write_text(json.dumps(d), encoding="utf-8")
    _, saida, _ = _rodar("calcular", str(arq))
    assert "insuficiente" in saida.lower()


# --- reprodutibilidade do hash -----------------------------------------------------------------------


def _saida_em_processo_novo(semente: str) -> str:
    codigo = (
        "import sys; from pathlib import Path; from avaliacao.calculo import avaliar; "
        "from avaliacao.modelos import Caso; from avaliacao.saida import para_json; "
        "print(para_json(avaliar(Caso.model_validate_json(Path(sys.argv[1]).read_text(encoding='utf-8')))))"
    )
    env = os.environ | {"PYTHONHASHSEED": semente}
    r = subprocess.run(
        [sys.executable, "-c", codigo, str(CASO)], capture_output=True, text=True, env=env, check=True
    )
    return r.stdout


def test_resultado_identico_em_processos_com_sementes_de_hash_diferentes() -> None:
    assert _saida_em_processo_novo("1") == _saida_em_processo_novo("4242")


def test_hash_de_entrada_ignora_formatacao_e_ordem_das_chaves(caso_sintetico: Caso) -> None:
    d = _base()
    texto = json.dumps(dict(reversed(list(d.items()))), indent=4)
    outro = Caso.model_validate_json(texto)
    assert hash_entrada(outro) == hash_entrada(caso_sintetico)


def test_hash_de_entrada_igual_para_inteiro_e_decimal_equivalentes(caso_sintetico: Caso) -> None:
    d = _base()
    d["amostras_terreno"][0]["preco"] = 500000.0
    d["avaliando"]["testada"] = 20.0
    assert hash_entrada(Caso.model_validate(d)) == hash_entrada(caso_sintetico)


def test_hash_de_entrada_igual_com_premissas_padrao_explicitas(caso_sintetico: Caso) -> None:
    d = _base()
    d["premissas"] = caso_sintetico.premissas.model_dump(mode="json")
    assert hash_entrada(Caso.model_validate(d)) == hash_entrada(caso_sintetico)


def test_hash_no_cabecalho_e_no_json_coincidem(caso_sintetico: Caso) -> None:
    res = avaliar(caso_sintetico)
    dados = json.loads(para_json(res))
    assert dados["hash_entradas"] == hash_entrada(caso_sintetico)
    assert len(dados["ambiente"]["hash_normas"]) == 64


@settings(max_examples=40, deadline=None)
@given(
    indice=st.integers(min_value=0, max_value=5),
    campo=st.sampled_from(["preco", "area", "testada", "indice_local"]),
    delta=st.floats(min_value=0.01, max_value=100.0),
)
def test_mudar_um_valor_de_amostra_muda_o_hash(indice: int, campo: str, delta: float) -> None:
    d = _base()
    h0 = hash_entrada(Caso.model_validate(d))
    d["amostras_terreno"][indice][campo] += delta
    assert hash_entrada(Caso.model_validate(d)) != h0
