"""Saneamento (Chauvenet), estimativa central, intervalo de confiança e campo de arbítrio."""

from __future__ import annotations

import math
import statistics
from dataclasses import dataclass

from scipy import stats

from avaliacao import normas

# Desvio-padrão abaixo desta fração da média é ruído de ponto flutuante (ex.: o mesmo unitário calculado por
# caminhos diferentes difere em 1 ulp). Tratar como desvio zero evita excluir amostras idênticas (QA-005).
_DESVIO_DESPREZIVEL = 1e-9


def critico_chauvenet(n: int) -> float | None:
    """Valor crítico de d/s. Tabela clássica até 30 dados; acima, z = Φ⁻¹(1 − 1/(4n)).
    Menos de 3 dados: não se aplica."""
    tabela = normas.tabelas().chauvenet.criticos
    if n < min(tabela):
        return None
    if n in tabela:
        return tabela[n]
    if n > max(tabela):
        return float(stats.norm.ppf(1 - 1 / (4 * n)))
    raise ValueError(f"tabela de Chauvenet sem valor para n = {n}")


@dataclass(frozen=True)
class Saneamento:
    n_inicial: int
    media_inicial: float | None
    desvio_inicial: float | None
    critico: float | None
    razoes: dict[str, float | None]
    excluidas: tuple[str, ...]


def sanear_chauvenet(valores: dict[str, float]) -> Saneamento:
    """Aplica o critério de Chauvenet uma vez, com média e desvio de todas as amostras válidas."""
    n = len(valores)
    media = statistics.fmean(valores.values()) if n else None
    desvio = statistics.stdev(valores.values()) if n >= 2 else None
    critico = critico_chauvenet(n)
    razoes: dict[str, float | None] = {}
    excluidas: list[str] = []
    for chave, v in valores.items():
        if media is None or desvio is None or desvio <= _DESVIO_DESPREZIVEL * abs(media):
            razoes[chave] = None
            continue
        razao = abs(v - media) / desvio
        razoes[chave] = razao
        if critico is not None and razao > critico:
            excluidas.append(chave)
    return Saneamento(n, media, desvio, critico, razoes, tuple(excluidas))


@dataclass(frozen=True)
class Estimativa:
    n: int
    media: float
    desvio: float | None
    coef_variacao: float | None
    t_student: float | None
    ic_inferior: float | None
    ic_superior: float | None
    amplitude_relativa: float | None


def estimar(valores: list[float], confianca: float | None = None) -> Estimativa:
    """Média, desvio e intervalo de confiança bicaudal (t de Student, n − 1 graus de liberdade)."""
    if not valores:
        raise ValueError("sem amostras para estimar")
    conf = normas.nbr().precisao.nivel_confianca if confianca is None else confianca
    n = len(valores)
    media = statistics.fmean(valores)
    if n < 2:
        return Estimativa(n, media, None, None, None, None, None, None)
    desvio = statistics.stdev(valores)
    if desvio <= _DESVIO_DESPREZIVEL * abs(media):
        desvio = 0.0
    t = float(stats.t.ppf(1 - (1 - conf) / 2, n - 1))
    meia = t * desvio / math.sqrt(n)
    inf, sup = media - meia, media + meia
    return Estimativa(n, media, desvio, desvio / media, t, inf, sup, (sup - inf) / media)


@dataclass(frozen=True)
class CampoArbitrio:
    central: float
    inferior: float
    superior: float
    adotado: float
    dentro: bool
    usou_central: bool


def campo_arbitrio(central: float, adotado: float | None = None) -> CampoArbitrio:
    amp = normas.nbr().campo_arbitrio.amplitude
    inf, sup = central * (1 - amp), central * (1 + amp)
    valor = central if adotado is None else adotado
    return CampoArbitrio(central, inf, sup, valor, inf <= valor <= sup, adotado is None)
