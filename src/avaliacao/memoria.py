"""Memória de cálculo em Excel com fórmulas vivas (S2-04, RF08).

Entradas do caso e parâmetros das normas entram como valores; tudo o que o motor calcula entra como fórmula,
para o revisor refazer a conta na planilha e conferir com o `resultado.json`. Nenhum número normativo é
escrito aqui: os parâmetros vêm dos YAML e ficam na aba Normas, de onde as fórmulas os leem.

`gerar` devolve a pasta de trabalho e o mapa grandeza → célula, que os testes usam para conferir a planilha
recalculada no LibreOffice com o motor.
"""

from __future__ import annotations

import json
from collections.abc import Callable
from dataclasses import dataclass, field

from openpyxl import Workbook
from openpyxl.cell.cell import Cell, MergedCell
from openpyxl.comments import Comment
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.worksheet import Worksheet

from avaliacao import dados, normas
from avaliacao.calculo import ResultadoCaso, ResultadoFatores, benfeitorias_do_caso
from avaliacao.estatistica import _DESVIO_DESPREZIVEL as DESVIO_DESPREZIVEL  # pyright: ignore[reportPrivateUsage]
from avaliacao.fatores import AmostraHomogeneizada
from avaliacao.geometria import TOLERANCIA, calcular
from avaliacao.modelos import AmostraImovel, AmostraTerreno, Caso, Natureza, Padrao
from avaliacao.saida import hash_resultado

ABAS = ("Caso", "Terreno", "Imovel", "Evolutivo", "Enquadramento", "Conclusao", "Normas", "Trilha")
FONTE = "Arial"
NEGRITO = Font(name=FONTE, bold=True)
TITULO = Font(name=FONTE, bold=True, size=13)
NORMAL = Font(name=FONTE)
ENTRADA = Font(name=FONTE, color="0000FF")
CABECALHO = PatternFill("solid", fgColor="DDE4EE")

Valor = str | float | int | bool | None
"""O que uma célula recebe: valor de entrada ou fórmula (texto que começa com '=')."""


class _Texto(str):
    """Texto vindo do caso ou do CSV: gravado como texto mesmo começando com '=' (QA-032)."""

    __slots__ = ()


def _texto(cel: Cell | MergedCell, valor: str) -> None:
    assert isinstance(cel, Cell)  # a memória não mescla células
    cel.value = valor
    cel.data_type = "s"


Mapa = dict[str, tuple[str, str]]
"""Grandeza (mesmas chaves da fixture de referência) → (aba, célula)."""


def _ref(aba: str, celula: str) -> str:
    col = "".join(c for c in celula if c.isalpha())
    lin = "".join(c for c in celula if c.isdigit())
    return f"{aba}!${col}${lin}"


@dataclass
class _Folha:
    ws: Worksheet
    mapa: Mapa
    linha: int = 1

    @property
    def nome(self) -> str:
        return self.ws.title

    def titulo(self, texto: str) -> None:
        cel = self.ws.cell(self.linha, 1)
        _texto(cel, texto)
        cel.font = TITULO
        self.linha += 2

    def secao(self, texto: str) -> None:
        self.linha += 1
        cel = self.ws.cell(self.linha, 1)
        _texto(cel, texto)
        cel.font = NEGRITO
        self.linha += 1

    def campo(
        self,
        rotulo: str,
        valor: Valor,
        *,
        chave: str | None = None,
        fonte: str | None = None,
        formato: str | None = None,
    ) -> str:
        """Escreve rótulo e valor (ou fórmula) na linha atual; devolve a referência absoluta da célula."""
        rot = self.ws.cell(self.linha, 1)
        _texto(rot, rotulo)
        rot.font = NORMAL
        c = self.ws.cell(self.linha, 2, valor)
        if isinstance(valor, _Texto):
            _texto(c, valor)
        c.font = NORMAL if isinstance(valor, str) and valor.startswith("=") else ENTRADA
        if formato:
            c.number_format = formato
        if fonte:
            fc = self.ws.cell(self.linha, 3)
            _texto(fc, fonte)
            fc.font = NORMAL
        ref = _ref(self.nome, c.coordinate)
        if chave:
            self.mapa[chave] = (self.nome, c.coordinate)
        self.linha += 1
        return ref


@dataclass
class _Normas:
    """Aba Normas: parâmetros usados, com a fonte. As fórmulas das outras abas leem daqui."""

    folha: _Folha
    refs: dict[str, str] = field(default_factory=dict[str, str])
    heidecke: str = ""
    chauvenet: str = ""
    chauvenet_min: str = ""
    chauvenet_max: str = ""
    topografia: str = ""

    def __getitem__(self, chave: str) -> str:
        return self.refs[chave]


