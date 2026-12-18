"""Depreciação física pelo método de Ross-Heidecke."""

from __future__ import annotations

from dataclasses import dataclass

from avaliacao import normas
from avaliacao.modelos import Estado


@dataclass(frozen=True)
class Depreciacao:
    idade_relativa: float
    ross: float
    heidecke: float
    k: float
    fator: float
    idade_limitada: bool = False


def coeficiente_heidecke(estado: Estado) -> float:
    """Depreciação pelo estado de conservação, como fração (ex.: estado c = 0,0252)."""
    return normas.tabelas().heidecke.estados[estado.value].percentual / 100


def ross_heidecke(idade: float, vida_util: float, estado: Estado, valor_residual: float) -> Depreciacao:
    """Fd = 1 − (1 − R)·K, com K = Ross + (1 − Ross)·Heidecke e Ross = ½(x + x²), x = idade / vida útil.

    Idade acima da vida útil é limitada a ela (a construção não deprecia além do valor residual).
    """
    if vida_util <= 0:
        raise ValueError("vida útil deve ser positiva")
    if idade < 0:
        raise ValueError("idade não pode ser negativa")
    limitada = idade > vida_util
    x = min(idade / vida_util, 1.0)
    ross = 0.5 * (x + x**2)
    heid = coeficiente_heidecke(estado)
    k = ross + (1 - ross) * heid
    return Depreciacao(x, ross, heid, k, 1 - (1 - valor_residual) * k, limitada)
