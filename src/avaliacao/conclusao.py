"""Conclusão do laudo: método adotado, arredondamento e confrontos (Sefaz e bases municipais)."""

from __future__ import annotations

from dataclasses import dataclass

from avaliacao import normas
from avaliacao.modelos import BaseMunicipal, Metodo
from avaliacao.trilha import Trilha


@dataclass(frozen=True)
class Conclusao:
    metodo: Metodo
    valor_calculado: float
    valor_adotado: float
    divergencia_metodos: float | None
    diferenca_sefaz: float | None
    piso_municipal: float | None
    abaixo_do_piso: bool


def arredondar(valor: float) -> float:
    passo = normas.premissas_padrao().arredondamento_valor
    return round(valor / passo) * passo


def concluir(  # noqa: PLR0917 - reúne os insumos da conclusão num só lugar
    valor_comparativo: float | None,
    valor_evolutivo: float | None,
    metodo: Metodo | None,
    valor_sefaz: float | None,
    bases: list[BaseMunicipal],
    trilha: Trilha,
) -> Conclusao | None:
    if valor_comparativo is None and valor_evolutivo is None:
        return None
    if metodo is None:
        metodo = Metodo.COMPARATIVO if valor_comparativo is not None else Metodo.EVOLUTIVO
    calculado = valor_comparativo if metodo is Metodo.COMPARATIVO else valor_evolutivo
    if calculado is None:
        raise ValueError(f"método adotado '{metodo.value}' sem valor calculado")

    divergencia = None
    if valor_comparativo is not None and valor_evolutivo is not None:
        divergencia = (valor_evolutivo - valor_comparativo) / valor_comparativo
        limite = normas.premissas_padrao().limite_divergencia_metodos
        if abs(divergencia) > limite:
            trilha.aviso(
                "DIVERGENCIA_METODOS",
                f"Evolutivo e comparativo divergem {divergencia:+.1%} (limite {limite:.0%}): "
                "investigar amostras, padrão, depreciação ou fator de comercialização",
                divergencia=divergencia,
                limite=limite,
            )

    adotado = arredondar(calculado)
    trilha.regra(
        "CONCLUSAO",
        f"Valor adotado pelo método {metodo.value}, arredondado",
        valor_calculado=calculado,
        valor_adotado=adotado,
    )

    dif_sefaz = None if valor_sefaz is None else (adotado - valor_sefaz) / valor_sefaz
    if dif_sefaz is not None:
        trilha.regra("CONFRONTO_SEFAZ", "Confronto com o valor da Sefaz (Tabela FIPE)", diferenca=dif_sefaz)

    piso = max((b.valor for b in bases), default=None)
    abaixo = piso is not None and adotado < piso
    if abaixo:
        trilha.aviso(
            "PISO_MUNICIPAL",
            "Valor adotado abaixo da maior base municipal informada (IPTU/ITBI)",
            fonte="IN 1.571/2023-GSE: bases municipais como referência mínima no arbitramento",
            valor_adotado=adotado,
            piso=piso,
        )
    return Conclusao(metodo, calculado, adotado, divergencia, dif_sefaz, piso, abaixo)