def _normas(f: _Folha, caso: Caso) -> _Normas:
    n = _Normas(f)
    p, padrao = caso.premissas, normas.premissas_padrao()
    nbr, tab, geo = normas.nbr(), normas.tabelas(), normas.geometria()
    f.titulo("Parâmetros usados no cálculo (lidos dos YAML de src/avaliacao/normas, com a fonte)")
    f.ws.cell(f.linha, 1, "Parâmetro").font = NEGRITO
    f.ws.cell(f.linha, 2, "Valor").font = NEGRITO
    f.ws.cell(f.linha, 3, "Fonte").font = NEGRITO
    f.linha += 1
    alterada = "alterada no caso; justificar no laudo"
    fonte_p = padrao.fonte

    def premissa(chave: str, rotulo: str, valor: float, original: float) -> None:
        n.refs[chave] = f.campo(rotulo, valor, fonte=fonte_p if valor == original else alterada)

    premissa("bdi", "BDI", p.bdi, padrao.bdi)
    premissa("vida", "Vida útil (anos)", p.vida_util_anos, padrao.vida_util_anos)
    premissa("residual", "Valor residual", p.valor_residual, padrao.valor_residual)
    premissa("oferta", "Fator de oferta", p.fator_oferta, padrao.fator_oferta)
    premissa("esquina", "Coeficiente de esquina ou frentes múltiplas", p.coeficiente_esquina,
             padrao.coeficiente_esquina)  # fmt: skip
    premissa("lim_area", "Fator de área: limite da diferença", p.limite_diferenca_area,
             padrao.fator_area.limite_diferenca)  # fmt: skip
    premissa("exp_area_1", "Fator de área: expoente até o limite", p.expoente_area_ate_limite,
             padrao.fator_area.expoente_ate_limite)  # fmt: skip
    premissa("exp_area_2", "Fator de área: expoente acima do limite", p.expoente_area_acima_limite,
             padrao.fator_area.expoente_acima_limite)  # fmt: skip
    premissa("exp_testada", "Fator de testada: expoente", p.expoente_testada, padrao.expoente_testada)
    n.refs["tolerancia"] = f.campo(
        "Tolerância nos limites", TOLERANCIA, fonte=normas.fonte("regra_do_projeto")
    )
    n.refs["desprezivel"] = f.campo(
        "Desvio desprezível (fração da média)", DESVIO_DESPREZIVEL, fonte=normas.fonte("regra_do_projeto")
    )
    n.refs["confianca"] = f.campo(
        "Nível de confiança", nbr.precisao.nivel_confianca, fonte=nbr.precisao.fonte
    )
    a = nbr.precisao.amplitude_maxima
    n.refs["prec_3"] = f.campo("Amplitude máxima do IC, grau III", a.grau_3, fonte=nbr.precisao.fonte)
    n.refs["prec_2"] = f.campo("Amplitude máxima do IC, grau II", a.grau_2, fonte=nbr.precisao.fonte)
    n.refs["prec_1"] = f.campo("Amplitude máxima do IC, grau I", a.grau_1, fonte=nbr.precisao.fonte)
    n.refs["campo"] = f.campo(
        "Campo de arbítrio (amplitude)", nbr.campo_arbitrio.amplitude, fonte=nbr.campo_arbitrio.fonte
    )
    n.refs["arred_lim"] = f.campo(
        "Arredondamento: limite em relação ao calculado",
        nbr.arredondamento.limite,
        fonte=nbr.arredondamento.fonte,
    )
    n.refs["arred_passo"] = f.campo("Arredondamento: passo", padrao.arredondamento_valor, fonte=fonte_p)
    n.refs["lim_div"] = f.campo(
        "Divergência máxima entre métodos", padrao.limite_divergencia_metodos, fonte=fonte_p
    )
    am = nbr.amostras_minimas
    n.refs["amostras_min"] = f.campo("Amostras mínimas por método", am.minimo, fonte=am.fonte)
    fat = nbr.fatores
    for g, q in (("3", fat.quantidade_minima.grau_3), ("2", fat.quantidade_minima.grau_2),
                 ("1", fat.quantidade_minima.grau_1)):  # fmt: skip
        n.refs[f"qtd_{g}"] = f.campo(f"Tabela 3, item 2: dados para {g} pontos", q, fonte=fat.fonte)
    for g, (a, b) in (("3", fat.intervalo_conjunto.grau_3), ("2", fat.intervalo_conjunto.grau_2),
                      ("1", fat.intervalo_conjunto.grau_1)):  # fmt: skip
        n.refs[f"int_{g}_min"] = f.campo(
            f"Tabela 3, item 4: conjunto mínimo para {g} pontos", a, fonte=fat.fonte
        )
        n.refs[f"int_{g}_max"] = f.campo(
            f"Tabela 3, item 4: conjunto máximo para {g} pontos", b, fonte=fat.fonte
        )
    for g, nivel, ex in (("III", 3, fat.enquadramento.grau_3), ("II", 2, fat.enquadramento.grau_2),
                         ("I", 1, fat.enquadramento.grau_1)):  # fmt: skip
        n.refs[f"t4_{g}_pontos"] = f.campo(
            f"Tabela 4, grau {g}: pontos mínimos", ex.pontos_minimos, fonte=fat.fonte
        )
        for item in (1, 2, 3, 4):
            minimo = nivel if item in ex.itens_obrigatorios_no_grau else ex.demais_no_minimo
            n.refs[f"t4_{g}_{item}"] = f.campo(
                f"Tabela 4, grau {g}: mínimo do item {item}", minimo, fonte=fat.fonte
            )
    n.refs["prof_min"] = f.campo(
        "Profundidade mínima (m)", geo.profundidade.minima, fonte=geo.profundidade.fonte
    )
    n.refs["prof_max"] = f.campo(
        "Profundidade máxima (m)", geo.profundidade.maxima, fonte=geo.profundidade.fonte
    )
    n.refs["prof_exp"] = f.campo(
        "Profundidade: expoente", geo.profundidade.expoente, fonte=geo.profundidade.fonte
    )

    # Tabelas para PROCV, em colunas à direita
    ws = f.ws
    ws.cell(1, 5, "Heidecke (estado → depreciação %)").font = NEGRITO
    estados = sorted(tab.heidecke.estados.items())
    for i, (estado, e) in enumerate(estados):
        ws.cell(2 + i, 5, estado)
        ws.cell(2 + i, 6, e.percentual).font = ENTRADA
    n.heidecke = f"Normas!$E$2:$F${1 + len(estados)}"
    ws.cell(2 + len(estados), 5, tab.heidecke.fonte).font = NORMAL
    ws.cell(1, 8, "Chauvenet (n → d/s crítico)").font = NEGRITO
    criticos = sorted(tab.chauvenet.criticos.items())
    for i, (qtd, crit) in enumerate(criticos):
        ws.cell(2 + i, 8, qtd)
        ws.cell(2 + i, 9, crit).font = ENTRADA
    n.chauvenet = f"Normas!$H$2:$I${1 + len(criticos)}"
    n.chauvenet_min = "Normas!$H$2"
    n.chauvenet_max = f"Normas!$H${1 + len(criticos)}"
    ws.cell(2 + len(criticos), 8, tab.chauvenet.fonte).font = NORMAL
    ws.cell(1, 11, "Topografia (situação → coeficiente)").font = NEGRITO
    topo = list(p.topografia.items())
    for i, (nome, coef) in enumerate(topo):
        ws.cell(2 + i, 11, nome.value)
        ws.cell(2 + i, 12, coef).font = ENTRADA
    n.topografia = f"Normas!$K$2:$L${1 + len(topo)}"
    ws.cell(2 + len(topo), 11, fonte_p).font = NORMAL
    return n


def _cp(x: str, nm: _Normas) -> str:
    """Coeficiente de profundidade em fórmula: 1 no intervalo, expoente fora (normas/geometria_lote.yaml)."""
    mi, ma, e, tol = nm["prof_min"], nm["prof_max"], nm["prof_exp"], nm["tolerancia"]
    return f"IF({x}<{mi}*(1-{tol}),({x}/{mi})^{e},IF({x}>{ma}*(1+{tol}),({ma}/{x})^{e},1))"


