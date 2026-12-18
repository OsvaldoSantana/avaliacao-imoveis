"""Linha de comando: `avaliacao calcular caso.json`."""

from __future__ import annotations

from pathlib import Path
from typing import Annotated

import typer
from pydantic import ValidationError

from avaliacao.calculo import ResultadoCaso, ResultadoFatores, avaliar
from avaliacao.modelos import Caso
from avaliacao.saida import para_json

app = typer.Typer(help="Motor de avaliação de imóveis urbanos (ABNT NBR 14653-2).", no_args_is_help=True)


@app.callback()
def _principal() -> None:
    """Agrupa os comandos (mantém `avaliacao calcular` mesmo com um comando só)."""


def _brl(v: float) -> str:
    texto = f"{v:,.2f}".replace(",", "_").replace(".", ",").replace("_", ".")
    return f"R$ {texto}"


def _resumo_metodo(nome: str, r: ResultadoFatores) -> list[str]:
    e = r.estimativa
    linhas = [
        f"{nome}: {e.n} amostra(s) no cálculo, {len(r.saneamento.excluidas)} excluída(s) por Chauvenet",
        f"  unitário {_brl(r.unitario)}/m²  x  {r.area_base:,.2f} m²  =  {_brl(r.valor)}",
        f"  fundamentação {r.fundamentacao.grau or 'sem grau'} ({r.fundamentacao.total} pontos)"
        f" | precisão {r.precisao or 'sem grau'}",
    ]
    linhas += [f"  - {m}" for m in r.fundamentacao.motivos]
    return linhas


def resumo(res: ResultadoCaso) -> str:
    linhas = [f"Motor {res.cabecalho['motor_versao']} | entrada {res.cabecalho['hash_entrada'][:12]}"]
    if res.terreno:
        linhas += _resumo_metodo("Terreno (fatores)", res.terreno)
    if res.imovel:
        linhas += _resumo_metodo("Imóvel (comparativo por fatores)", res.imovel)
    if res.evolutivo:
        linhas.append(
            f"Evolutivo: {_brl(res.evolutivo.valor)} (FC {res.evolutivo.fator_comercializacao:.3f})"
        )
    if res.divergencia_metodos is not None:
        linhas.append(f"Divergência evolutivo x comparativo: {res.divergencia_metodos:+.1%}")
    return "\n".join(linhas)


@app.command()
def calcular(
    caso: Annotated[Path, typer.Argument(exists=True, dir_okay=False, help="Arquivo JSON do caso")],
    saida: Annotated[
        Path | None, typer.Option("--saida", "-o", help="Grava o resultado completo em JSON")
    ] = None,
) -> None:
    """Calcula um caso e mostra o resumo; com --saida, grava resultado e trilha de auditoria."""
    try:
        modelo = Caso.model_validate_json(caso.read_text(encoding="utf-8"))
        res = avaliar(modelo)
    except (ValidationError, ValueError) as erro:
        typer.echo(f"Erro no caso {caso.name}:\n{erro}", err=True)
        raise typer.Exit(code=2) from erro
    typer.echo(resumo(res))
    if saida is not None:
        saida.write_text(para_json(res), encoding="utf-8")
        typer.echo(f"Resultado gravado em {saida}")
