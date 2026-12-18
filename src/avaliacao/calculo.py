"""Orquestra um caso completo: terreno e imóvel por fatores, evolutivo, enquadramento e trilha."""

from __future__ import annotations

from dataclasses import dataclass, field

from avaliacao import enquadramento
from avaliacao.depreciacao import ross_heidecke
from avaliacao.enquadramento import Fundamentacao
from avaliacao.estatistica import (
    CampoArbitrio,
    Estimativa,
    Saneamento,
    campo_arbitrio,
    estimar,
    sanear_chauvenet,
)
from avaliacao.evolutivo import ResultadoEvolutivo, evolutivo
from avaliacao.fatores import (
    AmostraHomogeneizada,
    homogeneizar_imovel,
    homogeneizar_terreno,
    registrar_neutralizados,
)
from avaliacao.modelos import Benfeitoria, Caso, PontuacaoInformada
from avaliacao.normas import Grau
from avaliacao.trilha import Trilha, cabecalho


@dataclass(frozen=True)
class ResultadoFatores:
    metodo: str
    area_base: float
    amostras: tuple[AmostraHomogeneizada, ...]
    ignoradas: tuple[str, ...]
    saneamento: Saneamento
    entram: tuple[str, ...]
    estimativa: Estimativa
    campo: CampoArbitrio
    fundamentacao: Fundamentacao
    precisao: Grau | None

    @property
    def unitario(self) -> float:
        return self.campo.adotado

    @property
    def valor(self) -> float:
        return self.unitario * self.area_base


@dataclass
class ResultadoCaso:
    cabecalho: dict[str, str]
    terreno: ResultadoFatores | None
    imovel: ResultadoFatores | None
    evolutivo: ResultadoEvolutivo | None
    trilha: Trilha = field(default_factory=Trilha)

    @property
    def divergencia_metodos(self) -> float | None:
        """(evolutivo − comparativo) / comparativo."""
        if self.imovel is None or self.evolutivo is None:
            return None
        return (self.evolutivo.valor - self.imovel.valor) / self.imovel.valor


def _tratar(  # noqa: PLR0917 - função interna, chamada só por avaliar()
    metodo: str,
    area_base: float,
    homogeneizadas: list[AmostraHomogeneizada],
    ignoradas: list[str],
    pontuacao: PontuacaoInformada,
    adotado: float | None,
    trilha: Trilha,
) -> ResultadoFatores:
    for h in homogeneizadas:
        registrar_neutralizados(h, metodo, trilha)
    if ignoradas:
        trilha.registrar(
            "AMOSTRA_NAO_USADA", "Amostras marcadas para não usar", metodo=metodo, amostras=ignoradas
        )
    san = sanear_chauvenet({h.id: h.unitario_homogeneizado for h in homogeneizadas})
    trilha.registrar(
        "SANEAMENTO_CHAUVENET",
        "Critério de Chauvenet aplicado uma vez",
        metodo=metodo,
        n=san.n_inicial,
        critico=san.critico,
        excluidas=list(san.excluidas),
    )
    entram = [h for h in homogeneizadas if h.id not in san.excluidas]
    if not entram:
        raise ValueError(f"{metodo}: nenhuma amostra válida para estimar o valor")
    est = estimar([h.unitario_homogeneizado for h in entram])
    campo = campo_arbitrio(est.media, adotado)
    if not campo.usou_central:
        trilha.registrar(
            "CAMPO_ARBITRIO",
            "Unitário adotado diferente da estimativa central" + ("" if campo.dentro else " — FORA DO CAMPO"),
            metodo=metodo,
            central=campo.central,
            adotado=campo.adotado,
            dentro=campo.dentro,
        )
    fund = enquadramento.fundamentacao_fatores(
        pontuacao.caracterizacao_avaliando, est.n, pontuacao.identificacao_dados, [h.conjunto for h in entram]
    )
    prec = enquadramento.precisao(est.amplitude_relativa)
    trilha.registrar(
        "ENQUADRAMENTO",
        "Graus de fundamentação (Tabelas 3 e 4) e precisão (Tabela 5)",
        metodo=metodo,
        itens={str(k): v for k, v in fund.itens.items()},
        total=fund.total,
        fundamentacao=fund.grau,
        precisao=prec,
        motivos=list(fund.motivos),
    )
    return ResultadoFatores(
        metodo,
        area_base,
        tuple(homogeneizadas),
        tuple(ignoradas),
        san,
        tuple(h.id for h in entram),
        est,
        campo,
        fund,
        prec,
    )


def avaliar(caso: Caso) -> ResultadoCaso:
    trilha = Trilha()
    av, p = caso.avaliando, caso.premissas
    res = ResultadoCaso(cabecalho(caso), None, None, None, trilha)

    if caso.amostras_terreno:
        usar = [a for a in caso.amostras_terreno if a.usar]
        res.terreno = _tratar(
            "terreno",
            av.area_terreno,
            [homogeneizar_terreno(a, av, p) for a in usar],
            [a.id for a in caso.amostras_terreno if not a.usar],
            caso.pontuacao_terreno,
            caso.unitario_adotado_terreno,
            trilha,
        )

    fd_av: float | None = None
    if av.idade_aparente is not None and av.estado is not None:
        fd_av = ross_heidecke(av.idade_aparente, p.vida_util_anos, av.estado, p.valor_residual).fator

    if caso.amostras_imovel:
        if av.area_construida is None:
            raise ValueError("há amostras de imóvel, mas o avaliando não tem área construída")
        usar_i = [a for a in caso.amostras_imovel if a.usar]
        res.imovel = _tratar(
            "imovel",
            av.area_construida,
            [homogeneizar_imovel(a, av, p, caso.cub, fd_av) for a in usar_i],
            [a.id for a in caso.amostras_imovel if not a.usar],
            caso.pontuacao_imovel,
            caso.unitario_adotado_imovel,
            trilha,
        )

    benf = _benfeitorias(caso)
    if res.terreno is not None and caso.cub is not None and benf:
        res.evolutivo = evolutivo(
            res.terreno.valor,
            benf,
            caso.cub,
            p,
            outras=caso.outras_benfeitorias,
            fator_comercializacao=caso.fator_comercializacao,
        )
        trilha.registrar(
            "EVOLUTIVO",
            "VI = (VT + CB) × FC",
            vt=res.evolutivo.valor_terreno,
            cb=res.evolutivo.custo_benfeitorias,
            fc=res.evolutivo.fator_comercializacao,
            vi=res.evolutivo.valor,
            cub_competencia=caso.cub.competencia,
        )
    return res


def _benfeitorias(caso: Caso) -> list[Benfeitoria]:
    """Benfeitorias informadas ou, na falta delas, a edificação principal descrita no avaliando."""
    if caso.benfeitorias is not None:
        return list(caso.benfeitorias)
    av = caso.avaliando
    if av.area_construida is None or av.padrao is None or av.idade_aparente is None or av.estado is None:
        return []
    return [
        Benfeitoria(
            descricao="Edificação principal",
            area=av.area_construida,
            padrao=av.padrao,
            idade_aparente=av.idade_aparente,
            estado=av.estado,
        )
    ]