@dataclass
class _Caso:
    refs: dict[str, str] = field(default_factory=dict[str, str])
    cub: str = ""

    def __getitem__(self, chave: str) -> str:
        return self.refs[chave]

    def get(self, chave: str) -> str | None:
        return self.refs.get(chave)


def _heidecke(estado: str, nm: _Normas) -> str:
    return f"VLOOKUP({estado},{nm.heidecke},2,FALSE)/100"


def _aba_caso(f: _Folha, caso: Caso, res: ResultadoCaso, nm: _Normas) -> _Caso:
    c = _Caso()
    av = caso.avaliando
    f.titulo(f"Memória de cálculo — caso {caso.id}")
    f.campo("Data de referência", caso.data_referencia.isoformat())
    f.secao("Rastreabilidade (iguais aos do resultado.json)")
    f.campo("hash_entradas", res.hash_entradas, chave="hash_entradas")
    f.campo("hash_resultado", hash_resultado(res), chave="hash_resultado")
    f.campo("hash_normas", normas.hash_normas(), chave="hash_normas")
    if caso.cub is not None and caso.cub.da_serie():
        f.campo("hash da série do CUB", dados.serie_cub().hash)

    f.secao("Avaliando")
    c.refs["area_terreno"] = f.campo("Área do terreno (m²)", av.area_terreno)
    if av.area_construida is not None:
        c.refs["area_construida"] = f.campo("Área construída (m²)", av.area_construida)
    c.refs["esquina_informada"] = f.campo("Esquina (informado)", av.esquina)
    c.refs["topografia"] = f.campo("Topografia", av.topografia.value)
    c.refs["coef_topografia"] = f.campo(
        "Coeficiente de topografia", f"=VLOOKUP({c['topografia']},{nm.topografia},2,FALSE)"
    )
    if av.indice_local is not None:
        c.refs["indice_local"] = f.campo("Índice de localização", av.indice_local)

    geo = calcular(av)
    if geo is None:
        c.refs["esquina"] = c["esquina_informada"]
        if av.testada is not None:
            c.refs["testada"] = f.campo("Testada (m)", av.testada)
    else:
        assert av.geometria is not None
        f.secao("Geometria do lote (frentes)")
        refs_seg: list[str] = []
        for frente in av.geometria.frentes:
            for i, seg in enumerate(frente.segmentos, start=1):
                ref = f.campo(
                    f"{frente.via} — segmento {i} (m)" + (" [principal]" if frente.principal else ""), seg
                )
                if frente is av.geometria.principal:
                    refs_seg.append(ref)
        c.refs["frentes"] = f.campo("Número de frentes", len(av.geometria.frentes))
        c.refs["testada"] = f.campo(
            "Testada equivalente (m)", f"=SUM({','.join(refs_seg)})", chave="geometria.testada",
            fonte=normas.geometria().equivalencia.fonte,
        )  # fmt: skip
        c.refs["profundidade"] = f.campo(
            "Profundidade equivalente (m)",
            f"={c['area_terreno']}/{c['testada']}",
            chave="geometria.profundidade",
        )
        c.refs["cp"] = f.campo(
            "Coeficiente de profundidade",
            f"={_cp(c['profundidade'], nm)}",
            chave="geometria.coef_profundidade",
        )
        c.refs["esquina"] = f.campo(
            "Esquina ou frentes múltiplas (um só fator)",
            f"=OR({c['esquina_informada']},{c['frentes']}>1)",
            fonte=normas.geometria().frentes.fonte,
        )
        if geo.fator_forma is not None:
            c.refs["forma"] = f.campo(
                "Coeficiente de forma", geo.fator_forma, fonte=normas.geometria().forma.fonte
            )

    if caso.cub is not None:
        f.secao(f"CUB {caso.cub.competencia} (R$/m²) — {caso.cub.fonte}")
        inicio = f.linha
        for padrao in (Padrao.BAIXO, Padrao.NORMAL, Padrao.ALTO):
            if padrao in caso.cub.valores:
                f.ws.cell(f.linha, 1, padrao.value)
                f.ws.cell(f.linha, 2, caso.cub.valores[padrao]).font = ENTRADA
                f.linha += 1
        c.cub = f"Caso!$A${inicio}:$B${f.linha - 1}"

    if av.idade_aparente is not None and av.estado is not None:
        f.secao("Depreciação do avaliando (Ross-Heidecke)")
        idade = f.campo("Idade aparente (anos)", av.idade_aparente)
        estado = f.campo("Estado de conservação", av.estado.value)
        x = f.campo(
            "Idade relativa x", f"=MIN({idade}/{nm['vida']},1)", chave="avaliando.depreciacao.idade_relativa"
        )
        ross = f.campo("Ross ½(x + x²)", f"=0.5*({x}+{x}^2)", chave="avaliando.depreciacao.ross")
        heid = f.campo("Heidecke", f"={_heidecke(estado, nm)}", chave="avaliando.depreciacao.heidecke")
        k = f.campo(
            "K = Ross + (1 − Ross)·Heidecke", f"={ross}+(1-{ross})*{heid}", chave="avaliando.depreciacao.k"
        )
        c.refs["fd"] = f.campo(
            "Fd = 1 − (1 − R)·K", f"=1-(1-{nm['residual']})*{k}", chave="avaliando.depreciacao.fator"
        )
    if av.padrao is not None and caso.cub is not None:
        c.refs["cub_padrao"] = f.campo(
            f"CUB do padrão {av.padrao.value}", f'=VLOOKUP("{av.padrao.value}",{c.cub},2,FALSE)'
        )
    return c


# ---------------------------------------------------------------- tratamento por fatores


@dataclass
class _Coluna:
    titulo: str
    chave: str | None
    formula: Callable[[int], Valor]
    formato: str | None = None


