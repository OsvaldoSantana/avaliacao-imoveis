"""Linha de comando: `avaliacao calcular`, `importar`, `memoria`, `conferir` e `esquema`."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Annotated

import typer
from pydantic import ValidationError

from avaliacao.calculo import ResultadoCaso, ResultadoFatores, avaliar
from avaliacao.formato import brl, numero, porcentagem
from avaliacao.importacao import ColunaProibidaError
from avaliacao.importacao import importar as importar_csv
from avaliacao.memoria import gerar as gerar_memoria
from avaliacao.modelos import Caso
from avaliacao.saida import divergencias, hash_resultado, para_dict, trilha_dict
from avaliacao.trilha import ambiente, sha256

# pretty_exceptions_show_locals=False: um traceback nunca despeja o caso do cliente no terminal (S2-10.4)
app = typer.Typer(
    help="Motor de avaliação de imóveis urbanos (ABNT NBR 14653-2).",
    no_args_is_help=True,
    pretty_exceptions_show_locals=False,
)


def _resumo_metodo(nome: str, r: ResultadoFatores) -> list[str]:
    e = r.estimativa
    linhas = [
        f"{nome}: {e.n} amostra(s) no cálculo, {len(r.saneamento.excluidas)} excluída(s) por Chauvenet"
        + (" — INSUFICIENTE" if r.insuficiente else ""),
        f"  unitário {brl(r.unitario)}/m²  x  {numero(r.area_base)} m²  =  {brl(r.valor)}",
        f"  fundamentação {r.fundamentacao.grau or 'sem grau'} ({r.fundamentacao.total} pontos)"
        f" | precisão {r.precisao or 'sem grau'}",
    ]
    linhas += [f"  - {m}" for m in r.fundamentacao.motivos]
    return linhas


def resumo(res: ResultadoCaso) -> str:
    linhas = [f"Entrada {res.hash_entradas[:12]} | resultado {hash_resultado(res)[:12]}"]
    if res.terreno:
        linhas += _resumo_metodo("Terreno (fatores)", res.terreno)
    if res.imovel:
        linhas += _resumo_metodo("Imóvel (comparativo por fatores)", res.imovel)
    if res.evolutivo:
        fc = numero(res.evolutivo.fator_comercializacao)
        linhas.append(f"Evolutivo: {brl(res.evolutivo.valor)} (FC {fc})")
    c = res.conclusao
    if c is not None:
        if c.divergencia_metodos is not None:
            linhas.append(f"Divergência evolutivo x comparativo: {porcentagem(c.divergencia_metodos)}")
        linhas.append(f"VALOR ADOTADO ({c.metodo.value}): {brl(c.valor_adotado)}")
        if c.diferenca_sefaz is not None:
            linhas.append(f"  em relação ao valor da Sefaz: {porcentagem(c.diferenca_sefaz)}")
    avisos = res.trilha.avisos()
    if avisos:
        linhas.append(f"Avisos ({len(avisos)}):")
        linhas += [f"  ! {a.descricao}" for a in avisos]
    return "\n".join(linhas)


def _erro(arquivo: Path, texto: str) -> typer.Exit:
    typer.echo(f"Erro no caso {arquivo.name}:\n{texto}", err=True)
    return typer.Exit(code=2)


def _mensagens(erro: ValidationError) -> str:
    """Campo e motivo, sem repetir o valor de entrada (que pode ser dado de cliente)."""
    linhas: list[str] = []
    for e in erro.errors(include_input=False, include_url=False):
        caminho = ".".join(str(p) for p in e["loc"]) or "(caso)"
        linhas.append(f"  {caminho}: {e['msg']}")
    return "\n".join(linhas)


def carregar(arquivo: Path) -> tuple[Caso, bytes]:
    bruto = arquivo.read_bytes()
    try:
        texto = bruto.decode("utf-8-sig")
    except UnicodeDecodeError as erro:
        raise _erro(arquivo, "o arquivo não está em UTF-8") from erro
    try:
        return Caso.model_validate_json(texto), bruto
    except ValidationError as erro:
        raise _erro(arquivo, _mensagens(erro)) from erro


def _calcular(arquivo: Path) -> tuple[ResultadoCaso, bytes]:
    caso, bruto = carregar(arquivo)
    try:
        return avaliar(caso), bruto
    except ValueError as erro:
        raise _erro(arquivo, str(erro)) from erro


@app.command()
def calcular(
    caso: Annotated[Path, typer.Argument(exists=True, dir_okay=False, help="Arquivo JSON do caso")],
    saida: Annotated[
        Path | None,
        typer.Option("--saida", "-o", help="Pasta onde gravar resultado.json e trilha.json"),
    ] = None,
) -> None:
    """Calcula um caso e mostra o resumo; com --saida, grava resultado e trilha de auditoria."""
    res, bruto = _calcular(caso)
    typer.echo(resumo(res))
    if saida is None:
        return
    if saida.suffix.lower() == ".json":
        saida = saida.with_suffix("")
    try:
        saida.mkdir(parents=True, exist_ok=True)
        dados = para_dict(res)
        dados["hash_arquivo_caso"] = sha256(bruto)
        (saida / "resultado.json").write_text(
            json.dumps(dados, ensure_ascii=False, indent=2, sort_keys=True, allow_nan=False), encoding="utf-8"
        )
        trilha = {
            "ambiente": ambiente(),
            "hash_entradas": res.hash_entradas,
            "hash_resultado": dados["hash_resultado"],
            "eventos": trilha_dict(res),
        }
        (saida / "trilha.json").write_text(
            json.dumps(trilha, ensure_ascii=False, indent=2, sort_keys=True), encoding="utf-8"
        )
    except OSError as erro:
        raise _erro(caso, f"não foi possível gravar em {saida}: {erro.strerror}") from erro
    typer.echo(f"Resultado e trilha gravados em {saida}")


@app.command()
def memoria(
    caso: Annotated[Path, typer.Argument(exists=True, dir_okay=False, help="Arquivo JSON do caso")],
    saida: Annotated[Path, typer.Option("--saida", "-o", help="Pasta onde gravar memoria.xlsx")],
) -> None:
    """Grava a memória de cálculo em Excel, com fórmulas vivas que refazem a conta do motor."""
    res, _ = _calcular(caso)
    modelo, _ = carregar(caso)
    pasta, _mapa = gerar_memoria(modelo, res)
    try:
        saida.mkdir(parents=True, exist_ok=True)
        pasta.save(saida / "memoria.xlsx")
    except OSError as erro:
        raise _erro(caso, f"não foi possível gravar em {saida}: {erro.strerror}") from erro
    destino = saida / "memoria.xlsx"
    typer.echo(f"Memória de cálculo gravada em {destino} (hash do resultado {hash_resultado(res)[:12]})")


@app.command()
def importar(
    captura: Annotated[Path, typer.Argument(exists=True, dir_okay=False, help="CSV de captura de amostras")],
    caso: Annotated[
        Path, typer.Option("--caso", exists=True, dir_okay=False, help="Caso base (JSON) com o avaliando")
    ],
    saida: Annotated[Path, typer.Option("--saida", "-o", help="Arquivo JSON do caso a gravar")],
    sobrescrever: Annotated[
        bool, typer.Option("--sobrescrever", help="Substitui a saída se existir")
    ] = False,
) -> None:
    """Importa as amostras do CSV de captura para o caso, com as regras de qualidade da coleta.

    Saída 0: caso gravado (o relatório lista rejeições e avisos). Saída 1: nada gravado (saída existente ou
    caso resultante inválido). Saída 2: CSV ilegível ou com coluna de contato ou desconhecida.
    """
    if saida.exists() and not sobrescrever:
        typer.echo(f"{saida} já existe; use --sobrescrever para substituir.", err=True)
        raise typer.Exit(code=1)
    base, _ = carregar(caso)
    try:
        texto = captura.read_bytes().decode("utf-8-sig")
    except UnicodeDecodeError as erro:
        typer.echo(f"Erro no CSV {captura.name}: o arquivo não está em UTF-8", err=True)
        raise typer.Exit(code=2) from erro
    try:
        novo, relatorio = importar_csv(texto, base)
    except ColunaProibidaError as erro:
        typer.echo(f"Erro no CSV {captura.name}: {erro}", err=True)
        raise typer.Exit(code=2) from erro
    except ValueError as erro:
        typer.echo(f"Nada gravado: {erro}", err=True)
        raise typer.Exit(code=1) from erro
    typer.echo(relatorio.texto())
    try:
        saida.parent.mkdir(parents=True, exist_ok=True)
        saida.write_text(novo.model_dump_json(indent=2) + "\n", encoding="utf-8")
    except OSError as erro:
        typer.echo(f"Não foi possível gravar {saida}: {erro.strerror}", err=True)
        raise typer.Exit(code=1) from erro
    typer.echo(f"Caso gravado em {saida}")


@app.command()
def conferir(
    caso: Annotated[Path, typer.Argument(exists=True, dir_okay=False, help="Arquivo JSON do caso")],
    resultado: Annotated[Path, typer.Argument(exists=True, dir_okay=False, help="resultado.json a conferir")],
) -> None:
    """Recalcula o caso e confere o resultado gravado campo a campo (e a trilha.json ao lado, se houver).

    Saída 0: confere. Saída 1: não confere. Saída 2: arquivo ilegível ou caso inválido.
    """
    res, _ = _calcular(caso)
    gravado = _ler_json(resultado)
    achados = divergencias(gravado, res)
    trilha_arq = resultado.parent / "trilha.json"
    if trilha_arq.exists():
        trilha = _ler_json(trilha_arq)
        if trilha.get("eventos") != json.loads(json.dumps(trilha_dict(res))):
            achados.append("trilha.json: eventos")
        if trilha.get("hash_resultado") != hash_resultado(res):
            achados.append("trilha.json: hash_resultado")
    if not achados:
        typer.echo(f"Confere: resultado {hash_resultado(res)[:12]} reproduzido campo a campo.")
        return
    typer.echo(f"NÃO confere: {len(achados)} campo(s) diferem do cálculo refeito:")
    for campo in achados:
        typer.echo(f"  - {campo}")
    raise typer.Exit(code=1)


def _ler_json(arquivo: Path) -> dict[str, object]:
    try:
        dados: object = json.loads(arquivo.read_bytes().decode("utf-8-sig"))
    except (UnicodeDecodeError, json.JSONDecodeError) as erro:
        raise _erro(arquivo, "não é um JSON válido em UTF-8") from erro
    if not isinstance(dados, dict) or not ({"hash_resultado", "hash_entradas", "eventos"} & set(dados)):  # pyright: ignore[reportUnknownArgumentType]
        raise _erro(arquivo, "o conteúdo não é um resultado nem uma trilha do motor")
    return dados  # pyright: ignore[reportUnknownVariableType]


@app.command()
def esquema() -> None:
    """Imprime o JSON Schema do arquivo de caso."""
    typer.echo(json.dumps(Caso.model_json_schema(), ensure_ascii=False, indent=2))
