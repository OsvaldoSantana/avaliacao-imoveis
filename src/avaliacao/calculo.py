"""Orquestra um caso completo: terreno e imóvel por fatores, evolutivo, conclusão, enquadramento e trilha."""

from __future__ import annotations

from dataclasses import dataclass, field

from avaliacao import enquadramento, normas
from avaliacao.conclusao import Conclusao, concluir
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
    registrar_avisos,
)
from avaliacao.modelos import Avaliando, Benfeitoria, Caso, PontuacaoInformada
from avaliacao.normas import Grau
from avaliacao.trilha import Trilha, hash_entradas

FONTE_FATORES = "NBR 14653-2:2011, tratamento por fatores"
FONTE_EVOLUTIVO = "NBR 14653-2:2011, método evolutivo"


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
    insuficiente: bool

    @property
    def unitario(self) -> float:
        return self.campo.adotado

    @property
    def valor(self) -> float:
        return self.unitario * self.area_base


@dataclass
class ResultadoCaso:
    hash_entradas: str
    terreno: ResultadoFatores | None = None
    imovel: ResultadoFatores | None = None
    evolutivo: ResultadoEvolutivo | None = None
    conclusao: Conclusao | None = None
    trilha: Trilha = field(default_factory=Trilha)

    @property
    def divergencia_metodos(self) -> float | None:
        """(evolutivo − comparativo) / comparativo."""
        return None if self.conclusao is None else self.conclusao.divergencia_metodos


def _pontos(valor: int | None, item: int, metodo: str, trilha: Trilha) -> int:
    if valor is not None:
        return valor
    trilha.aviso(
        "PONTUACAO_NAO_INFORMADA",
        f"{metodo}: item {item} da Tabela 3 não informado pelo avaliador; adotado 1 ponto",
        fonte="NBR 14653-2:2011, Tabela 3",
        metodo=metodo,
        item=item,
    )
    return 1


def _tratar(  # noqa: PLR0917 - função interna, chamada só por avaliar()
    metodo: str,
    area_base: float,
    homogeneizadas: list[AmostraHomogeneizada],
    ignoradas: list[str],
    pontuacao: PontuacaoInformada,
    adotado: float | None,
    trilha: Trilha,
) -> ResultadoFatores | None:
    for h in homogeneizadas:
        registrar_avisos(h, metodo, trilha)
    if ignoradas:
        trilha.aviso(
            "AMOSTRA_NAO_USADA", "Amostras marcadas para não usar", metodo=metodo, amostras=ignoradas
        )
    minimo = normas.nbr().amostras_minimas
    if not homogeneizadas:
        trilha.aviso(
            "INSUFICIENTE",
            f"{metodo}: insuficiente — nenhuma amostra válida para estimar o valor",
            fonte=minimo.fonte,
            metodo=metodo,
        )
        return None

    san = sanear_chauvenet({h.id: h.unitario_homogeneizado for h in homogeneizadas})
    trilha.regra(
        "SANEAMENTO_CHAUVENET",
        "Critério de Chauvenet aplicado uma vez, com média e desvio de todas as amostras válidas",
        fonte=normas.tabelas().chauvenet.fonte,
        metodo=metodo,
        n=san.n_inicial,
        critico=san.critico,
        excluidas=list(san.excluidas),
    )
    if san.n_inicial > max(normas.tabelas().chauvenet.criticos):
        trilha.aviso(
            "CHAUVENET_POR_FORMULA",
            f"{metodo}: mais de 30 dados; valor crítico calculado por z = Φ⁻¹(1 − 1/(4n))",
            metodo=metodo,
            critico=san.critico,
        )
    entram = [h for h in homogeneizadas if h.id not in san.excluidas]
    est = estimar([h.unitario_homogeneizado for h in entram])
    insuficiente = est.n < minimo.minimo
    if insuficiente:
        trilha.aviso(
            "INSUFICIENTE",
            f"{metodo}: insuficiente — {est.n} amostra(s) no cálculo; o mínimo é {minimo.minimo}",
            fonte=minimo.fonte,
            metodo=metodo,
            n=est.n,
        )

    campo = campo_arbitrio(est.media, adotado)
    if not campo.dentro:
        raise ValueError(
            f"{metodo}: unitário adotado {campo.adotado:.2f} fora do campo de arbítrio "
            f"[{campo.inferior:.2f}; {campo.superior:.2f}]"
        )
    if not campo.usou_central:
        trilha.aviso(
            "CAMPO_ARBITRIO",
            f"{metodo}: unitário adotado diferente da estimativa central; o laudo deve justificar",
            fonte=normas.nbr().campo_arbitrio.fonte,
            metodo=metodo,
            central=campo.central,
            adotado=campo.adotado,
        )

    fund = enquadramento.fundamentacao_fatores(
        _pontos(pontuacao.caracterizacao_avaliando, 1, metodo, trilha),
        est.n,
        _pontos(pontuacao.identificacao_dados, 3, metodo, trilha),
        [h.conjunto for h in entram],
    )
    prec = None if insuficiente else enquadramento.precisao(est.amplitude_relativa)
    trilha.regra(
        "ENQUADRAMENTO",
        "Graus de fundamentação (Tabelas 3 e 4) e precisão (Tabela 5)",
        fonte=normas.nbr().fatores.fonte,
        metodo=metodo,
        itens={str(k): v for k, v in fund.itens.items()},
        total=fund.total,
        fundamentacao=fund.grau,
        precisao=prec,
        motivos=list(fund.motivos),
        explicacoes={str(k): v for k, v in fund.explicacoes.items()},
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
        insuficiente,
    )