def _escrever_tabela(f: _Folha, metodo: str, colunas: list[_Coluna], linhas: list[str]) -> dict[str, str]:
    """Cabeçalho e uma linha por amostra; devolve título → letra da coluna."""
    letras: dict[str, str] = {}
    for j, col in enumerate(colunas, start=1):
        cel = f.ws.cell(f.linha, j, col.titulo)
        cel.font = NEGRITO
        cel.fill = CABECALHO
        cel.alignment = Alignment(wrap_text=True, vertical="top")
        letras[col.titulo] = get_column_letter(j)
    f.linha += 1
    for id_ in linhas:
        for j, col in enumerate(colunas, start=1):
            valor = col.formula(f.linha)
            cel = f.ws.cell(f.linha, j, valor)
            if isinstance(valor, _Texto):
                _texto(cel, valor)
            cel.font = NORMAL if isinstance(valor, str) and valor.startswith("=") else ENTRADA
            if col.formato:
                cel.number_format = col.formato
            if col.chave:
                f.mapa[f"{metodo}.amostra.{id_}.{col.chave}"] = (f.nome, cel.coordinate)
        f.linha += 1
    return letras


def _neutro(motivo: str) -> str:
    return "=1"  # o motivo vai no comentário da célula


def _bloco_estatistico(
    f: _Folha,
    metodo: str,
    nm: _Normas,
    homog: str,
    razao: str,
    entra: str,
    conjunto: str,
    primeira: int,
    ultima: int,
    area_base: str,
    adotado: float | None,
) -> dict[str, str]:
    def rng(col: str) -> str:
        return f"{f.nome}!${col}${primeira}:${col}${ultima}"

    s, u = rng(homog), rng(entra)
    r: dict[str, str] = {}
    f.secao("Saneamento pelo critério de Chauvenet (uma aplicação, média e desvio de todas as amostras)")
    n0 = f.campo("Amostras válidas", f"=COUNT({s})", chave=f"{metodo}.saneamento.n_inicial")
    m0 = f.campo("Média homogeneizada", f"=AVERAGE({s})", chave=f"{metodo}.saneamento.media_inicial")
    d0 = f.campo("Desvio-padrão", f'=IF({n0}>=2,STDEV({s}),"")', chave=f"{metodo}.saneamento.desvio_inicial")
    crit = f.campo(
        "d/s crítico",
        f'=IF({n0}<{nm.chauvenet_min},"",IF({n0}>{nm.chauvenet_max},NORMSINV(1-1/(4*{n0})),'
        f"VLOOKUP({n0},{nm.chauvenet},2,FALSE)))",
        chave=f"{metodo}.saneamento.critico",
        fonte=normas.tabelas().chauvenet.fonte,
    )
    for lin in range(primeira, ultima + 1):
        f.ws[f"{razao}{lin}"] = (
            f'=IF({d0}="","",IF({d0}<={nm["desprezivel"]}*ABS({m0}),"",ABS({homog}{lin}-{m0})/{d0}))'
        )
        f.ws[f"{entra}{lin}"] = f'=IF({crit}="",1,IF({razao}{lin}="",1,IF({razao}{lin}>{crit},0,1)))'

    f.secao("Estimativa (amostras que entram) e intervalo de confiança")
    n = f.campo("Amostras após o saneamento (n)", f"=SUM({u})", chave=f"{metodo}.estimativa.n")
    m = f.campo(
        "Média saneada (estimativa central)", f"=SUMPRODUCT({u},{s})/{n}", chave=f"{metodo}.estimativa.media"
    )
    bruto = f.campo("Desvio-padrão (cálculo)", f'=IF({n}<2,"",SQRT(SUMPRODUCT({u},({s}-{m})^2)/({n}-1)))')
    d = f.campo(
        "Desvio-padrão",
        f'=IF({bruto}="","",IF({bruto}<={nm["desprezivel"]}*ABS({m}),0,{bruto}))',
        chave=f"{metodo}.estimativa.desvio",
    )
    f.campo("Coeficiente de variação", f'=IF({d}="","",{d}/{m})', chave=f"{metodo}.estimativa.coef_variacao")
    t = f.campo(
        "t de Student (bicaudal)",
        f'=IF({n}<2,"",TINV(1-{nm["confianca"]},{n}-1))',
        chave=f"{metodo}.estimativa.t_student",
    )
    inf = f.campo(
        "IC: limite inferior",
        f'=IF({t}="","",{m}-{t}*{d}/SQRT({n}))',
        chave=f"{metodo}.estimativa.ic_inferior",
    )
    sup = f.campo(
        "IC: limite superior",
        f'=IF({t}="","",{m}+{t}*{d}/SQRT({n}))',
        chave=f"{metodo}.estimativa.ic_superior",
    )
    amp = f.campo(
        "Amplitude do IC / estimativa central",
        f'=IF({t}="","",({sup}-{inf})/{m})',
        chave=f"{metodo}.estimativa.amplitude_relativa",
    )
    tol = nm["tolerancia"]
    r["n"] = n
    r["conjunto"] = rng(conjunto)
    r["entra"] = u
    r["suficiente"] = f.campo(
        "Amostras suficientes (n ≥ mínimo)",
        f"={n}>={nm['amostras_min']}",
        fonte=normas.nbr().amostras_minimas.fonte,
    )
    r["precisao"] = f.campo(
        "Grau de precisão",
        f'=IF(NOT({r["suficiente"]}),"sem grau",IF({amp}="","sem grau",IF({amp}<={nm["prec_3"]}+{tol},"III",'
        f'IF({amp}<={nm["prec_2"]}+{tol},"II",IF({amp}<={nm["prec_1"]}+{tol},"I","sem grau")))))',
        chave=f"{metodo}.precisao",
        fonte=normas.nbr().precisao.fonte,
    )
    f.secao("Campo de arbítrio e resultado")
    ci = f.campo("Campo de arbítrio: inferior", f"={m}*(1-{nm['campo']})", chave=f"{metodo}.campo.inferior")
    cs = f.campo("Campo de arbítrio: superior", f"={m}*(1+{nm['campo']})", chave=f"{metodo}.campo.superior")
    adot = f.campo("Unitário adotado pelo avaliador (em branco = central)", adotado)
    unit = f.campo("Unitário final (R$/m²)", f'=IF({adot}="",{m},{adot})', chave=f"{metodo}.unitario")
    f.campo("Adotado dentro do campo de arbítrio", f"=AND({unit}>={ci},{unit}<={cs})")
    r["valor"] = f.campo("VALOR RESULTANTE (R$)", f"={unit}*{area_base}", chave=f"{metodo}.valor")
    f.ws[r["valor"].split("!")[1].replace("$", "")].font = NEGRITO
    return r


