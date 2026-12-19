"""Graus de fundamentação (tratamento por fatores) e de precisão — NBR 14653-2:2011, Tabelas 3, 4 e 5."""

from __future__ import annotations

from dataclasses import dataclass

from avaliacao import normas
from avaliacao.normas import ExigenciaGrau, Grau

_GRAUS: tuple[tuple[Grau, int], ...] = (("III", 3), ("II", 2), ("I", 1))
# Mesma tolerância do fator de área: 0.30000000000000004 é 30% (REV-010; S2-10.4)
_TOLERANCIA = 1e-12


def pontos_quantidade(n: int) -> int:
    q = normas.nbr().fatores.quantidade_minima
    return 3 if n >= q.grau_3 else 2 if n >= q.grau_2 else 1 if n >= q.grau_1 else 0


def pontos_intervalo(conjuntos: list[float]) -> int:
    if not conjuntos:
        return 0
    lo, hi = min(conjuntos), max(conjuntos)
    i = normas.nbr().fatores.intervalo_conjunto
    for pontos, (a, b) in ((3, i.grau_3), (2, i.grau_2), (1, i.grau_1)):
        if a - _TOLERANCIA <= lo and hi <= b + _TOLERANCIA:
            return pontos
    return 0


@dataclass(frozen=True)
class Fundamentacao:
    itens: dict[int, int]
    total: int
    grau: Grau | None
    motivos: tuple[str, ...]
    explicacoes: dict[int, str]
    """Por item da Tabela 3: a regra aplicada e, abaixo do grau III, o que faltou. Vai para o laudo."""


def _explicar_quantidade(n: int) -> str:
    q = normas.nbr().fatores.quantidade_minima
    texto = f"{n} dado(s) efetivamente usado(s)"
    if n >= q.grau_3:
        return f"{texto}; grau III exige {q.grau_3}: atende"
    return f"{texto}; grau III exige {q.grau_3}, grau II {q.grau_2} e grau I {q.grau_1}"


def _explicar_intervalo(conjuntos: list[float]) -> str:
    if not conjuntos:
        return "sem fatores para avaliar"
    i = normas.nbr().fatores.intervalo_conjunto
    lo, hi = min(conjuntos), max(conjuntos)
    texto = f"conjunto de fatores entre {lo:.2f} e {hi:.2f}".replace(".", ",")
    a, b = i.grau_3
    if a <= lo and hi <= b:
        return f"{texto}; dentro de {a:.2f} a {b:.2f} (grau III)".replace(".", ",")
    return f"{texto}; grau III exige {a:.2f} a {b:.2f}".replace(".", ",")


def _explicar_informado(nome: str, pontos: int, informado: bool) -> str:
    if informado:
        return f"{nome}: {pontos} ponto(s), informado pelo avaliador"
    return f"{nome}: {pontos} ponto, adotado por padrão porque o avaliador não informou"


def _atende(itens: dict[int, int], total: int, nivel: int, exig: ExigenciaGrau) -> list[str]:
    falhas: list[str] = []
    if total < exig.pontos_minimos:
        falhas.append(f"total {total} < {exig.pontos_minimos} pontos")
    for item, pts in itens.items():
        minimo = nivel if item in exig.itens_obrigatorios_no_grau else exig.demais_no_minimo
        if pts < minimo:
            falhas.append(f"item {item} com {pts} ponto(s), exige {minimo}")
    return falhas


def fundamentacao_fatores(
    caracterizacao: int,
    n: int,
    identificacao: int,
    conjuntos: list[float],
    informados: tuple[bool, bool] = (True, True),
) -> Fundamentacao:
    """Itens: 1 caracterização do avaliando; 2 quantidade de dados; 3 identificação dos dados;
    4 intervalo do conjunto de fatores."""
    itens = {1: caracterizacao, 2: pontos_quantidade(n), 3: identificacao, 4: pontos_intervalo(conjuntos)}
    total = sum(itens.values())
    tab = normas.nbr().fatores.enquadramento
    exigencias = {"III": tab.grau_3, "II": tab.grau_2, "I": tab.grau_1}
    explicacoes = {
        1: _explicar_informado("caracterização do avaliando", caracterizacao, informados[0]),
        2: _explicar_quantidade(n),
        3: _explicar_informado("identificação dos dados de mercado", identificacao, informados[1]),
        4: _explicar_intervalo(conjuntos),
    }
    motivos: list[str] = []
    for grau, nivel in _GRAUS:
        falhas = _atende(itens, total, nivel, exigencias[grau])
        if not falhas:
            return Fundamentacao(itens, total, grau, tuple(motivos), explicacoes)
        motivos.append(f"não atinge grau {grau}: " + "; ".join(falhas))
    return Fundamentacao(itens, total, None, tuple(motivos), explicacoes)


def precisao(amplitude_relativa: float | None) -> Grau | None:
    if amplitude_relativa is None:
        return None
    a = normas.nbr().precisao.amplitude_maxima
    limites: tuple[tuple[Grau, float], ...] = (("III", a.grau_3), ("II", a.grau_2), ("I", a.grau_1))
    for grau, limite in limites:
        if amplitude_relativa <= limite + _TOLERANCIA:
            return grau
    return None
