"""Homogeneização por fatores (NBR 14653-2:2011, tratamento por fatores).

Convenção: o fator leva a amostra à situação do avaliando. Dado ausente neutraliza o fator (= 1,00) e o motor
registra isso na trilha, para o laudo declarar os fatores não aplicados.
O fator de oferta multiplica o unitário, mas não entra no "conjunto de fatores" usado no enquadramento
(item 4).
"""

from __future__ import annotations

from dataclasses import dataclass

from avaliacao.depreciacao import ross_heidecke
from avaliacao.modelos import CUB, AmostraImovel, AmostraTerreno, Avaliando, Natureza, Premissas
from avaliacao.trilha import Trilha

_TOLERANCIA = 1e-12


@dataclass(frozen=True)
class AmostraHomogeneizada:
    id: str
    unitario_bruto: float
    fator_oferta: float
    fatores: dict[str, float]
    neutralizados: tuple[str, ...]

    @property
    def conjunto(self) -> float:
        produto = 1.0
        for valor in self.fatores.values():
            produto *= valor
        return produto

    @property
    def unitario_homogeneizado(self) -> float:
        return self.unitario_bruto * self.fator_oferta * self.conjunto


def fator_oferta(natureza: Natureza, p: Premissas) -> float:
    return p.fator_oferta if natureza is Natureza.OFERTA else 1.0


def fator_area(area_amostra: float, area_avaliando: float, p: Premissas) -> float:
    """(A amostra / A avaliando)^e, com e = 0,25 se a diferença for até o limite (30%) e 0,125 acima."""
    razao = area_amostra / area_avaliando
    # tolerância: 130/100 − 1 dá 0,30000000000000004 em ponto flutuante e cairia no expoente errado
    dentro = abs(razao - 1) <= p.limite_diferenca_area + _TOLERANCIA
    return razao ** (p.expoente_area_ate_limite if dentro else p.expoente_area_acima_limite)


def fator_esquina(amostra_esquina: bool, avaliando_esquina: bool, p: Premissas) -> float:
    coef = p.coeficiente_esquina
    return (coef if avaliando_esquina else 1.0) / (coef if amostra_esquina else 1.0)


def _comuns(
    amostra: AmostraTerreno | AmostraImovel,
    av: Avaliando,
    fatores: dict[str, float],
    neutros: list[str],
    p: Premissas,
) -> None:
    if amostra.esquina is None:
        neutros.append("esquina")
        fatores["esquina"] = 1.0
    else:
        fatores["esquina"] = fator_esquina(amostra.esquina, av.esquina, p)
    if amostra.indice_local is None or av.indice_local is None:
        neutros.append("localizacao")
        fatores["localizacao"] = 1.0
    else:
        fatores["localizacao"] = av.indice_local / amostra.indice_local


def homogeneizar_terreno(a: AmostraTerreno, av: Avaliando, p: Premissas) -> AmostraHomogeneizada:
    f: dict[str, float] = {}
    neutros: list[str] = []
    f["area"] = fator_area(a.area, av.area_terreno, p)
    if a.testada is None or av.testada is None:
        neutros.append("testada")
        f["testada"] = 1.0
    else:
        f["testada"] = (av.testada / a.testada) ** p.expoente_testada
    if a.topografia is None:
        neutros.append("topografia")
        f["topografia"] = 1.0
    else:
        f["topografia"] = p.topografia[av.topografia] / p.topografia[a.topografia]
    _comuns(a, av, f, neutros, p)
    return AmostraHomogeneizada(a.id, a.preco / a.area, fator_oferta(a.natureza, p), f, tuple(neutros))


def homogeneizar_imovel(
    a: AmostraImovel, av: Avaliando, p: Premissas, cub: CUB | None, fd_avaliando: float | None
) -> AmostraHomogeneizada:
    if av.area_construida is None:
        raise ValueError("avaliando sem área construída: não há como homogeneizar amostras de imóvel")
    f: dict[str, float] = {}
    neutros: list[str] = []
    f["area"] = fator_area(a.area_construida, av.area_construida, p)
    if a.padrao is None or av.padrao is None or cub is None:
        neutros.append("padrao")
        f["padrao"] = 1.0
    else:
        try:
            f["padrao"] = cub.valores[av.padrao] / cub.valores[a.padrao]
        except KeyError as erro:
            raise ValueError(f"CUB sem valor para o padrão {erro.args[0]}") from erro
    if a.idade_aparente is None or a.estado is None or fd_avaliando is None:
        neutros.append("conservacao")
        f["conservacao"] = 1.0
    else:
        fd = ross_heidecke(a.idade_aparente, p.vida_util_anos, a.estado, p.valor_residual).fator
        f["conservacao"] = fd_avaliando / fd
    _comuns(a, av, f, neutros, p)
    return AmostraHomogeneizada(
        a.id, a.preco / a.area_construida, fator_oferta(a.natureza, p), f, tuple(neutros)
    )


def registrar_neutralizados(h: AmostraHomogeneizada, metodo: str, trilha: Trilha) -> None:
    if h.neutralizados:
        trilha.registrar(
            "FATOR_NEUTRALIZADO",
            f"Amostra {h.id}: fatores sem dado, aplicados como 1,00",
            metodo=metodo,
            amostra=h.id,
            fatores=list(h.neutralizados),
        )