def _comentar_neutros(f: _Folha, letras: dict[str, str], lin: int, h: AmostraHomogeneizada) -> None:
    for nome in (*h.neutralizados, *h.neutralizados_avaliando):
        letra = letras.get(f"f {nome}")
        if letra:
            origem = "na amostra" if nome in h.neutralizados else "no avaliando"
            f.ws[f"{letra}{lin}"].comment = Comment(f"Fator neutralizado (1,00): sem dado {origem}", "motor")


def _aba_terreno(f: _Folha, caso: Caso, r: ResultadoFatores, nm: _Normas, c: _Caso) -> dict[str, str]:
    amostras = {a.id: a for a in caso.amostras_terreno}
    homs = {h.id: h for h in r.amostras}
    ids = [h.id for h in r.amostras]
    f.titulo("Terreno — tratamento por fatores (NBR 14653-2:2011)")
    cols: list[_Coluna] = []

    def a(id_: str) -> AmostraTerreno:
        return amostras[id_]

    idx = {k: i for i, k in enumerate(ids)}
    ordem = list(r.amostras[0].fatores) if r.amostras else []

    def linha_id(lin: int) -> str:
        return ids[lin - f_inicio]

    f_inicio = f.linha + 1
    cols.append(_Coluna("Amostra", None, lambda lin: _Texto(linha_id(lin))))
    cols.append(_Coluna("Fonte", None, lambda lin: _Texto(a(linha_id(lin)).fonte)))
    cols.append(_Coluna("Natureza", None, lambda lin: a(linha_id(lin)).natureza.value))
    cols.append(_Coluna("Preço (R$)", None, lambda lin: a(linha_id(lin)).preco))
    cols.append(_Coluna("Área (m²)", None, lambda lin: a(linha_id(lin)).area))
    cols.append(_Coluna("Testada (m)", None, lambda lin: a(linha_id(lin)).testada))
    cols.append(
        _Coluna("Topografia", None, lambda lin: v.value if (v := a(linha_id(lin)).topografia) else None)
    )
    cols.append(_Coluna("Esquina", None, lambda lin: a(linha_id(lin)).esquina))
    cols.append(_Coluna("Índice local", None, lambda lin: a(linha_id(lin)).indice_local))
    letra = {col.titulo: get_column_letter(j) for j, col in enumerate(cols, start=1)}
    P, A, T, TP, E, IL, NAT = (letra[k] for k in ("Preço (R$)", "Área (m²)", "Testada (m)", "Topografia",
                                                  "Esquina", "Índice local", "Natureza"))  # fmt: skip
    cols.append(_Coluna("Unitário bruto (R$/m²)", "unitario_bruto", lambda lin: f"={P}{lin}/{A}{lin}"))
    cols.append(_Coluna(
        "f oferta", "fator_oferta", lambda lin: f'=IF({NAT}{lin}="{Natureza.OFERTA.value}",{nm["oferta"]},1)'
    ))  # fmt: skip

    def fator(nome: str) -> Callable[[int], Valor]:
        def construir(lin: int) -> Valor:
            h = homs[linha_id(lin)]
            if nome in h.neutralizados or nome in h.neutralizados_avaliando:
                return _neutro(nome)
            av_area = c["area_terreno"]
            if nome == "area":
                q = f"({A}{lin}/{av_area})"
                return (f"={q}^IF(ABS({q}-1)<={nm['lim_area']}+{nm['tolerancia']},"
                        f"{nm['exp_area_1']},{nm['exp_area_2']})")  # fmt: skip
            if nome == "testada":
                return f"=({c['testada']}/{T}{lin})^{nm['exp_testada']}"
            if nome == "profundidade":
                return f"={c['cp']}/{_cp(f'({A}{lin}/{T}{lin})', nm)}"
            if nome == "topografia":
                return f"={c['coef_topografia']}/VLOOKUP({TP}{lin},{nm.topografia},2,FALSE)"
            if nome == "esquina":
                return f"=IF({c['esquina']},{nm['esquina']},1)/IF({E}{lin},{nm['esquina']},1)"
            if nome == "localizacao":
                return f"={c['indice_local']}/{IL}{lin}"
            if nome == "forma":
                return f"={c['forma']}"
            raise ValueError(f"fator sem fórmula na memória: {nome}")

        return construir

    for nome in ordem:
        cols.append(_Coluna(f"f {nome}", nome, fator(nome)))
    primeiro_f = get_column_letter(len(cols) - len(ordem) + 1)
    ultimo_f = get_column_letter(len(cols))
    oferta_col = get_column_letter(len(cols) - len(ordem))
    bruto_col = get_column_letter(len(cols) - len(ordem) - 1)
    cols.append(
        _Coluna("Conjunto de fatores", "conjunto", lambda lin: f"=PRODUCT({primeiro_f}{lin}:{ultimo_f}{lin})")
    )
    conj = get_column_letter(len(cols))
    cols.append(_Coluna(
        "Unitário homogeneizado", "unitario_homogeneizado",
        lambda lin: f"={bruto_col}{lin}*{oferta_col}{lin}*{conj}{lin}",
    ))  # fmt: skip
    homog = get_column_letter(len(cols))
    cols.append(_Coluna("d/s", "razao_chauvenet", lambda lin: None))
    razao = get_column_letter(len(cols))
    cols.append(_Coluna("Entra (1/0)", "entra", lambda lin: None))
    entra = get_column_letter(len(cols))

    f.linha = f_inicio - 1
    letras = _escrever_tabela(f, "terreno", cols, ids)
    for id_ in ids:
        _comentar_neutros(f, letras, f_inicio + idx[id_], homs[id_])
    ultima = f.linha - 1
    if r.ignoradas:
        f.linha += 1
        _texto(f.ws.cell(f.linha, 1), "Marcadas para não usar: " + ", ".join(r.ignoradas))
        f.linha += 1
    return _bloco_estatistico(
        f,
        "terreno",
        nm,
        homog,
        razao,
        entra,
        conj,
        f_inicio,
        ultima,
        c["area_terreno"],
        caso.unitario_adotado_terreno,
    )


