"""Importação do CSV de captura de amostras para o caso (S2-03; formato em docs/coleta/formato-captura.md).

Função pura: recebe o texto do CSV e o caso base, devolve o caso com as amostras e o relatório. Leitura e
gravação de arquivos ficam em `cli.py`.

Regras de qualidade:
- linha com coluna obrigatória vazia, número inválido, preço ou área ≤ 0 é rejeitada (número da linha e
  coluna);
- duplicata (mesma URL de fonte, ou mesmo endereço, preço e área) e unitário fora da faixa de plausibilidade
  em relação à mediana do tipo entram com `usar = false` e aviso, até o avaliador marcar `confirmada = S`;
- o importador nunca liga uma amostra que o CSV marcou `usar = N`;
- o relatório nunca ecoa o conteúdo das células, só o número da linha, o id e o nome da coluna.
"""

from __future__ import annotations

import csv
import io
import math
import re
import statistics
import unicodedata
from dataclasses import dataclass, field
from datetime import date
from typing import Literal, cast

from pydantic import ValidationError

from avaliacao import normas
from avaliacao.modelos import (
    AmostraImovel,
    AmostraTerreno,
    Caso,
    Estado,
    Natureza,
    Padrao,
    Topografia,
)

COLUNAS = (
    "id",
    "tipo",
    "fonte",
    "data_coleta",
    "print",
    "endereco",
    "lat",
    "lon",
    "natureza",
    "preco",
    "area_terreno",
    "area_construida",
    "testada",
    "padrao",
    "idade_aparente",
    "estado",
    "esquina",
    "topografia",
    "indice_local",
    "usar",
    "confirmada",
)
OBRIGATORIAS = ("id", "tipo", "fonte", "data_coleta", "print", "endereco", "natureza", "preco", "usar")
AREA_DO_TIPO = {"terreno": "area_terreno", "casa": "area_construida"}
SO_DO_TIPO = {
    "terreno": ("testada", "topografia"),
    "casa": ("padrao", "idade_aparente", "estado"),
}
CONTATO = frozenset({"nome", "telefone", "email", "e-mail", "anunciante", "contato", "celular", "whatsapp"})

Tipo = Literal["terreno", "casa"]


class ColunaProibidaError(ValueError):
    """Cabeçalho com coluna de contato ou desconhecida: nada é importado (LGPD, AGENTS.md regra 3)."""


@dataclass(frozen=True)
class Ocorrencia:
    linha: int
    codigo: str
    descricao: str
    id: str | None = None
    coluna: str | None = None


@dataclass
class Relatorio:
    lidas: int = 0
    importadas: int = 0
    desativadas: int = 0
    rejeitadas: int = 0
    substituidas_do_base: int = 0
    rejeicoes: list[Ocorrencia] = field(default_factory=list[Ocorrencia])
    avisos: list[Ocorrencia] = field(default_factory=list[Ocorrencia])

    def texto(self) -> str:
        linhas = [
            f"Linhas lidas: {self.lidas}",
            f"Importadas: {self.importadas}",
            f"Com usar = false: {self.desativadas}",
            f"Rejeitadas: {self.rejeitadas}",
        ]
        if self.substituidas_do_base:
            linhas.append(f"Amostras do caso base substituídas: {self.substituidas_do_base}")
        linhas += [f"  x linha {o.linha}: {o.descricao}" for o in self.rejeicoes]
        linhas += [f"  ! linha {o.linha}: {o.descricao}" for o in self.avisos]
        return "\n".join(linhas)


@dataclass
class _Linha:
    numero: int
    tipo: Tipo
    dados: dict[str, object]
    confirmada: bool
    unitario: float
    chave_url: str | None
    chave_endereco: tuple[str, float, float]
    avisos_qualidade: list[str] = field(default_factory=list[str])


class _LinhaRejeitadaError(ValueError):
    def __init__(self, coluna: str, motivo: str) -> None:
        super().__init__(motivo)
        self.coluna = coluna
        self.motivo = motivo


def _normalizar_cabecalho(nome: str) -> str:
    return nome.strip().lower()


