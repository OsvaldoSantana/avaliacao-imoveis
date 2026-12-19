"""Números no formato brasileiro, para a CLI e para os textos da trilha que vão ao laudo."""

from __future__ import annotations


def numero(v: float, casas: int = 2) -> str:
    """1234.5 → '1.234,50'."""
    return f"{v:,.{casas}f}".replace(",", "_").replace(".", ",").replace("_", ".")


def brl(v: float) -> str:
    return f"R$ {numero(v)}"


def porcentagem(v: float, casas: int = 1, sinal: bool = True) -> str:
    """0.241 → '+24,1%'."""
    prefixo = "+" if sinal and v > 0 else ""
    return f"{prefixo}{numero(v * 100, casas)}%"
