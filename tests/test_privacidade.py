"""Nenhum dado pessoal nos arquivos versionados nem no histórico (AGENTS.md, regra 3; S1-10.4, S2-10.1)."""

import subprocess
from pathlib import Path

import pytest

from avaliacao.privacidade import (
    ler_excecoes,
    ler_termos,
    variantes,
    varrer_historico,
    varrer_padroes,
)

from .conftest import RAIZ

TERMOS = RAIZ / "casos/reais/termos-proibidos.txt"
EXCECOES = RAIZ / "scripts/privacidade-excecoes.txt"


def test_repositorio_sem_cpf_cnpj_email_ou_telefone() -> None:
    """Roda no CI, sem depender de arquivo local: nunca é pulado."""
    assert varrer_padroes(RAIZ, ler_excecoes(EXCECOES)) == []


def test_termos_de_clientes_fora_dos_arquivos_versionados() -> None:
    if not TERMOS.exists():
        pytest.skip("casos/reais/termos-proibidos.txt ausente nesta máquina")
    termos = [v for t in ler_termos(TERMOS) for v in variantes(t)]
    achados: list[str] = []
    saida = subprocess.run(["git", "ls-files"], cwd=RAIZ, capture_output=True, text=True, check=True).stdout
    for caminho in saida.splitlines():
        try:
            texto = (RAIZ / caminho).read_text(encoding="utf-8").lower()
        except (UnicodeDecodeError, FileNotFoundError):
            continue
        achados += [f"{caminho}: termo nº {i + 1}" for i, t in enumerate(termos) if t in texto]
    assert achados == []


def test_variantes_normalizam_numeros() -> None:
    assert {"777,00", "777.00", "777.0", "777"} <= variantes("777,00")
    assert {"321,45", "321.45"} <= variantes("321.45")
    assert variantes("12.345") == {"12.345", "12345"}
    assert variantes("Nome Qualquer") == {"nome qualquer"}


def _repo(tmp: Path) -> Path:
    def git(*args: str) -> None:
        subprocess.run(["git", *args], cwd=tmp, check=True, capture_output=True)

    git("init", "-q", "-b", "main")
    git("config", "user.email", "teste@example.com")
    git("config", "user.name", "Teste")
    (tmp / "a.txt").write_text("area 777.0 m2\n", encoding="utf-8")
    git("add", ".")
    git("commit", "-q", "-m", "primeiro")
    (tmp / "a.txt").write_text("limpo\n", encoding="utf-8")
    git("commit", "-q", "-am", "remove; contato fulano")
    return tmp


def test_historico_acha_termo_apagado_e_mensagem_mostrando_so_o_indice(tmp_path: Path) -> None:
    repo = _repo(tmp_path)
    achados = varrer_historico(repo, ["outro termo", "777,00", "Fulano"])
    assert [a.tipo for a in achados] == ["termo nº 2", "termo nº 3"]
    assert all("777" not in a.tipo and "fulano" not in a.tipo.lower() for a in achados)


def test_padroes_acham_dados_e_respeitam_excecoes(tmp_path: Path) -> None:
    repo = _repo(tmp_path)
    # montado por partes para que este arquivo de teste não contenha os padrões que ele mesmo procura
    cpf = "987.654" + ".321-00"
    cnpj = "12.345" + ".678/0001-90"
    email = "x" + "@" + "empresa.com.br"
    fone = "(62) 9" + "8888-7777"
    exemplo = "y" + "@" + "example.com"
    (repo / "b.txt").write_text(f"cpf {cpf} cnpj {cnpj} {email} {fone} {exemplo}\n", encoding="utf-8")
    subprocess.run(["git", "add", "b.txt"], cwd=repo, check=True)
    excecoes = ler_excecoes(EXCECOES)
    tipos = sorted(a.tipo for a in varrer_padroes(repo, excecoes))
    assert tipos == ["cnpj", "cpf", "email", "telefone"]
