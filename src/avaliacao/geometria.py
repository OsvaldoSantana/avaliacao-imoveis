"""Geometria do lote do avaliando: testada e profundidade equivalentes, frentes múltiplas e forma (S2-01).

Regras e parâmetros em normas/geometria_lote.yaml. Sem `avaliando.geometria`, nada daqui entra no cálculo e o
resultado é o do S1.
"""

from __future__ import annotations

from dataclasses import dataclass

from avaliacao import normas
from avaliacao.formato import numero
from avaliacao.modelos import Avaliando, Forma, Premissas
from avaliacao.trilha import Trilha

TOLERANCIA = 1e-12
"""Mesma tolerância do limite do fator de área (ADR 0004): um quociente como 300/12 não cai do lado errado."""


def coef_profundidade(profundidade: float) -> float:
    """Coeficiente de profundidade do lote: 1,00 no intervalo; (Pe/Pmi)^p abaixo; (Pma/Pe)^p acima."""
    r = normas.geometria().profundidade
    if profundidade < r.minima * (1 - TOLERANCIA):
        return (profundidade / r.minima) ** r.expoente
    if profundidade > r.maxima * (1 + TOLERANCIA):
        return (r.maxima / profundidade) ** r.expoente
    return 1.0


@dataclass(frozen=True)
class GeometriaCalculada:
    testada: float
    profundidade: float
    frentes: int
    esquina_ou_frentes: bool
    """Um só fator para esquina e frentes múltiplas (normas/geometria_lote.yaml, `frentes.regra`)."""
    coef_profundidade: float
    fator_forma: float | None
    """Coeficiente de forma do avaliando, ou None quando não há forma informada com coeficiente no YAML."""


def calcular(av: Avaliando) -> GeometriaCalculada | None:
    g = av.geometria
    if g is None:
        return None
    testada = sum(g.principal.segmentos)
    profundidade = av.area_terreno / testada
    coefs = normas.geometria().forma.coeficientes
    fator_forma = coefs.get(g.forma.value) if g.forma not in (None, Forma.REGULAR) else None
    return GeometriaCalculada(
        testada=testada,
        profundidade=profundidade,
        frentes=len(g.frentes),
        esquina_ou_frentes=av.esquina or len(g.frentes) > 1,
        coef_profundidade=coef_profundidade(profundidade),
        fator_forma=fator_forma,
    )


def registrar(geo: GeometriaCalculada, av: Avaliando, p: Premissas, trilha: Trilha) -> None:
    """Regras aplicadas e avisos da geometria, uma vez por caso."""
    regras = normas.geometria()
    trilha.regra(
        "GEOMETRIA_EQUIVALENTE",
        f"Testada equivalente {numero(geo.testada)} m (frente principal) e profundidade equivalente "
        f"{numero(geo.profundidade)} m (área / testada); coeficiente de profundidade "
        f"{numero(geo.coef_profundidade)}",
        fonte=regras.equivalencia.fonte,
        testada=geo.testada,
        profundidade=geo.profundidade,
        coef_profundidade=geo.coef_profundidade,
    )
    trilha.regra(
        "FATOR_PROFUNDIDADE",
        f"Profundidade entre {numero(regras.profundidade.minima)} e {numero(regras.profundidade.maxima)} m: "
        f"fator 1,00; fora, expoente {numero(regras.profundidade.expoente)}",
        fonte=regras.profundidade.fonte,
    )
    if geo.frentes > 1 and "esquina" in av.model_fields_set and not av.esquina:
        trilha.aviso(
            "ESQUINA_SOBREPOSTA_PELA_GEOMETRIA",
            f"O caso diz que o avaliando não é esquina, mas a geometria tem {geo.frentes} frentes: vale o "
            "fator de esquina ou frentes múltiplas nos dois métodos; corrigir o campo esquina ou a geometria",
            fonte=regras.frentes.fonte,
        )
    if geo.frentes > 1:
        trilha.regra(
            "ESQUINA_OU_FRENTES_MULTIPLAS",
            f"Lote com {geo.frentes} frentes: um só fator de esquina ou frentes múltiplas "
            f"({numero(p.coeficiente_esquina)}), sem acumular",
            fonte=regras.frentes.fonte,
            frentes=geo.frentes,
            coeficiente=p.coeficiente_esquina,
        )
    elif av.esquina:
        trilha.aviso(
            "GEOMETRIA_INCONSISTENTE",
            "Avaliando marcado como esquina, mas a geometria tem uma frente só; aplicado o fator de esquina",
            fonte=regras.equivalencia.fonte,
        )
    forma = av.geometria.forma if av.geometria is not None else None
    if geo.fator_forma is None and forma is not Forma.REGULAR:
        motivo = (
            "forma do lote não informada" if forma is None else "sem coeficiente com fonte para essa forma"
        )
        trilha.aviso(
            "FATOR_FORMA_NAO_APLICADO",
            f"Fator de forma não aplicado (1,00): {motivo}; declarar no laudo",
            fonte=regras.forma.fonte,
        )