def _aba_imovel(f: _Folha, caso: Caso, r: ResultadoFatores, nm: _Normas, c: _Caso) -> dict[str, str]:
    amostras = {a.id: a for a in caso.amostras_imovel}
    homs = {h.id: h for h in r.amostras}
    ids = [h.id for h in r.amostras]
    f.titulo("Imóvel — comparativo por fatores (NBR 14653-2:2011)")
    f_inicio = f.linha + 1

    def a(lin: int) -> AmostraImovel:
        return amostras[ids[lin - f_inicio]]

    cols: list[_Coluna] = [
        _Coluna("Amostra", None, lambda lin: _Texto(ids[lin - f_inicio])),
        _Coluna("Fonte", None, lambda lin: _Texto(a(lin).fonte)),
        _Coluna("Natureza", None, lambda lin: a(lin).natureza.value),
        _Coluna("Preço (R$)", None, lambda lin: a(lin).preco),
        _Coluna("Área construída (m²)", None, lambda lin: a(lin).area_construida),
        _Coluna("Padrão", None, lambda lin: v.value if (v := a(lin).padrao) else None),
        _Coluna("Idade aparente", None, lambda lin: a(lin).idade_aparente),
        _Coluna("Estado", None, lambda lin: v.value if (v := a(lin).estado) else None),
        _Coluna("Esquina", None, lambda lin: a(lin).esquina),
        _Coluna("Índice local", None, lambda lin: a(lin).indice_local),
    ]
    letra = {col.titulo: get_column_letter(j) for j, col in enumerate(cols, start=1)}
    P, A, PD, ID, ES, E, IL, NAT = (letra[k] for k in ("Preço (R$)", "Área construída (m²)", "Padrão",
                                                       "Idade aparente", "Estado", "Esquina", "Índice local",
                                                       "Natureza"))  # fmt: skip

    def tem_dep(lin: int) -> bool:
        return a(lin).idade_aparente is not None and a(lin).estado is not None

    cols.append(_Coluna("x", None, lambda lin: f"=MIN({ID}{lin}/{nm['vida']},1)" if tem_dep(lin) else None))
    X = get_column_letter(len(cols))
    cols.append(_Coluna("Ross", None, lambda lin: f"=0.5*({X}{lin}+{X}{lin}^2)" if tem_dep(lin) else None))
    R = get_column_letter(len(cols))
    cols.append(
        _Coluna("Heidecke", None, lambda lin: f"={_heidecke(f'{ES}{lin}', nm)}" if tem_dep(lin) else None)
    )
    H = get_column_letter(len(cols))
    cols.append(_Coluna("K", None, lambda lin: f"={R}{lin}+(1-{R}{lin})*{H}{lin}" if tem_dep(lin) else None))
    K = get_column_letter(len(cols))
    cols.append(
        _Coluna("Fd", None, lambda lin: f"=1-(1-{nm['residual']})*{K}{lin}" if tem_dep(lin) else None)
    )
    FD = get_column_letter(len(cols))
    cols.append(_Coluna("Unitário bruto (R$/m²)", "unitario_bruto", lambda lin: f"={P}{lin}/{A}{lin}"))
    bruto_col = get_column_letter(len(cols))
    cols.append(_Coluna(
        "f oferta", "fator_oferta", lambda lin: f'=IF({NAT}{lin}="{Natureza.OFERTA.value}",{nm["oferta"]},1)'
    ))  # fmt: skip
    oferta_col = get_column_letter(len(cols))
    ordem = list(r.amostras[0].fatores) if r.amostras else []

    def fator(nome: str) -> Callable[[int], Valor]:
        def construir(lin: int) -> Valor:
            h = homs[ids[lin - f_inicio]]
            if nome in h.neutralizados or nome in h.neutralizados_avaliando:
                return _neutro(nome)
            if nome == "area":
                q = f"({A}{lin}/{c['area_construida']})"
                return (f"={q}^IF(ABS({q}-1)<={nm['lim_area']}+{nm['tolerancia']},"
                        f"{nm['exp_area_1']},{nm['exp_area_2']})")  # fmt: skip
            if nome == "padrao":
                return f"={c['cub_padrao']}/VLOOKUP({PD}{lin},{c.cub},2,FALSE)"
            if nome == "conservacao":
                return f"={c['fd']}/{FD}{lin}"
            if nome == "esquina":
                return f"=IF({c['esquina']},{nm['esquina']},1)/IF({E}{lin},{nm['esquina']},1)"
            if nome == "localizacao":
                return f"={c['indice_local']}/{IL}{lin}"
            raise ValueError(f"fator sem fórmula na memória: {nome}")

        return construir

    for nome in ordem:
        cols.append(_Coluna(f"f {nome}", nome, fator(nome)))
    primeiro_f = get_column_letter(len(cols) - len(ordem) + 1)
    ultimo_f = get_column_letter(len(cols))
    cols.append(
        _Coluna("Conjunto de fatores", "conjunto", lambda lin: f"=PRODUCT({primeiro_f}{lin}:{ultimo_f}{lin})")
    )
    conj = get_column_letter(len(cols))
    cols.append(_Coluna(
        "Unitário homogeneizado", "unitario_homogeneizado",
        lambda lin: f"={bruto_col}{lin}*{oferta_col}{lin}*{conj}{lin}",
    ))  # fmt: skip
    homog = get_column_letter(len(cols))
    cols.append(_Coluna("d/s", "razao_chauvenet", lambda lin: None))
    razao = get_column_letter(len(cols))
    cols.append(_Coluna("Entra (1/0)", "entra", lambda lin: None))
    entra = get_column_letter(len(cols))

    f.linha = f_inicio - 1
    letras = _escrever_tabela(f, "imovel", cols, ids)
    for i, id_ in enumerate(ids):
        _comentar_neutros(f, letras, f_inicio + i, homs[id_])
    ultima = f.linha - 1
    if r.ignoradas:
        f.linha += 1
        _texto(f.ws.cell(f.linha, 1), "Marcadas para não usar: " + ", ".join(r.ignoradas))
        f.linha += 1
    return _bloco_estatistico(
        f,
        "imovel",
        nm,
        homog,
        razao,
        entra,
        conj,
        f_inicio,
        ultima,
        c["area_construida"],
        caso.unitario_adotado_imovel,
    )


# ---------------------------------------------------------------- evolutivo, enquadramento, conclusão


