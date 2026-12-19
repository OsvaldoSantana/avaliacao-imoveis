"""Homogeneização por fatores (NBR 14653-2:2011, tratamento por fatores).

Convenção: o fator leva a amostra à situação do avaliando. Dado ausente neutraliza o fator (= 1,00) e o motor
registra isso na trilha, para o laudo declarar os fatores não aplicados.
O fator de oferta multiplica o unitário, mas não entra no "conjunto de fatores" usado no enquadramento
(item 4).
"""

from __future__ import annotations

from dataclasses import dataclass

from avaliacao import normas
from avaliacao.depreciacao import ross_heidecke
from avaliacao.formato import numero
from avaliacao.geometria import GeometriaCalculada, coef_profundidade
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
    """Fatores neutralizados por falta de dado na amostra."""
    observacoes: tuple[str, ...] = ()
    neutralizados_avaliando: tuple[str, ...] = ()
    """Fatores neutralizados por falta de dado no avaliando: valem para todas as amostras."""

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


def _comuns(  # noqa: PLR0917 - função interna dos dois homogeneizadores
    amostra: AmostraTerreno | AmostraImovel,
    av: Avaliando,
    fatores: dict[str, float],
    neutros: list[str],
    neutros_av: list[str],
    p: Premissas,
    esquina_av: bool | None = None,
) -> None:
    """`esquina_av` vem da geometria quando houver: esquina e frentes múltiplas são um fator só."""
    if amostra.esquina is None:
        neutros.append("esquina")
        fatores["esquina"] = 1.0
    else:
        fatores["esquina"] = fator_esquina(
            amostra.esquina, av.esquina if esquina_av is None else esquina_av, p
        )
    if av.indice_local is None:
        neutros_av.append("localizacao")
        fatores["localizacao"] = 1.0
    elif amostra.indice_local is None:
        neutros.append("localizacao")
        fatores["localizacao"] = 1.0
    else:
        fatores["localizacao"] = av.indice_local / amostra.indice_local


def homogeneizar_terreno(
    a: AmostraTerreno, av: Avaliando, p: Premissas, geo: GeometriaCalculada | None = None
) -> AmostraHomogeneizada:
    """Com `geo` (lote descrito por frentes), entram a testada equivalente e o fator de profundidade."""
    f: dict[str, float] = {}
    neutros: list[str] = []
    neutros_av: list[str] = []
    f["area"] = fator_area(a.area, av.area_terreno, p)
    testada_av = geo.testada if geo is not None else av.testada
    if testada_av is None:
        neutros_av.append("testada")
        f["testada"] = 1.0
    elif a.testada is None:
        neutros.append("testada")
        f["testada"] = 1.0
    else:
        f["testada"] = (testada_av / a.testada) ** p.expoente_testada
    if geo is not None:
        if a.testada is None:
            neutros.append("profundidade")
            f["profundidade"] = 1.0
        else:
            f["profundidade"] = geo.coef_profundidade / coef_profundidade(a.area / a.testada)
        if geo.fator_forma is not None:
            f["forma"] = geo.fator_forma
    if a.topografia is None:
        neutros.append("topografia")
        f["topografia"] = 1.0
    else:
        f["topografia"] = p.topografia[av.topografia] / p.topografia[a.topografia]
    _comuns(a, av, f, neutros, neutros_av, p, geo.esquina_ou_frentes if geo is not None else None)
    return AmostraHomogeneizada(
        a.id, a.preco / a.area, fator_oferta(a.natureza, p), f, tuple(neutros), (), tuple(neutros_av)
    )


def homogeneizar_imovel(  # noqa: PLR0917 - ordem natural do domínio
    a: AmostraImovel,
    av: Avaliando,
    p: Premissas,
    cub: CUB | None,
    fd_avaliando: float | None,
    geo: GeometriaCalculada | None = None,
) -> AmostraHomogeneizada:
    """Com `geo`, o lote de duas frentes conta como esquina também aqui (QA-027): um fator só."""
    if av.area_construida is None:
        raise ValueError("avaliando sem área construída: não há como homogeneizar amostras de imóvel")
    f: dict[str, float] = {}
    neutros: list[str] = []
    neutros_av: list[str] = []
    obs: list[str] = []
    f["area"] = fator_area(a.area_construida, av.area_construida, p)
    if av.padrao is None or cub is None:
        neutros_av.append("padrao")
        f["padrao"] = 1.0
    elif a.padrao is None:
        neutros.append("padrao")
        f["padrao"] = 1.0
    else:
        try:
            f["padrao"] = cub.valores[av.padrao] / cub.valores[a.padrao]
        except KeyError as erro:
            raise ValueError(f"CUB sem valor para o padrão {erro.args[0]}") from erro
    if fd_avaliando is None:
        neutros_av.append("conservacao")
        f["conservacao"] = 1.0
    elif a.idade_aparente is None or a.estado is None:
        neutros.append("conservacao")
        f["conservacao"] = 1.0
    else:
        dep = ross_heidecke(a.idade_aparente, p.vida_util_anos, a.estado, p.valor_residual)
        if dep.idade_limitada:
            obs.append("idade aparente acima da vida útil; depreciação limitada ao valor residual")
        if dep.fator <= 0:
            raise ValueError(
                f"amostra {a.id}: fator de depreciação zero (valor residual 0 e idade igual ou acima"
                " da vida útil); fator de conservação indefinido"
            )
        f["conservacao"] = fd_avaliando / dep.fator
    _comuns(a, av, f, neutros, neutros_av, p, geo.esquina_ou_frentes if geo is not None else None)
    return AmostraHomogeneizada(
        a.id,
        a.preco / a.area_construida,
        fator_oferta(a.natureza, p),
        f,
        tuple(neutros),
        tuple(obs),
        tuple(neutros_av),
    )


def registrar_avisos(h: AmostraHomogeneizada, metodo: str, trilha: Trilha) -> None:
    """Dados ausentes, fatores isolados fora do intervalo usual e decisões tomadas na amostra."""
    if h.neutralizados_avaliando:
        nomes = ", ".join(h.neutralizados_avaliando)
        trilha.aviso(
            "FATOR_NEUTRALIZADO",
            f"{metodo}: avaliando sem dado para {nomes}; fator aplicado como 1,00 em todas as amostras",
            fonte=normas.fonte("dado_ausente"),
            metodo=metodo,
            origem="avaliando",
            fatores=list(h.neutralizados_avaliando),
        )
    if h.neutralizados:
        trilha.aviso(
            "FATOR_NEUTRALIZADO",
            f"Amostra {h.id}: fatores sem dado, aplicados como 1,00",
            fonte=normas.fonte("dado_ausente"),
            metodo=metodo,
            amostra=h.id,
            fatores=list(h.neutralizados),
        )
    ref = normas.nbr().fator_individual
    lo, hi = ref.intervalo
    fora = {nome: v for nome, v in h.fatores.items() if not lo <= v <= hi}
    if fora:
        trilha.aviso(
            "FATOR_FORA_DO_INTERVALO",
            f"Amostra {h.id}: fator isolado fora de {numero(lo)} a {numero(hi)}; rever a amostra",
            fonte=ref.fonte,
            metodo=metodo,
            amostra=h.id,
            fatores=fora,
        )
    for texto in h.observacoes:
        trilha.aviso("DECISAO_DO_MOTOR", f"Amostra {h.id}: {texto}", metodo=metodo, amostra=h.id)
