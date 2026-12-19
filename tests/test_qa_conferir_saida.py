"""QA de fechamento do sprint 1 — comando `conferir` e opção `--saida` (S1-09, S1-10).

Testes marcados xfail(strict=True) expõem defeitos registrados em docs/qa/2026-12-19-sprint-01-fechamento.md.
"""

import copy
import json
from pathlib import Path
from typing import Any

import pytest
from typer.testing import CliRunner

from avaliacao.cli import app
from avaliacao.trilha import json_canonico, sha256

from .conftest import RAIZ

CASO = RAIZ / "casos/exemplos/sintetico-01.json"
# JSON cru (Any vem de json.loads).
Dados = dict[str, Any]


def _rodar(*args: str) -> tuple[int, str, BaseException | None]:
    r = CliRunner().invoke(app, list(args))
    return r.exit_code, r.output, r.exception


def _base() -> Dados:
    return copy.deepcopy(json.loads(CASO.read_text(encoding="utf-8")))


def _gravar_caso(pasta: Path, nome: str, d: Dados) -> Path:
    arq = pasta / nome
    arq.write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")
    return arq


@pytest.fixture
def resultado(tmp_path: Path) -> Path:
    codigo, saida, _ = _rodar("calcular", str(CASO), "--saida", str(tmp_path / "saida"))
    assert codigo == 0, saida
    return tmp_path / "saida" / "resultado.json"


def _ler(arq: Path) -> Dados:
    return json.loads(arq.read_text(encoding="utf-8"))


def _escrever(arq: Path, d: object) -> None:
    arq.write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")


# --- conferir: o que já funciona ---------------------------------------------------------------------


def test_conferir_reproduz_o_proprio_resultado(resultado: Path) -> None:
    codigo, saida, _ = _rodar("conferir", str(CASO), str(resultado))
    assert codigo == 0
    assert "Confere" in saida


def test_conferir_aceita_o_mesmo_caso_reformatado(tmp_path: Path, resultado: Path) -> None:
    d = _base()
    arq = tmp_path / "reformatado.json"
    arq.write_text(json.dumps(dict(reversed(list(d.items()))), indent=8), encoding="utf-8")
    codigo, _, _ = _rodar("conferir", str(arq), str(resultado))
    assert codigo == 0


@pytest.mark.parametrize(
    ("caminho", "valor"),
    [
        (("amostras_terreno", 0, "preco"), 500001),
        (("id",), "outro-caso"),
        (("avaliando", "estado"), "d"),
        (("pontuacao_imovel", "identificacao_dados"), 3),
    ],
    ids=["preco", "id", "estado", "pontuacao"],
)
def test_conferir_falha_com_resultado_de_outro_caso(
    tmp_path: Path, resultado: Path, caminho: tuple[str | int, ...], valor: object
) -> None:
    d = _base()
    alvo: Any = d
    for chave in caminho[:-1]:
        alvo = alvo[chave]
    alvo[caminho[-1]] = valor
    codigo, saida, excecao = _rodar("conferir", str(_gravar_caso(tmp_path, "outro.json", d)), str(resultado))
    assert codigo == 1
    assert "NÃO confere" in saida
    assert excecao is None or isinstance(excecao, SystemExit)


def test_conferir_falha_com_hash_adulterado(resultado: Path) -> None:
    d = _ler(resultado)
    d["hash_resultado"] = "0" * 64
    _escrever(resultado, d)
    codigo, saida, _ = _rodar("conferir", str(CASO), str(resultado))
    assert codigo == 1
    assert "NÃO confere" in saida


def test_conferir_falha_sem_hash_gravado(resultado: Path) -> None:
    d = _ler(resultado)
    del d["hash_resultado"]
    _escrever(resultado, d)
    codigo, _, _ = _rodar("conferir", str(CASO), str(resultado))
    assert codigo == 1


def test_hash_gravado_e_recalculavel_a_partir_do_conteudo_gravado(resultado: Path) -> None:
    """Base da correção de QA-013: o hash cobre o conteúdo gravado, menos ambiente e hash do arquivo."""
    d = _ler(resultado)
    gravado = d.pop("hash_resultado")
    d.pop("ambiente")
    d.pop("hash_arquivo_caso")
    assert sha256(json_canonico(d)) == gravado


