"""Trilha de auditoria: registra o que o motor aplicou, para que outra máquina confira o laudo."""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, field
from typing import Any

from pydantic import BaseModel

from avaliacao import __version__, normas

Detalhe = str | int | float | bool | None | list[Any] | dict[str, Any]


@dataclass(frozen=True)
class Evento:
    codigo: str
    descricao: str
    detalhes: dict[str, Detalhe] = field(default_factory=dict[str, Detalhe])


@dataclass
class Trilha:
    eventos: list[Evento] = field(default_factory=list[Evento])

    def registrar(self, codigo: str, descricao: str, **detalhes: Detalhe) -> None:
        self.eventos.append(Evento(codigo, descricao, dict(detalhes)))

    def codigos(self) -> list[str]:
        return [e.codigo for e in self.eventos]


def hash_entrada(modelo: BaseModel) -> str:
    """SHA-256 do JSON canônico da entrada (chaves ordenadas, sem espaços)."""
    texto = json.dumps(
        modelo.model_dump(mode="json"), sort_keys=True, separators=(",", ":"), ensure_ascii=False
    )
    return hashlib.sha256(texto.encode("utf-8")).hexdigest()


def cabecalho(modelo: BaseModel) -> dict[str, str]:
    return {
        "motor_versao": __version__,
        "norma": normas.nbr().versao,
        "hash_entrada": hash_entrada(modelo),
        "hash_normas": normas.hash_normas(),
    }
