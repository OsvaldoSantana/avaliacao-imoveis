"""Varredura de dados pessoais no repositório (AGENTS.md, regra 3; REV-020).

Duas verificações:
- `padroes`: CPF, CNPJ, e-mail e telefone nos arquivos versionados. Não depende de arquivo local, então
  roda no CI sem ser pulada. Exceções explícitas em `scripts/privacidade-excecoes.txt`.
- `termos`: os termos de `casos/reais/termos-proibidos.txt` (fora do Git) em todo o histórico
  (`git log -p --all`) e nas mensagens de commit. Mostra só o índice do termo, nunca o termo.
"""

from __future__ import annotations

import re
import subprocess
from dataclasses import dataclass
from pathlib import Path

PADROES: dict[str, re.Pattern[str]] = {
    "cpf": re.compile(r"(?<!\d)\d{3}\.\d{3}\.\d{3}-\d{2}(?!\d)"),
    "cnpj": re.compile(r"(?<!\d)\d{2}\.\d{3}\.\d{3}/\d{4}-\d{2}(?!\d)"),
    "email": re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,}"),
    # celular com DDD e hífen, com ou sem parênteses no DDD e com espaço ou hífen depois dele
    "telefone": re.compile(r"(?<![\d.,])\(?\d{2}\)?[\s-]?9\d{4}-\d{4}(?!\d)"),
}


@dataclass(frozen=True)
class Achado:
    onde: str
    tipo: str


def _git(raiz: Path, *args: str) -> str:
    r = subprocess.run(["git", *args], cwd=raiz, capture_output=True, text=True, check=True, encoding="utf-8")
    return r.stdout


def arquivos_versionados(raiz: Path) -> list[str]:
    """Rastreados e novos fora do .gitignore: pega o problema antes do commit."""
    return [f for f in _git(raiz, "ls-files", "--cached", "--others", "--exclude-standard").splitlines() if f]


def ler_excecoes(arquivo: Path) -> list[re.Pattern[str]]:
    if not arquivo.exists():
        return []
    linhas = [ln.strip() for ln in arquivo.read_text(encoding="utf-8").splitlines()]
    return [re.compile(ln) for ln in linhas if ln and not ln.startswith("#")]


def varrer_padroes(raiz: Path, excecoes: list[re.Pattern[str]]) -> list[Achado]:
    achados: list[Achado] = []
    for caminho in arquivos_versionados(raiz):
        try:
            texto = (raiz / caminho).read_text(encoding="utf-8")
        except (UnicodeDecodeError, FileNotFoundError, IsADirectoryError):
            continue
        for tipo, padrao in PADROES.items():
            for m in padrao.finditer(texto):
                trecho = m.group(0)
                if not any(e.search(trecho) for e in excecoes):
                    achados.append(Achado(caminho, tipo))
    return achados


def variantes(termo: str) -> set[str]:
    """520,00 / 520.00 / 520.0 / 520 viram a mesma busca; texto fica em minúsculas."""
    t = termo.strip().lower()
    if not re.fullmatch(r"[\d.,]+", t):
        return {t}
    if "," in t:
        limpo = t.replace(".", "").replace(",", ".")  # 1.234,56
    elif re.fullmatch(r"\d{1,3}(\.\d{3})+", t):
        return {t, t.replace(".", "")}  # ponto seguido de 3 dígitos é separador de milhar, não decimal
    else:
        limpo = t
    try:
        valor = float(limpo)
    except ValueError:
        return {t}
    inteiro, _, dec = f"{valor:.2f}".partition(".")
    saida = {t, f"{inteiro}.{dec}", f"{inteiro},{dec}"}
    if dec == "00":
        saida |= {inteiro, f"{inteiro}.0", f"{inteiro},0"}
    elif dec.endswith("0"):
        saida |= {f"{inteiro}.{dec[0]}", f"{inteiro},{dec[0]}"}
    return saida


def ler_termos(arquivo: Path) -> list[str]:
    linhas = [ln.strip() for ln in arquivo.read_text(encoding="utf-8").splitlines()]
    return [ln for ln in linhas if ln and not ln.startswith("#")]


def varrer_historico(raiz: Path, termos: list[str]) -> list[Achado]:
    """Procura os termos em todos os diffs e mensagens. O achado traz o índice do termo, nunca o texto."""
    historico = _git(raiz, "log", "-p", "--all", "--format=%H%n%B").lower()
    achados: list[Achado] = []
    for i, termo in enumerate(termos, start=1):
        for v in variantes(termo):
            if re.search(rf"(?<![\w]){re.escape(v)}(?![\w])", historico):
                achados.append(Achado("histórico do git", f"termo nº {i}"))
                break
    return achados