def _aba_evolutivo(
    f: _Folha, caso: Caso, res: ResultadoCaso, nm: _Normas, c: _Caso, terreno: dict[str, str] | None,
    imovel: dict[str, str] | None,
) -> str | None:  # fmt: skip
    f.titulo("Método evolutivo: VI = (VT + CB) × FC (NBR 14653-2:2011)")
    if res.evolutivo is None or terreno is None:
        f.campo("Não calculado", "ver a aba Trilha (EVOLUTIVO_NAO_CALCULADO)")
        return None
    titulos = ["Benfeitoria", "Área (m²)", "Coef. equivalência", "Área equivalente", "Padrão", "CUB (R$/m²)",
               "Custo novo (R$)", "Idade", "Vida útil", "Estado", "x", "Ross", "Heidecke", "K", "Fd",
               "Custo depreciado (R$)"]  # fmt: skip
    for j, t in enumerate(titulos, start=1):
        cel = f.ws.cell(f.linha, j, t)
        cel.font = NEGRITO
        cel.fill = CABECALHO
    f.linha += 1
    primeira = f.linha
    for i, b in enumerate(benfeitorias_do_caso(caso)):
        lin = f.linha
        vida = b.vida_util_anos if b.vida_util_anos is not None else nm["vida"]
        valores: list[Valor] = [
            _Texto(b.descricao), b.area, b.coef_equivalencia, f"=B{lin}*C{lin}", b.padrao.value,
            f"=VLOOKUP(E{lin},{c.cub},2,FALSE)", f"=D{lin}*F{lin}*(1+{nm['bdi']})", b.idade_aparente,
            vida if isinstance(vida, float) else f"={vida}", b.estado.value, f"=MIN(H{lin}/I{lin},1)",
            f"=0.5*(K{lin}+K{lin}^2)", f"={_heidecke(f'J{lin}', nm)}", f"=L{lin}+(1-L{lin})*M{lin}",
            f"=1-(1-{nm['residual']})*N{lin}", f"=G{lin}*O{lin}",
        ]  # fmt: skip
        for j, v in enumerate(valores, start=1):
            cel = f.ws.cell(lin, j, v)
            if isinstance(v, _Texto):
                _texto(cel, v)
            cel.font = NORMAL if isinstance(v, str) and v.startswith("=") else ENTRADA
        if i == 0:
            f.mapa["evolutivo.custo_novo"] = (f.nome, f"G{lin}")
        f.linha += 1
    ultima = f.linha - 1
    f.linha += 1
    outras = f.campo("Outras benfeitorias (R$)", caso.outras_benfeitorias)
    cb = f.campo("CB — custo das benfeitorias (R$)", f"=SUM(P{primeira}:P{ultima})+{outras}",
                 chave="evolutivo.custo_benfeitorias")  # fmt: skip
    vt = f.campo("VT — valor do terreno (R$)", f"={terreno['valor']}", chave="evolutivo.valor_terreno")
    fc = f.campo("FC — fator de comercialização", caso.fator_comercializacao)
    vi = f.campo("VI = (VT + CB) × FC (R$)", f"=({vt}+{cb})*{fc}", chave="evolutivo.valor")
    if imovel is not None:
        f.campo("FC observado no mercado", f"={imovel['valor']}/({vt}+{cb})", chave="evolutivo.fc_observado")
    return vi


def _aba_enquadramento(
    f: _Folha, res: ResultadoCaso, nm: _Normas, metodos: dict[str, dict[str, str]]
) -> None:
    """Itens 2 e 4 da Tabela 3 e o grau da Tabela 4 em fórmula (REV-029); itens 1 e 3 são do avaliador."""
    f.titulo("Enquadramento: fundamentação (Tabelas 3 e 4) e precisão (Tabela 5)")
    tol = nm["tolerancia"]
    for nome, r in (("terreno", res.terreno), ("imovel", res.imovel)):
        if r is None or nome not in metodos:
            continue
        m = metodos[nome]
        f.secao(nome.capitalize())
        ex = r.fundamentacao.explicacoes
        i1 = f.campo(f"Item 1 (informado): {ex.get(1, '')}", r.fundamentacao.itens[1])
        n = m["n"]
        i2 = f.campo(
            "Item 2: quantidade de dados efetivamente usados",
            f"=IF({n}>={nm['qtd_3']},3,IF({n}>={nm['qtd_2']},2,IF({n}>={nm['qtd_1']},1,0)))",
            chave=f"{nome}.fundamentacao.item_2",
        )
        i3 = f.campo(f"Item 3 (informado): {ex.get(3, '')}", r.fundamentacao.itens[3])
        lo = f.campo(
            "Menor conjunto de fatores (amostras que entram)",
            f"=_xlfn.MINIFS({m['conjunto']},{m['entra']},1)",
        )
        hi = f.campo(
            "Maior conjunto de fatores (amostras que entram)",
            f"=_xlfn.MAXIFS({m['conjunto']},{m['entra']},1)",
        )

        def dentro(g: str, lo: str = lo, hi: str = hi) -> str:
            return f"AND({lo}>={nm[f'int_{g}_min']}-{tol},{hi}<={nm[f'int_{g}_max']}+{tol})"

        i4 = f.campo(
            "Item 4: intervalo do conjunto de fatores",
            f"=IF({n}=0,0,IF({dentro('3')},3,IF({dentro('2')},2,IF({dentro('1')},1,0))))",
            chave=f"{nome}.fundamentacao.item_4",
        )
        itens = (i1, i2, i3, i4)
        total = f.campo("Total de pontos", f"=SUM({','.join(itens)})", chave=f"{nome}.fundamentacao.total")

        def atende(g: str, itens: tuple[str, ...] = itens, total: str = total) -> str:
            minimos = ",".join(f"{ref}>={nm[f't4_{g}_{k}']}" for k, ref in enumerate(itens, start=1))
            return f"AND({total}>={nm[f't4_{g}_pontos']},{minimos})"

        f.campo(
            "Grau de fundamentação",
            f'=IF({atende("III")},"III",IF({atende("II")},"II",IF({atende("I")},"I","sem grau")))',
            chave=f"{nome}.fundamentacao",
            fonte=normas.nbr().fatores.fonte,
        )
        for motivo in r.fundamentacao.motivos:
            f.campo("", _Texto(motivo))
        f.campo("Grau de precisão", f"={m['precisao']}")


def _arredondar(v: str, nm: _Normas) -> tuple[str, str]:
    """Meio para cima ao passo das premissas, dividindo o passo por 10 até ficar no limite (conclusao.py).

    O passo vem da aba Normas (REV-037: um passo de 500 não vira 1.000), e valor zero não divide por zero.
    """
    divisores: list[int] = []
    passo = normas.premissas_padrao().arredondamento_valor
    k = 0
    while passo >= 1:
        divisores.append(k)
        passo /= 10
        k += 1
    base = nm["arred_passo"]

    def em(p: str) -> str:
        return f"ROUND({v}/{p},0)*{p}"

    centavo = "10^-2"
    valor, usado = em(centavo), centavo
    for k in reversed(divisores):
        p = f"({base}/10^{k})"
        cond = f"OR({v}=0,ABS({em(p)}-{v})/ABS({v})<={nm['arred_lim']})"
        valor = f"IF({cond},{em(p)},{valor})"
        usado = f"IF({cond},{p},{usado})"
    return f"={valor}", f"={usado}"


