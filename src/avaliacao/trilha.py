"""Trilha de auditoria: registra o que o motor aplicou, para que outra máquina reproduza e confira o laudo.

Eventos de dois tipos: `regra` (o que foi aplicado, com a fonte normativa) e `aviso` (decisão, dado ausente ou
situação que o laudo precisa declarar ou o avaliador precisa revisar).
"""

from __future__ import annotations

import hashlib
import json
import platform
import subprocess
from dataclasses import dataclass, field
from importlib import metadata
from pathlib import Path
from typing import Literal

from pydantic import BaseModel

from avaliacao import __version__, normas

# Valor de um detalhe de evento: qualquer coisa que vire JSON. `object` em vez de Any para manter o pyright
# estrito: quem lê a trilha trata o conteúdo como dado opaco.
Detalhe = object
Tipo = Literal["regra", "aviso"]


@dataclass(frozen=True)
class Evento:
    tipo: Tipo
    codigo: str
    descricao: str
    fonte: str | None = None
    detalhes: dict[str, Detalhe] = field(default_factory=dict[str, Detalhe])


@dataclass
class Trilha:
    eventos: list[Evento] = field(default_factory=list[Evento])

    def regra(self, codigo: str, descricao: str, fonte: str | None = None, **detalhes: Detalhe) -> None:
        self.eventos.append(
            Evento("regra", codigo, descricao, fonte or normas.fonte("regra_do_projeto"), dict(detalhes))
        )

    def aviso(self, codigo: str, descricao: str, fonte: str | None = None, **detalhes: Detalhe) -> None:
        """Avisos com o mesmo código e texto entram uma vez só (QA-018)."""
        if any(e.tipo == "aviso" and e.codigo == codigo and e.descricao == descricao for e in self.eventos):
            return
        # sem fonte específica, o aviso é uma regra do projeto (ADR 0004): nenhum evento sai sem fonte
        self.eventos.append(
            Evento("aviso", codigo, descricao, fonte or normas.fonte("regra_do_projeto"), dict(detalhes))
        )

    def codigos(self) -> list[str]:
        return [e.codigo for e in self.eventos]

    def avisos(self) -> list[Evento]:
        return [e for e in self.eventos if e.tipo == "aviso"]


def json_canonico(dados: object) -> str:
    return json.dumps(dados, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def sha256(texto: str | bytes) -> str:
    return hashlib.sha256(texto.encode("utf-8") if isinstance(texto, str) else texto).hexdigest()


def hash_entradas(modelo: BaseModel, presumidos: tuple[str, ...] = ()) -> str:
    """SHA-256 do caso validado em JSON canônico (chaves ordenadas, sem espaços, padrões preenchidos).

    `presumidos` lista os campos omitidos cujo padrão o motor presume e avisa: entram no hash porque o
    resultado muda (QA-015). Fora deles, escrever um padrão ou omiti-lo dá o mesmo hash.
    """
    dados = modelo.model_dump(mode="json")
    if presumidos:
        dados = {**dados, "_presumidos": sorted(presumidos)}
    return sha256(json_canonico(dados))


def _commit_git() -> str | None:
    raiz = Path(__file__).resolve().parents[2]
    if not (raiz / ".git").exists():
        return None
    try:
        r = subprocess.run(
            ["git", "-C", str(raiz), "describe", "--always", "--dirty", "--abbrev=12"],
            capture_output=True,
            text=True,
            timeout=5,
            check=False,
        )
    except OSError:
        return None
    return r.stdout.strip() or None


def _versao(pacote: str) -> str | None:
    try:
        return metadata.version(pacote)
    except metadata.PackageNotFoundError:
        return None


def ambiente() -> dict[str, str | None]:
    """O que muda o resultado além da entrada: código do motor, normas e bibliotecas numéricas."""
    return {
        "versao_motor": __version__,
        "commit_motor": _commit_git(),
        "norma": normas.nbr().versao,
        "hash_normas": normas.hash_normas(),
        "python": platform.python_version(),
        "scipy": _versao("scipy"),
        "pydantic": _versao("pydantic"),
    }
