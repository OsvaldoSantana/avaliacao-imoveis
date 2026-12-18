"""Método evolutivo: VI = (VT + CB) × FC (NBR 14653-2:2011)."""

from __future__ import annotations

from dataclasses import dataclass

from avaliacao.depreciacao import Depreciacao, ross_heidecke
from avaliacao.modelos import CUB, Benfeitoria, Premissas


@dataclass(frozen=True)
class CustoBenfeitoria:
    descricao: str
    area_equivalente: float
    cub: float
    custo_novo: float
    depreciacao: Depreciacao
    custo_depreciado: float


@dataclass(frozen=True)
class ResultadoEvolutivo:
    valor_terreno: float
    benfeitorias: tuple[CustoBenfeitoria, ...]
    outras_benfeitorias: float
    custo_benfeitorias: float
    fator_comercializacao: float
    valor: float


def custo_benfeitoria(b: Benfeitoria, cub: CUB, p: Premissas) -> CustoBenfeitoria:
    try:
        unitario = cub.valores[b.padrao]
    except KeyError as erro:
        raise ValueError(f"CUB sem valor para o padrão {b.padrao.value} ({b.descricao})") from erro
    area_eq = b.area * b.coef_equivalencia
    novo = area_eq * unitario * (1 + p.bdi)
    vida = b.vida_util_anos if b.vida_util_anos is not None else p.vida_util_anos
    dep = ross_heidecke(b.idade_aparente, vida, b.estado, p.valor_residual)
    return CustoBenfeitoria(b.descricao, area_eq, unitario, novo, dep, novo * dep.fator)


def evolutivo(
    valor_terreno: float,
    benfeitorias: list[Benfeitoria],
    cub: CUB,
    p: Premissas,
    *,
    outras: float = 0.0,
    fator_comercializacao: float = 1.0,
) -> ResultadoEvolutivo:
    itens = tuple(custo_benfeitoria(b, cub, p) for b in benfeitorias)
    cb = sum(i.custo_depreciado for i in itens) + outras
    return ResultadoEvolutivo(
        valor_terreno, itens, outras, cb, fator_comercializacao, (valor_terreno + cb) * fator_comercializacao
    )