def _avisar_padroes_do_avaliando(av: Avaliando, trilha: Trilha) -> None:
    for campo, texto in (("esquina", "meio de quadra"), ("topografia", "plano")):
        if campo not in av.model_fields_set:
            trilha.aviso(
                "PADRAO_DO_AVALIANDO",
                f"Avaliando sem '{campo}' informado; adotado '{texto}' na homogeneização",
                campo=campo,
            )


def avaliar(caso: Caso) -> ResultadoCaso:
    trilha = Trilha()
    av, p = caso.avaliando, caso.premissas
    res = ResultadoCaso(hash_entradas(caso), trilha=trilha)
    if not caso.amostras_terreno and not caso.amostras_imovel:
        trilha.aviso("INSUFICIENTE", "Caso insuficiente: nenhuma amostra de mercado informada")
        return res
    _avisar_padroes_do_avaliando(av, trilha)

    if caso.amostras_terreno:
        res.terreno = _tratar(
            "terreno",
            av.area_terreno,
            [homogeneizar_terreno(a, av, p) for a in caso.amostras_terreno if a.usar],
            [a.id for a in caso.amostras_terreno if not a.usar],
            caso.pontuacao_terreno,
            caso.unitario_adotado_terreno,
            trilha,
        )

    fd_av: float | None = None
    if av.idade_aparente is not None and av.estado is not None:
        dep = ross_heidecke(av.idade_aparente, p.vida_util_anos, av.estado, p.valor_residual)
        if dep.idade_limitada:
            trilha.aviso("DECISAO_DO_MOTOR", "Avaliando: idade acima da vida útil; depreciação limitada")
        fd_av = dep.fator

    if caso.amostras_imovel:
        if av.area_construida is None:
            raise ValueError("há amostras de imóvel, mas o avaliando não tem área construída")
        res.imovel = _tratar(
            "imovel",
            av.area_construida,
            [homogeneizar_imovel(a, av, p, caso.cub, fd_av) for a in caso.amostras_imovel if a.usar],
            [a.id for a in caso.amostras_imovel if not a.usar],
            caso.pontuacao_imovel,
            caso.unitario_adotado_imovel,
            trilha,
        )

    _evolutivo(caso, res)
    comparativo = None if res.imovel is None or res.imovel.insuficiente else res.imovel.valor
    res.conclusao = concluir(
        comparativo,
        None if res.evolutivo is None else res.evolutivo.valor,
        caso.metodo_adotado,
        caso.valor_referencia_sefaz,
        caso.bases_municipais,
        trilha,
    )
    return res


def _evolutivo(caso: Caso, res: ResultadoCaso) -> None:
    trilha, p = res.trilha, caso.premissas
    benf = _benfeitorias(caso)
    faltam = [
        nome
        for nome, ok in (
            ("valor do terreno", res.terreno is not None and not res.terreno.insuficiente),
            ("CUB", caso.cub is not None),
            ("benfeitorias (área, padrão, idade e estado)", bool(benf)),
        )
        if not ok
    ]
    if faltam or res.terreno is None or caso.cub is None:
        trilha.aviso(
            "EVOLUTIVO_NAO_CALCULADO",
            "Método evolutivo não calculado; falta: " + ", ".join(faltam),
            fc_informado="fator_comercializacao" in caso.model_fields_set,
        )
        return
    ev = evolutivo(
        res.terreno.valor,
        benf,
        caso.cub,
        p,
        outras=caso.outras_benfeitorias,
        fator_comercializacao=caso.fator_comercializacao,
    )
    res.evolutivo = ev
    for b in ev.benfeitorias:
        if b.depreciacao.idade_limitada:
            trilha.aviso("DECISAO_DO_MOTOR", f"{b.descricao}: idade acima da vida útil; depreciação limitada")
    trilha.regra(
        "EVOLUTIVO",
        "VI = (VT + CB) × FC",
        fonte=FONTE_EVOLUTIVO,
        vt=ev.valor_terreno,
        cb=ev.custo_benfeitorias,
        fc=ev.fator_comercializacao,
        vi=ev.valor,
        cub_competencia=caso.cub.competencia,
    )
    if "fator_comercializacao" not in caso.model_fields_set:
        observado = None
        if res.imovel is not None and not res.imovel.insuficiente:
            observado = res.imovel.valor / (ev.valor_terreno + ev.custo_benfeitorias)
        texto = "FC arbitrado em 1,00 (conta 1 ponto no item 3 do evolutivo)"
        if observado is not None:
            texto += f"; FC observado no mercado: {observado:.3f}".replace(".", ",")
        trilha.aviso("FC_ARBITRADO", texto, fonte=FONTE_EVOLUTIVO, fc_observado=observado)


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
