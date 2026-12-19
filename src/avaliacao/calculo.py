"""Orquestra um caso completo: terreno e imóvel por fatores, evolutivo, conclusão, enquadramento e trilha."""

from __future__ import annotations

from dataclasses import dataclass, field

from avaliacao import dados, enquadramento, normas
from avaliacao.conclusao import Candidatos, Conclusao, concluir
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
from avaliacao.formato import numero
from avaliacao.geometria import calcular as calcular_geometria
from avaliacao.geometria import registrar as registrar_geometria
from avaliacao.modelos import Avaliando, Benfeitoria, Caso, PontuacaoInformada, Premissas, meses
from avaliacao.normas import Grau
from avaliacao.trilha import Trilha, hash_entradas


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


def _pontos(valor: int | None, item: int, metodo: str, trilha: Trilha) -> tuple[int, bool]:
    """Pontos do item e se vieram do avaliador (True) ou do padrão de 1 ponto (False)."""
    if valor is not None:
        return valor, True
    trilha.aviso(
        "PONTUACAO_NAO_INFORMADA",
        f"{metodo}: item {item} da Tabela 3 não informado pelo avaliador; adotado 1 ponto",
        fonte=normas.fonte("tabela_3"),
        metodo=metodo,
        item=item,
    )
    return 1, False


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
            "AMOSTRA_NAO_USADA",
            f"{metodo}: amostras marcadas para não usar: {', '.join(ignoradas)}",
            metodo=metodo,
            amostras=ignoradas,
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
    n_tabela = max(normas.tabelas().chauvenet.criticos)
    if san.n_inicial > n_tabela:
        trilha.aviso(
            "CHAUVENET_POR_FORMULA",
            f"{metodo}: mais de {n_tabela} dados; valor crítico calculado por z = Φ⁻¹(1 − 1/(4n))",
            fonte=normas.tabelas().chauvenet.fonte,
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
            f"{metodo}: unitário adotado {numero(campo.adotado)} fora do campo de arbítrio "
            f"[{numero(campo.inferior)}; {numero(campo.superior)}]"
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

    p1, inf1 = _pontos(pontuacao.caracterizacao_avaliando, 1, metodo, trilha)
    p3, inf3 = _pontos(pontuacao.identificacao_dados, 3, metodo, trilha)
    fund = enquadramento.fundamentacao_fatores(p1, est.n, p3, [h.conjunto for h in entram], (inf1, inf3))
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
        if campo == "esquina" and av.geometria is not None and len(av.geometria.frentes) > 1:
            continue  # a geometria já diz que o lote tem mais de uma frente
        if campo not in av.model_fields_set:
            trilha.aviso(
                "PADRAO_DO_AVALIANDO",
                f"Avaliando sem '{campo}' informado; adotado '{texto}' na homogeneização",
                campo=campo,
            )


def _registrar_cub(caso: Caso, trilha: Trilha) -> None:
    """De onde veio o CUB e se a competência está defasada em relação à data de referência (S2-02)."""
    cub = caso.cub
    if cub is None:
        return
    ordem = sorted(cub.valores.items(), key=lambda i: dados.PADROES.index(i[0].value))
    valores = {p.value: v for p, v in ordem}
    texto = ", ".join(f"R1-{p} {numero(v)}" for p, v in valores.items())
    serie = dados.serie_cub()
    if cub.da_serie():
        trilha.regra(
            "CUB",
            f"CUB-GO {cub.competencia} da série versionada: {texto} R$/m²",
            fonte=f"{serie.fonte} — {normas.fonte('cub')}",
            competencia=cub.competencia,
            valores=valores,
            conferido=serie.conferido,
            hash_serie=serie.hash,
        )
    else:
        na_serie = cub.competencia in serie.competencias
        trilha.aviso(
            "CUB_INFORMADO_NO_CASO",
            f"CUB {cub.competencia} escrito no caso ({texto} R$/m²)"
            + ("; difere da série versionada" if na_serie else "; competência fora da série versionada")
            + ": conferir no boletim do Sinduscon-GO",
            fonte=normas.fonte("cub"),
            competencia=cub.competencia,
            valores=valores,
            fonte_do_caso=cub.fonte,
        )
    mes = meses(cub.competencia)
    regra = normas.premissas_padrao().cub
    if mes is None:
        return
    ref = caso.data_referencia
    defasagem = ref.year * 12 + ref.month - mes
    if defasagem > regra.defasagem_maxima_meses:
        trilha.aviso(
            "CUB_DEFASADO",
            f"CUB de {cub.competencia}, {defasagem} meses antes da data de referência "
            f"(limite {regra.defasagem_maxima_meses}): usar a competência mais próxima",
            fonte=regra.fonte,
            defasagem_meses=defasagem,
        )


def avaliar(caso: Caso) -> ResultadoCaso:
    trilha = Trilha()
    av, p = caso.avaliando, caso.premissas
    res = ResultadoCaso(hash_entradas(caso, _presumidos(caso)), trilha=trilha)
    _avisar_premissas(caso, trilha)
    _registrar_cub(caso, trilha)
    for a in [*caso.amostras_terreno, *caso.amostras_imovel]:
        if a.aviso_coleta:
            trilha.aviso(
                "AVISO_DA_COLETA",
                f"Amostra {a.id}: {a.aviso_coleta}",
                fonte=normas.fonte("qualidade_coleta"),
                amostra=a.id,
                usar=a.usar,
            )
    if not caso.amostras_terreno and not caso.amostras_imovel:
        trilha.aviso("INSUFICIENTE", "Caso insuficiente: nenhuma amostra de mercado informada")
        return res
    _avisar_padroes_do_avaliando(av, trilha)

    geo = calcular_geometria(av)
    if geo is not None:
        registrar_geometria(geo, av, p, trilha)
    if caso.amostras_terreno:
        res.terreno = _tratar(
            "terreno",
            av.area_terreno,
            [homogeneizar_terreno(a, av, p, geo) for a in caso.amostras_terreno if a.usar],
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
        if fd_av <= 0 and caso.amostras_imovel:
            raise ValueError(
                "avaliando: fator de depreciação zero (valor residual 0 e idade igual ou acima da vida útil);"
                " o fator de conservação das amostras fica indefinido"
            )

    if caso.amostras_imovel:
        if av.area_construida is None:
            raise ValueError("há amostras de imóvel, mas o avaliando não tem área construída")
        res.imovel = _tratar(
            "imovel",
            av.area_construida,
            [homogeneizar_imovel(a, av, p, caso.cub, fd_av, geo) for a in caso.amostras_imovel if a.usar],
            [a.id for a in caso.amostras_imovel if not a.usar],
            caso.pontuacao_imovel,
            caso.unitario_adotado_imovel,
            trilha,
        )

    motivo_evolutivo = _evolutivo(caso, res)
    res.conclusao = concluir(
        _candidatos(caso, res, motivo_evolutivo),
        caso.metodo_adotado,
        caso.valor_referencia_sefaz,
        caso.bases_municipais,
        trilha,
    )
    return res


def _presumidos(caso: Caso) -> tuple[str, ...]:
    """Campos omitidos cujo padrão gera aviso: mudam o resultado, então entram no hash das entradas."""
    campos = [f"avaliando.{c}" for c in ("esquina", "topografia") if c not in caso.avaliando.model_fields_set]
    if "fator_comercializacao" not in caso.model_fields_set:
        campos.append("fator_comercializacao")
    return tuple(campos)


def _candidatos(caso: Caso, res: ResultadoCaso, motivo_evolutivo: str | None) -> Candidatos:
    """Valores que podem virar o valor adotado. Lote vago: o comparativo é o do terreno (QA-016).

    Lote vago é sem área construída e sem benfeitorias (REV-028), como no evolutivo: com benfeitorias, o valor
    do terreno sozinho não representa o imóvel.
    """
    lote_vago = caso.avaliando.area_construida is None and caso.benfeitorias is None
    base = res.terreno if lote_vago else res.imovel
    comparativo = None if base is None or base.insuficiente else base.valor
    if comparativo is not None:
        motivo_comp = None
    elif base is None:
        motivo_comp = "sem amostras utilizáveis"
    else:
        motivo_comp = f"{base.estimativa.n} amostra(s), abaixo do mínimo"
    evo = None if res.evolutivo is None else res.evolutivo.valor
    return Candidatos(comparativo, evo, motivo_comp, motivo_evolutivo)


def _avisar_premissas(caso: Caso, trilha: Trilha) -> None:
    """Premissa diferente do padrão das normas vai para a trilha, para o laudo justificar (QA-022)."""
    padrao = Premissas().model_dump(mode="json")
    atual = caso.premissas.model_dump(mode="json")
    alteradas = {k: v for k, v in atual.items() if v != padrao[k]}
    if alteradas:
        trilha.aviso(
            "PREMISSA_ALTERADA",
            "Premissas diferentes do padrão: " + ", ".join(sorted(alteradas)) + "; justificar no laudo",
            alteradas=alteradas,
        )


def _faltas_benfeitorias(caso: Caso) -> list[str]:
    if caso.benfeitorias is not None:
        return [] if caso.benfeitorias else ["benfeitorias"]
    av = caso.avaliando
    campos = (
        ("área construída", av.area_construida),
        ("padrão", av.padrao),
        ("idade aparente", av.idade_aparente),
        ("estado", av.estado),
    )
    faltam = [nome for nome, valor in campos if valor is None]
    return [f"benfeitorias ({', '.join(faltam)} do avaliando)"] if faltam else []


def _evolutivo(caso: Caso, res: ResultadoCaso) -> str | None:
    """Calcula o evolutivo quando possível; devolve o motivo de não calcular, ou None."""
    trilha, p = res.trilha, caso.premissas
    if caso.avaliando.area_construida is None and caso.benfeitorias is None:
        trilha.aviso(
            "EVOLUTIVO_NAO_CALCULADO",
            "Método evolutivo não se aplica: lote vago, sem benfeitorias",
            fonte=normas.fonte("evolutivo"),
        )
        return "lote vago, sem benfeitorias"
    benf = benfeitorias_do_caso(caso)
    faltam = [
        nome
        for nome, ok in (
            ("valor do terreno", res.terreno is not None and not res.terreno.insuficiente),
            ("CUB", caso.cub is not None),
        )
        if not ok
    ] + _faltas_benfeitorias(caso)
    if faltam or res.terreno is None or caso.cub is None:
        texto = "Método evolutivo não calculado; falta: " + ", ".join(faltam)
        informado = "fator_comercializacao" in caso.model_fields_set
        if informado:
            texto += ". O fator de comercialização informado não foi usado"
        trilha.aviso("EVOLUTIVO_NAO_CALCULADO", texto, fc_informado=informado)
        return ", ".join(faltam)
    ev = evolutivo(
        res.terreno.valor,
        benf,
        caso.cub,
        p,
        outras=caso.outras_benfeitorias,
        fator_comercializacao=caso.fator_comercializacao,
    )
    res.evolutivo = ev
    for b in ev.benfeitorias if caso.benfeitorias is not None else ():
        if b.depreciacao.idade_limitada:
            trilha.aviso("DECISAO_DO_MOTOR", f"{b.descricao}: idade acima da vida útil; depreciação limitada")
    trilha.regra(
        "EVOLUTIVO",
        "VI = (VT + CB) × FC",
        fonte=normas.fonte("evolutivo"),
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
        trilha.aviso("FC_ARBITRADO", texto, fonte=normas.fonte("evolutivo"), fc_observado=observado)
    return None


def benfeitorias_do_caso(caso: Caso) -> list[Benfeitoria]:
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