_NUMERO = re.compile(r"-?(\d+|\d{1,3}(\.\d{3})+|\d{1,3}( \d{3})+)(,\d+)?", re.ASCII)


def _numero(texto: str, coluna: str) -> float:
    """Número no formato brasileiro: vírgula decimal; ponto só como separador de milhar (1.500.000,50).

    Espaço como milhar (500 000) também vale. Qualquer outra grafia (450.5, 1e3, 1_000, dígitos de largura
    total) é recusada (QA-033): a mesma escrita não pode mudar de escala conforme as casas depois do ponto.
    """
    t = texto.strip()
    if not _NUMERO.fullmatch(t):
        raise _LinhaRejeitadaError(coluna, f"coluna {coluna}: número inválido (use 1.500.000,50)")
    valor = float(t.replace(".", "").replace(" ", "").replace(",", "."))
    if not math.isfinite(valor):
        raise _LinhaRejeitadaError(coluna, f"coluna {coluna}: número inválido")
    return valor


def _positivo(texto: str, coluna: str) -> float:
    valor = _numero(texto, coluna)
    if valor <= 0:
        raise _LinhaRejeitadaError(coluna, f"coluna {coluna}: precisa ser maior que zero")
    return valor


def _sim_nao(texto: str, coluna: str) -> bool:
    t = texto.strip().upper()
    if t in {"S", "SIM"}:
        return True
    if t in {"N", "NAO", "NÃO"}:
        return False
    raise _LinhaRejeitadaError(coluna, f"coluna {coluna}: use S ou N")


def _opcao[E: (Natureza, Padrao, Estado, Topografia)](texto: str, coluna: str, enum: type[E]) -> E:
    t = texto.strip()
    for membro in enum:
        if t.lower() == str(membro.value).lower():
            return membro
    raise _LinhaRejeitadaError(coluna, f"coluna {coluna}: valor fora da lista do formato")


def _data(texto: str, coluna: str) -> date:
    try:
        return date.fromisoformat(texto.strip())
    except ValueError:
        raise _LinhaRejeitadaError(coluna, f"coluna {coluna}: data inválida (use AAAA-MM-DD)") from None