def _aba_conclusao(
    f: _Folha, caso: Caso, res: ResultadoCaso, nm: _Normas, metodos: dict[str, dict[str, str]],
    vi: str | None,
) -> None:  # fmt: skip
    f.titulo("Conclusão")
    c = res.conclusao
    if c is None:
        f.campo("Sem conclusão", "ver a aba Trilha")
        return
    lote_vago = caso.avaliando.area_construida is None and caso.benfeitorias is None
    base = metodos.get("terreno" if lote_vago else "imovel", {})
    comp, comp_ok = base.get("valor"), base.get("suficiente")
    pedido = f.campo(
        "Método pedido no caso (em branco = o motor escolhe)",
        caso.metodo_adotado.value if caso.metodo_adotado is not None else None,
    )
    tem_comp = f"AND({comp_ok})" if comp_ok else "FALSE"
    metodo = f.campo(
        "Método adotado",
        f'=IF({pedido}<>"",{pedido},IF({tem_comp},"comparativo","evolutivo"))',
        chave="conclusao.metodo",
        fonte=normas.fonte("conclusao"),
    )
    se_comp = f"{comp}" if comp is not None else '""'
    se_evo = f"{vi}" if vi is not None else '""'
    calc = f.campo(
        "Valor calculado (R$)",
        f'=IF({metodo}="comparativo",{se_comp},{se_evo})',
        chave="conclusao.valor_calculado",
    )
    if comp is not None and vi is not None:
        f.campo(
            "Divergência evolutivo × comparativo (só com o comparativo suficiente)",
            f'=IF({tem_comp},({vi}-{comp})/{comp},"")',
            chave="conclusao.divergencia_metodos",
        )
        f.campo("Divergência máxima (premissas)", f"={nm['lim_div']}")
    valor, passo = _arredondar(calc, nm)
    adot = f.campo(
        "VALOR ADOTADO (R$)", valor, chave="conclusao.valor_adotado", fonte=normas.fonte("conclusao")
    )
    f.ws[adot.split("!")[1].replace("$", "")].font = NEGRITO
    f.campo("Passo do arredondamento (R$)", passo, chave="conclusao.passo_arredondamento")
    if caso.valor_referencia_sefaz is not None:
        sefaz = f.campo(
            "Valor de referência da Sefaz-GO (R$)", caso.valor_referencia_sefaz, fonte=normas.fonte("sefaz")
        )
        f.campo("Diferença para a Sefaz", f"=({adot}-{sefaz})/{sefaz}", chave="conclusao.diferenca_sefaz")
    if caso.bases_municipais:
        refs = [f.campo(b.descricao, b.valor) for b in caso.bases_municipais]
        piso = f.campo(
            "Piso: maior base municipal (R$)",
            f"=MAX({','.join(refs)})",
            chave="conclusao.piso_municipal",
            fonte=normas.fonte("piso"),
        )
        f.campo("Abaixo do piso", f"={adot}<{piso}", chave="conclusao.abaixo_do_piso")


def _aba_trilha(f: _Folha, res: ResultadoCaso) -> None:
    f.titulo("Trilha de auditoria (eventos do motor)")
    for j, t in enumerate(("Tipo", "Código", "Descrição", "Fonte", "Detalhes"), start=1):
        cel = f.ws.cell(f.linha, j, t)
        cel.font = NEGRITO
        cel.fill = CABECALHO
    f.linha += 1
    for e in res.trilha.eventos:
        detalhes = json.dumps(e.detalhes, ensure_ascii=False, sort_keys=True, default=str)
        for j, v in enumerate((e.tipo, e.codigo, e.descricao, e.fonte, detalhes), start=1):
            cel = f.ws.cell(f.linha, j)
            if v is not None:
                _texto(cel, v)
            cel.font = NORMAL
        f.linha += 1


def _larguras(ws: Worksheet) -> None:
    ws.column_dimensions["A"].width = 44
    for col in range(2, ws.max_column + 1):
        ws.column_dimensions[get_column_letter(col)].width = 16
    if ws.title in {"Normas", "Caso", "Conclusao", "Evolutivo", "Enquadramento"}:
        ws.column_dimensions["C"].width = 70
    if ws.title == "Trilha":
        ws.column_dimensions["C"].width = 90
        ws.column_dimensions["D"].width = 60


def gerar(caso: Caso, res: ResultadoCaso) -> tuple[Workbook, Mapa]:
    """Monta a memória de cálculo do caso. Mesmas entradas e fórmulas: o recálculo confere com o motor."""
    wb = Workbook()
    padrao = wb.active
    assert padrao is not None
    wb.remove(padrao)
    folhas = {nome: wb.create_sheet(nome) for nome in ABAS}
    mapa: Mapa = {}
    f = {nome: _Folha(ws, mapa) for nome, ws in folhas.items()}
    nm = _normas(f["Normas"], caso)
    c = _aba_caso(f["Caso"], caso, res, nm)
    metodos: dict[str, dict[str, str]] = {}
    if res.terreno is not None:
        metodos["terreno"] = _aba_terreno(f["Terreno"], caso, res.terreno, nm, c)
    else:
        f["Terreno"].titulo("Terreno: sem amostras utilizáveis (ver Trilha)")
    if res.imovel is not None:
        metodos["imovel"] = _aba_imovel(f["Imovel"], caso, res.imovel, nm, c)
    else:
        f["Imovel"].titulo("Imóvel: sem amostras de imóvel (ver Trilha)")
    vi = _aba_evolutivo(f["Evolutivo"], caso, res, nm, c, metodos.get("terreno"), metodos.get("imovel"))
    _aba_enquadramento(f["Enquadramento"], res, nm, metodos)
    _aba_conclusao(f["Conclusao"], caso, res, nm, metodos, vi)
    _aba_trilha(f["Trilha"], res)
    for ws in folhas.values():
        _larguras(ws)
        ws.freeze_panes = None
    return wb, mapa
