"""Dados de mercado versionados que mudam com o tempo (S2-02): hoje, a série do CUB-GO por competência.

Diferente de `normas/`, que guarda parâmetros da norma, aqui ficam séries publicadas mês a mês. O hash do
arquivo entra na trilha quando o caso usa a série.
"""

from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass
from functools import cache
from importlib import resources

import yaml
from pydantic import BaseModel, ConfigDict, PositiveFloat, field_validator

PADROES = ("B", "N", "A")
COMPETENCIA = re.compile(r"^\d{4}-(0[1-9]|1[0-2])$")


class _SerieYaml(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")

    fonte: str
    conferido: bool
    competencias: dict[str, dict[str, PositiveFloat]]

    @field_validator("competencias")
    @classmethod
    def _chaves(cls, v: dict[str, dict[str, PositiveFloat]]) -> dict[str, dict[str, PositiveFloat]]:
        for comp, valores in v.items():
            if not COMPETENCIA.fullmatch(comp):
                raise ValueError(f"competência {comp} fora do formato AAAA-MM")
            estranhos = sorted(set(valores) - set(PADROES))
            if estranhos:
                raise ValueError(f"competência {comp}: padrão desconhecido {estranhos}")
        return v


@dataclass(frozen=True)
class SerieCUB:
    fonte: str
    conferido: bool
    competencias: dict[str, dict[str, float]]
    hash: str
    """SHA-256 do arquivo da série, byte a byte."""


def carregar_serie(texto: str) -> SerieCUB:
    dados = _SerieYaml.model_validate(yaml.safe_load(texto))
    return SerieCUB(
        fonte=dados.fonte,
        conferido=dados.conferido,
        competencias={k: dict(v) for k, v in dados.competencias.items()},
        hash=hashlib.sha256(texto.encode("utf-8")).hexdigest(),
    )


@cache
def serie_cub() -> SerieCUB:
    """Série empacotada em src/avaliacao/dados/cub_go.yaml. Os testes trocam por uma série sintética."""
    return carregar_serie(resources.files(__package__).joinpath("cub_go.yaml").read_text(encoding="utf-8"))