def _sem_acento(texto: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFKD", texto) if not unicodedata.combining(c))


def _chave_endereco(endereco: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", _sem_acento(endereco).lower()).strip()


def _cabecalho(campos: list[str]) -> list[str]:
    nomes = [_normalizar_cabecalho(c) for c in campos]
    while nomes and nomes[-1] == "":
        nomes.pop()  # QA-034: o Excel exporta ';' no fim de cada linha
    if len(nomes) == 1 and ("," in nomes[0] or "\t" in nomes[0]):
        raise ColunaProibidaError(
            "o separador de colunas do CSV é ';' (ponto e vírgula), não vírgula nem tabulação"
        )
    if not set(OBRIGATORIAS) & set(nomes):
        # REV-036: sem nenhuma coluna conhecida, a primeira linha é de dados; não repetir o conteúdo dela
        raise ColunaProibidaError(
            "cabeçalho ausente ou irreconhecível: a primeira linha precisa ter os nomes das colunas "
            "(id;tipo;fonte;…), como em casos/exemplos/captura-modelo.csv"
        )
    contato = [n for n in nomes if n in CONTATO]
    if contato:
        raise ColunaProibidaError(
            f"coluna de contato no CSV: {', '.join(contato)}. Remova a coluna: contato de anunciante "
            "fica no sistema de origem, fora do caso (LGPD)"
        )
    desconhecidas = [n for n in nomes if n not in COLUNAS]
    if desconhecidas:
        raise ColunaProibidaError(
            f"coluna desconhecida no CSV: {', '.join(desconhecidas)}. Colunas aceitas estão em "
            "docs/coleta/formato-captura.md"
        )
    repetidas = sorted({n for n in nomes if nomes.count(n) > 1})
    if repetidas:
        raise ColunaProibidaError(f"coluna repetida no CSV: {', '.join(repetidas)}")
    return nomes


def _ler_linha(numero: int, celulas: dict[str, str]) -> _Linha:  # noqa: PLR0912 - uma regra por coluna
    def valor(coluna: str) -> str:
        return (celulas.get(coluna) or "").strip()

    for coluna in OBRIGATORIAS:
        if not valor(coluna):
            raise _LinhaRejeitadaError(coluna, f"coluna obrigatória {coluna} vazia ou ausente")
    t = valor("tipo").lower()
    if t not in AREA_DO_TIPO:
        raise _LinhaRejeitadaError("tipo", "coluna tipo: use terreno ou casa")
    tipo: Tipo = "terreno" if t == "terreno" else "casa"
    coluna_area = AREA_DO_TIPO[tipo]
    if not valor(coluna_area):
        raise _LinhaRejeitadaError(
            coluna_area, f"coluna obrigatória {coluna_area} vazia ou ausente (tipo {tipo})"
        )

    preco = _positivo(valor("preco"), "preco")
    area = _positivo(valor(coluna_area), coluna_area)
    d: dict[str, object] = {
        "id": valor("id"),
        "fonte": valor("fonte"),
        "natureza": _opcao(valor("natureza"), "natureza", Natureza),
        "preco": preco,
        "data_coleta": _data(valor("data_coleta"), "data_coleta"),
        "evidencia": valor("print"),
        "endereco": valor("endereco"),
        "usar": _sim_nao(valor("usar"), "usar"),
    }
    if tipo == "terreno":
        d["area"] = area
    else:
        d["area_construida"] = area
        if valor("area_terreno"):
            d["area_terreno"] = _positivo(valor("area_terreno"), "area_terreno")
    for coluna in ("lat", "lon"):
        if valor(coluna):
            d[coluna] = _numero(valor(coluna), coluna)
    for coluna in ("testada", "indice_local"):
        if valor(coluna) and (coluna == "indice_local" or tipo == "terreno"):
            d[coluna] = _positivo(valor(coluna), coluna)
    if valor("idade_aparente") and tipo == "casa":
        idade = _numero(valor("idade_aparente"), "idade_aparente")
        if idade < 0:
            raise _LinhaRejeitadaError("idade_aparente", "coluna idade_aparente: não pode ser negativa")
        d["idade_aparente"] = idade
    if valor("padrao") and tipo == "casa":
        d["padrao"] = _opcao(valor("padrao"), "padrao", Padrao)
    if valor("estado") and tipo == "casa":
        d["estado"] = _opcao(valor("estado"), "estado", Estado)
    if valor("topografia") and tipo == "terreno":
        d["topografia"] = _opcao(valor("topografia"), "topografia", Topografia)
    if valor("esquina"):
        d["esquina"] = _sim_nao(valor("esquina"), "esquina")
    confirmada = _sim_nao(valor("confirmada"), "confirmada") if valor("confirmada") else False

    fonte = valor("fonte")
    url = fonte.lower().rstrip("/") if fonte.lower().startswith(("http://", "https://")) else None
    return _Linha(
        numero=numero,
        tipo=tipo,
        dados=d,
        confirmada=confirmada,
        unitario=preco / area,
        chave_url=url,
        chave_endereco=(_chave_endereco(valor("endereco")), preco, area),
    )


def _colunas_ignoradas(celulas: dict[str, str], tipo: Tipo) -> list[str]:
    outro: Tipo = "casa" if tipo == "terreno" else "terreno"
    return [c for c in SO_DO_TIPO[outro] if (celulas.get(c) or "").strip()]


def _marcar_duplicatas(linhas: list[_Linha], rel: Relatorio) -> None:
    urls: dict[str, int] = {}
    enderecos: dict[tuple[str, float, float], int] = {}
    for ln in linhas:
        pela_url = urls.setdefault(ln.chave_url, ln.numero) if ln.chave_url is not None else ln.numero
        pelo_endereco = enderecos.setdefault(ln.chave_endereco, ln.numero)
        primeira = pela_url if pela_url != ln.numero else pelo_endereco
        if primeira != ln.numero:
            ln.avisos_qualidade.append("AMOSTRA_DUPLICADA")
            rel.avisos.append(
                Ocorrencia(
                    ln.numero,
                    "AMOSTRA_DUPLICADA",
                    f"amostra {ln.dados['id']} repete a da linha {primeira} (mesma URL, ou mesmo endereço, "
                    "preço e área)",
                    id=str(ln.dados["id"]),
                )
            )


def _marcar_implausiveis(linhas: list[_Linha], rel: Relatorio) -> None:
    regra = normas.premissas_padrao().importacao
    for tipo in ("terreno", "casa"):
        do_tipo = [ln for ln in linhas if ln.tipo == tipo and "AMOSTRA_DUPLICADA" not in ln.avisos_qualidade]
        if not do_tipo:
            continue
        if len(do_tipo) < regra.amostras_para_mediana:
            rel.avisos.append(
                Ocorrencia(
                    do_tipo[0].numero,
                    "PLAUSIBILIDADE_NAO_VERIFICADA",
                    f"{tipo}: {len(do_tipo)} amostra(s), menos que {regra.amostras_para_mediana}; faixa em "
                    "relação à mediana não verificada",
                )
            )
            continue
        mediana = statistics.median(ln.unitario for ln in do_tipo)
        for ln in do_tipo:
            razao = ln.unitario / mediana
            if regra.razao_minima_mediana <= razao <= regra.razao_maxima_mediana:
                continue
            ln.avisos_qualidade.append("UNITARIO_IMPLAUSIVEL")
            lado = "abaixo" if razao < regra.razao_minima_mediana else "acima"
            rel.avisos.append(
                Ocorrencia(
                    ln.numero,
                    "UNITARIO_IMPLAUSIVEL",
                    f"amostra {ln.dados['id']}: unitário bruto {lado} da faixa de plausibilidade em "
                    f"relação à mediana do tipo ({regra.fonte})",
                    id=str(ln.dados["id"]),
                )
            )


def _aplicar_confirmacao(linhas: list[_Linha], rel: Relatorio) -> None:
    """Desliga a amostra com aviso de qualidade sem confirmação e grava o motivo nela (QA-035, REV-031)."""
    for ln in linhas:
        if not ln.avisos_qualidade:
            continue
        codigos = ", ".join(ln.avisos_qualidade)
        if not ln.dados["usar"]:
            ln.dados["aviso_coleta"] = f"{codigos}; marcada usar = N no CSV"
            continue
        if ln.confirmada:
            ln.dados["aviso_coleta"] = (
                f"{codigos}; conferida pelo avaliador (confirmada = S), entra no cálculo"
            )
            rel.avisos.append(
                Ocorrencia(
                    ln.numero,
                    "AVISO_CONFIRMADO",
                    f"amostra {ln.dados['id']}: {', '.join(ln.avisos_qualidade)} conferido pelo avaliador "
                    "(confirmada = S); entra no cálculo",
                    id=str(ln.dados["id"]),
                )
            )
        else:
            ln.dados["usar"] = False
            ln.dados["aviso_coleta"] = f"{codigos}; desligada pela importação até o avaliador confirmar"


def _sobra(extra: object) -> list[str]:
    """Células além do cabeçalho (o csv as guarda na chave None)."""
    if not isinstance(extra, list):
        return []
    itens = cast("list[object]", extra)
    return [str(x) for x in itens]


def _ler_linhas(leitor: csv.DictReader[str], data_referencia: date, rel: Relatorio) -> list[_Linha]:
    linhas: list[_Linha] = []
    ids: dict[str, int] = {}
    for bruta in leitor:
        numero = leitor.line_num
        celulas = {k: v for k, v in bruta.items() if isinstance(k, str) and isinstance(v, str)}
        if not any(v.strip() for v in celulas.values()):
            continue
        rel.lidas += 1
        sobra = _sobra(next((v for k, v in bruta.items() if k is None), None))
        if any(x.strip() for x in sobra):
            rel.rejeitadas += 1
            rel.rejeicoes.append(
                Ocorrencia(numero, "LINHA_INVALIDA", "mais células que colunas no cabeçalho")
            )
            continue
        try:
            ln = _ler_linha(numero, celulas)
        except _LinhaRejeitadaError as erro:
            rel.rejeitadas += 1
            rel.rejeicoes.append(Ocorrencia(numero, "LINHA_REJEITADA", erro.motivo, coluna=erro.coluna))
            continue
        id_ = str(ln.dados["id"])
        modelo = AmostraTerreno if ln.tipo == "terreno" else AmostraImovel
        try:
            modelo.model_validate(ln.dados)
        except ValidationError as erro:
            colunas = sorted({str(e["loc"][0]) for e in erro.errors() if e["loc"]})
            rel.rejeitadas += 1
            rel.rejeicoes.append(
                Ocorrencia(numero, "LINHA_REJEITADA", f"valor inválido em: {', '.join(colunas)}", id=id_)
            )
            continue
        if id_ in ids:
            rel.rejeitadas += 1
            rel.rejeicoes.append(
                Ocorrencia(
                    numero, "ID_REPETIDO", f"id {id_} já usado na linha {ids[id_]}", id=id_, coluna="id"
                )
            )
            continue
        ids[id_] = numero
        ignoradas = _colunas_ignoradas(celulas, ln.tipo)
        if ignoradas:
            rel.avisos.append(
                Ocorrencia(
                    numero,
                    "COLUNA_IGNORADA",
                    f"amostra {id_}: coluna(s) sem uso para {ln.tipo}, ignorada(s): {', '.join(ignoradas)}",
                    id=id_,
                )
            )
        coleta = ln.dados["data_coleta"]
        if isinstance(coleta, date) and coleta > data_referencia:
            rel.avisos.append(
                Ocorrencia(
                    numero,
                    "DATA_COLETA_POSTERIOR",
                    f"amostra {id_}: coletada depois da data de referência do caso; justificar no laudo",
                    id=id_,
                )
            )
        linhas.append(ln)

    return linhas


def importar(texto: str, base: Caso) -> tuple[Caso, Relatorio]:
    """Lê o CSV de captura e devolve o caso base com as amostras do CSV no lugar das que ele tinha.

    Levanta `ColunaProibidaError` para coluna de contato ou desconhecida, e `ValueError` (sem valores das
    células) se o caso resultante não validar.
    """
    texto = texto.removeprefix("\ufeff")
    leitor = csv.DictReader(io.StringIO(texto, newline=""), delimiter=";")
    if leitor.fieldnames is None:
        raise ColunaProibidaError("CSV vazio: falta o cabeçalho")
    nomes = _cabecalho(list(leitor.fieldnames))
    leitor.fieldnames = nomes

    rel = Relatorio(substituidas_do_base=len(base.amostras_terreno) + len(base.amostras_imovel))
    linhas = _ler_linhas(leitor, base.data_referencia, rel)
    _marcar_duplicatas(linhas, rel)
    _marcar_implausiveis(linhas, rel)
    _aplicar_confirmacao(linhas, rel)
    rel.avisos.sort(key=lambda o: o.linha)

    terrenos = [AmostraTerreno.model_validate(ln.dados) for ln in linhas if ln.tipo == "terreno"]
    imoveis = [AmostraImovel.model_validate(ln.dados) for ln in linhas if ln.tipo == "casa"]
    rel.importadas = len(linhas)
    rel.desativadas = sum(1 for ln in linhas if not ln.dados["usar"])
    dados = base.model_dump(exclude_unset=True)  # QA-031: o que o caso omitia continua omitido (presumido)
    dados["amostras_terreno"] = terrenos
    dados["amostras_imovel"] = imoveis
    try:
        caso = Caso.model_validate(dados)
    except ValidationError as erro:
        campos = sorted({".".join(str(p) for p in e["loc"]) or "caso" for e in erro.errors()})
        raise ValueError(f"o caso com as amostras importadas não valida: {', '.join(campos)}") from None
    return caso, rel
