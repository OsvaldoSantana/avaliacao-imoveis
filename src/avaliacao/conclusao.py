"""Conclusão do laudo: método adotado, arredondamento e confrontos (Sefaz e bases municipais)."""

from __future__ import annotations

from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal

from avaliacao import normas
from avaliacao.formato import brl, porcentagem
from avaliacao.modelos import BaseMunicipal, Metodo
from avaliacao.trilha import Trilha

FONTE_CONCLUSAO = "NBR 14653-2:2011 — resultado da avaliação e arredondamento"
FONTE_SEFAZ = (
    "CTE-GO art. 77 e IN 1.571/2023-GSE — base do ITCD é o valor de mercado; confronto com a Sefaz-GO"
)
FONTE_PISO = "IN 1.571/2023-GSE: bases municipais (IPTU/ITBI) como referência mínima no arbitramento"


@dataclass(frozen=True)
class Conclusao:
    metodo: Metodo
    valor_calculado: float
    valor_adotado: float
    passo_arredondamento: float
    divergencia_metodos: float | None
    diferenca_sefaz: float | None
    piso_municipal: float | None
    abaixo_do_piso: bool


def _arredondar_a(valor: float, passo: float) -> float:
    """Meio para cima (1.466.500 → 1.467.000), como a planilha; o round() do Python leva o meio ao par."""
    q = (Decimal(repr(valor)) / Decimal(repr(passo))).quantize(Decimal(1), rounding=ROUND_HALF_UP)
    return float(q * Decimal(repr(passo)))


def arredondar(valor: float) -> float:
    return arredondamento(valor)[0]


def arredondamento(valor: float) -> tuple[float, float]:
    """Arredonda ao passo das premissas (R$ 1.000) sem passar do limite da norma; reduz o passo se passar."""
    limite = normas.nbr().arredondamento.limite
    passo = normas.premissas_padrao().arredondamento_valor
    while passo >= 1:
        adotado = _arredondar_a(valor, passo)
        if valor == 0 or abs(adotado - valor) / abs(valor) <= limite:
            return adotado, passo
        passo /= 10
    return _arredondar_a(valor, 0.01), 0.01


@dataclass(frozen=True)
class Candidatos:
    comparativo: float | None
    evolutivo: float | None
    motivo_sem_comparativo: str | None = None
    motivo_sem_evolutivo: str | None = None


def _escolher(c: Candidatos, metodo: Metodo | None, trilha: Trilha) -> tuple[Metodo, float]:
    if metodo is not None:
        valor = c.comparativo if metodo is Metodo.COMPARATIVO else c.evolutivo
        if valor is None:
            motivo = c.motivo_sem_comparativo if metodo is Metodo.COMPARATIVO else c.motivo_sem_evolutivo
            raise ValueError(f"método adotado '{metodo.value}' sem valor calculado: {motivo or 'sem dados'}")
        return metodo, valor
    if c.comparativo is not None:
        return Metodo.COMPARATIVO, c.comparativo
    assert c.evolutivo is not None
    trilha.aviso(
        "METODO_ESCOLHIDO_PELO_MOTOR",
        f"Comparativo indisponível ({c.motivo_sem_comparativo}); valor adotado pelo método evolutivo. "
        "Confirme no caso com 'metodo_adotado' ou complete as amostras",
        fonte=FONTE_CONCLUSAO,
    )
    return Metodo.EVOLUTIVO, c.evolutivo


def concluir(
    candidatos: Candidatos,
    metodo: Metodo | None,
    valor_sefaz: float | None,
    bases: list[BaseMunicipal],
    trilha: Trilha,
) -> Conclusao | None:
    if candidatos.comparativo is None and candidatos.evolutivo is None:
        if metodo is not None:
            _escolher(candidatos, metodo, trilha)
        return None
    escolhido, calculado = _escolher(candidatos, metodo, trilha)

    divergencia = None
    if candidatos.comparativo is not None and candidatos.evolutivo is not None:
        divergencia = (candidatos.evolutivo - candidatos.comparativo) / candidatos.comparativo
        limite = normas.premissas_padrao().limite_divergencia_metodos
        if abs(divergencia) > limite:
            trilha.aviso(
                "DIVERGENCIA_METODOS",
                f"Evolutivo e comparativo divergem {porcentagem(divergencia)} "
                f"(limite {porcentagem(limite, 0, sinal=False)}): "
                "investigar amostras, padrão, depreciação ou fator de comercialização",
                divergencia=divergencia,
                limite=limite,
            )

    adotado, passo = arredondamento(calculado)
    trilha.regra(
        "CONCLUSAO",
        f"Valor adotado pelo método {escolhido.value}: {brl(calculado)} arredondado a {brl(adotado)} "
        f"(passo {brl(passo)})",
        fonte=FONTE_CONCLUSAO,
        valor_calculado=calculado,
        valor_adotado=adotado,
        passo=passo,
    )

    dif_sefaz = None if valor_sefaz is None else (adotado - valor_sefaz) / valor_sefaz
    if valor_sefaz is not None and dif_sefaz is not None:
        trilha.regra(
            "CONFRONTO_SEFAZ",
            f"Confronto com o valor de referência da Sefaz-GO ({brl(valor_sefaz)}): {porcentagem(dif_sefaz)}",
            fonte=FONTE_SEFAZ,
            valor_sefaz=valor_sefaz,
            diferenca=dif_sefaz,
        )

    piso = max((b.valor for b in bases), default=None)
    abaixo = piso is not None and adotado < piso
    if abaixo and piso is not None:
        trilha.aviso(
            "PISO_MUNICIPAL",
            f"Valor adotado ({brl(adotado)}) abaixo da maior base municipal informada ({brl(piso)})",
            fonte=FONTE_PISO,
            valor_adotado=adotado,
            piso=piso,
        )
    return Conclusao(escolhido, calculado, adotado, passo, divergencia, dif_sefaz, piso, abaixo)