# --- conferir: defeitos ------------------------------------------------------------------------------


def _adulterar(d: Dados, alvo: str) -> None:
    if alvo == "valor-adotado":
        d["conclusao"]["valor_adotado"] = 999_000.0
    elif alvo == "grau":
        d["imovel"]["precisao"] = "I"
    elif alvo == "amostra":
        d["terreno"]["amostras"][0]["unitario_homogeneizado"] = 1.0
    else:
        d["trilha"].pop()


@pytest.mark.xfail(strict=True, reason="QA-013")
@pytest.mark.parametrize("alvo", ["valor-adotado", "grau", "amostra", "trilha"])
def test_conferir_falha_com_conteudo_adulterado_e_hash_mantido(resultado: Path, alvo: str) -> None:
    d = _ler(resultado)
    _adulterar(d, alvo)
    _escrever(resultado, d)
    codigo, saida, _ = _rodar("conferir", str(CASO), str(resultado))
    assert codigo != 0, saida
    assert "NÃO confere" in saida


@pytest.mark.xfail(strict=True, reason="QA-014")
@pytest.mark.parametrize(
    "conteudo",
    [b"[1, 2]", b'{"hash_resultado": ', b"", '{"x": "ção"}'.encode("latin-1"), b"\xef\xbb\xbf{}"],
    ids=["lista", "truncado", "vazio", "latin1", "bom"],
)
def test_conferir_com_resultado_malformado_sai_com_codigo_2_sem_traceback(
    tmp_path: Path, conteudo: bytes
) -> None:
    arq = tmp_path / "resultado.json"
    arq.write_bytes(conteudo)
    codigo, saida, excecao = _rodar("conferir", str(CASO), str(arq))
    assert excecao is None or isinstance(excecao, SystemExit), repr(excecao)
    assert codigo == 2
    assert "Traceback" not in saida


# --- --saida -----------------------------------------------------------------------------------------


@pytest.mark.parametrize("nome", ["res.json", "RES.JSON", "res"])
def test_saida_com_ou_sem_extensao_json_grava_pasta_com_os_dois_arquivos(tmp_path: Path, nome: str) -> None:
    codigo, saida, _ = _rodar("calcular", str(CASO), "--saida", str(tmp_path / "x" / nome))
    assert codigo == 0, saida
    pasta = tmp_path / "x" / Path(nome).stem
    assert (pasta / "resultado.json").is_file()
    assert (pasta / "trilha.json").is_file()
    assert str(pasta) in saida


def test_saida_sobre_arquivo_existente_sai_com_codigo_2(tmp_path: Path) -> None:
    arq = tmp_path / "ocupado"
    arq.write_text("x", encoding="utf-8")
    codigo, saida, excecao = _rodar("calcular", str(CASO), "--saida", str(arq))
    assert codigo == 2
    assert isinstance(excecao, SystemExit)
    assert "não foi possível gravar" in saida


def test_duas_execucoes_gravam_arquivos_identicos(tmp_path: Path) -> None:
    for pasta in ("a", "b"):
        assert _rodar("calcular", str(CASO), "--saida", str(tmp_path / pasta))[0] == 0
    for nome in ("resultado.json", "trilha.json"):
        assert (tmp_path / "a" / nome).read_bytes() == (tmp_path / "b" / nome).read_bytes()


def test_trilha_gravada_aponta_o_mesmo_hash_do_resultado(resultado: Path) -> None:
    trilha = _ler(resultado.parent / "trilha.json")
    assert trilha["hash_resultado"] == _ler(resultado)["hash_resultado"]
    assert trilha["eventos"] == _ler(resultado)["trilha"]


@pytest.mark.xfail(strict=True, reason="QA-023")
def test_trilha_gravada_tem_as_chaves_do_criterio_s1_09_1(resultado: Path) -> None:
    trilha = _ler(resultado.parent / "trilha.json")
    planos: Dados = {**trilha, **trilha.get("ambiente", {})}
    assert {"versao_motor", "hash_entradas", "hash_normas", "hash_resultado"} <= set(planos)
    regras = [e for e in trilha["eventos"] if e["tipo"] == "regra"]
    sem_fonte = [e["codigo"] for e in regras if not e.get("fonte")]
    assert sem_fonte == []
