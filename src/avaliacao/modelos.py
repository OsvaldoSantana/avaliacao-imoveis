"""Entradas de um caso de avaliação. Validação na borda: o motor só recebe dados coerentes."""

from __future__ import annotations

import re
from datetime import date
from enum import StrEnum
from typing import Annotated, Any

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    PositiveFloat,
    ValidationInfo,
    field_validator,
    model_validator,
)

from avaliacao import dados, normas


class _Modelo(BaseModel):
    # allow_inf_nan=False: Infinity/NaN no caso viraria JSON inválido no resultado (QA-021)
    model_config = ConfigDict(extra="forbid", frozen=True, allow_inf_nan=False)


class Natureza(StrEnum):
    OFERTA = "oferta"
    TRANSACAO = "transacao"


class Padrao(StrEnum):
    """Padrão construtivo residencial unifamiliar do CUB (R1-B, R1-N, R1-A)."""

    BAIXO = "B"
    NORMAL = "N"
    ALTO = "A"


class Estado(StrEnum):
    """Estado de conservação na escala de Heidecke."""

    A = "a"
    B = "b"
    C = "c"
    D = "d"
    E = "e"
    F = "f"
    G = "g"
    H = "h"


class Topografia(StrEnum):
    PLANO = "plano"
    ACLIVE_LEVE = "aclive_leve"
    DECLIVE_LEVE = "declive_leve"
    ACLIVE_ACENTUADO = "aclive_acentuado"
    DECLIVE_ACENTUADO = "declive_acentuado"


Fracao = Annotated[float, Field(ge=0, lt=1)]
# Faixas de sanidade das premissas: fora delas o valor é absurdo, não uma escolha técnica (QA-022).
Expoente = Annotated[float, Field(ge=0, le=1)]
FatorPremissa = Annotated[float, Field(ge=0.5, le=1.5)]
Pontos = Annotated[int, Field(ge=1, le=3)]


def _pp() -> normas.PremissasPadrao:
    return normas.premissas_padrao()


class Premissas(_Modelo):
    """Premissas do caso. Padrões vêm de normas/premissas_padrao.yaml; o laudo deve justificá-las."""

    bdi: Annotated[float, Field(ge=0, le=1)] = Field(default_factory=lambda: _pp().bdi)
    vida_util_anos: Annotated[float, Field(ge=10, le=150)] = Field(
        default_factory=lambda: _pp().vida_util_anos
    )
    valor_residual: Fracao = Field(default_factory=lambda: _pp().valor_residual)
    fator_oferta: Annotated[float, Field(ge=0.5, le=1)] = Field(default_factory=lambda: _pp().fator_oferta)
    coeficiente_esquina: Annotated[float, Field(ge=1, le=1.5)] = Field(
        default_factory=lambda: _pp().coeficiente_esquina
    )
    limite_diferenca_area: Annotated[float, Field(ge=0, le=1)] = Field(
        default_factory=lambda: _pp().fator_area.limite_diferenca
    )
    expoente_area_ate_limite: Expoente = Field(default_factory=lambda: _pp().fator_area.expoente_ate_limite)
    expoente_area_acima_limite: Expoente = Field(
        default_factory=lambda: _pp().fator_area.expoente_acima_limite
    )
    expoente_testada: Expoente = Field(default_factory=lambda: _pp().expoente_testada)
    topografia: dict[Topografia, FatorPremissa] = Field(
        default_factory=lambda: {Topografia(k): v for k, v in _pp().topografia.items()}
    )

    @model_validator(mode="after")
    def _topografia_completa(self) -> Premissas:
        faltam = set(Topografia) - set(self.topografia)
        if faltam:
            raise ValueError(f"fator de topografia ausente para: {sorted(faltam)}")
        return self


_MESES = ("jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out", "nov", "dez")


def normalizar_competencia(texto: str) -> str:
    """Competência em AAAA-MM. Aceita também mmm/AAAA (nov/2026, formato do S1) e MM/AAAA (11/2026)."""
    t = texto.strip().lower()
    if dados.COMPETENCIA.fullmatch(t):
        return t
    m = re.fullmatch(r"([a-zç]{3})/(\d{4})", t)
    if m and m.group(1) in _MESES:
        return f"{m.group(2)}-{_MESES.index(m.group(1)) + 1:02d}"
    m = re.fullmatch(r"(0?[1-9]|1[0-2])/(\d{4})", t)
    if m:
        return f"{m.group(2)}-{int(m.group(1)):02d}"
    raise ValueError("competência fora do formato: use AAAA-MM (ou mmm/AAAA, MM/AAAA)")


def meses(competencia: str) -> int | None:
    """Mês absoluto (ano × 12 + mês) de uma competência AAAA-MM; None fora do formato."""
    if not dados.COMPETENCIA.fullmatch(competencia):
        return None
    ano, mes = competencia.split("-")
    return int(ano) * 12 + int(mes)


class CUB(_Modelo):
    """Custo Unitário Básico (R$/m²) por padrão (S2-02).

    Só com `competencia`, os valores e a fonte vêm da série versionada (src/avaliacao/dados/cub_go.yaml).
    Com `valores` escritos no caso (formato do S1), eles valem e o motor avisa `CUB_INFORMADO_NO_CASO`.
    """

    valores: dict[Padrao, PositiveFloat] = Field(default_factory=dict[Padrao, PositiveFloat])
    fonte: Annotated[str, Field(min_length=1)]
    competencia: str

    @model_validator(mode="before")
    @classmethod
    def _da_serie(cls, data: object) -> object:
        if not isinstance(data, dict):
            return data
        d: dict[str, Any] = dict(data)  # pyright: ignore[reportUnknownArgumentType]
        if "valores" in d:
            return d
        serie = dados.serie_cub()
        d.setdefault("fonte", serie.fonte)
        comp = d.get("competencia")
        try:
            chave = normalizar_competencia(comp) if isinstance(comp, str) else None
        except ValueError:
            chave = None
        if chave in serie.competencias:
            d["valores"] = serie.competencias[chave]
        return d

    @field_validator("competencia")
    @classmethod
    def _competencia(cls, v: str, info: ValidationInfo) -> str:
        comp = normalizar_competencia(v)  # QA-030: sem texto livre, para a data sempre ser conferida
        com_valores = bool(info.data.get("valores"))
        if "valores" in info.data and not com_valores and comp in dados.serie_cub().competencias:
            raise ValueError(f"competência {comp}: 'valores' veio vazio; omita o campo para usar a série")
        if "valores" in info.data and not com_valores:
            disponiveis = ", ".join(sorted(dados.serie_cub().competencias)) or "nenhuma (série ainda vazia)"
            raise ValueError(
                f"competência {comp} fora da série do CUB-GO e sem valores no caso; "
                f"disponíveis: {disponiveis}"
            )
        return comp

    def da_serie(self) -> bool:
        """Valores iguais aos da série versionada para a competência (vieram dela ou conferem com ela)."""
        serie = dados.serie_cub().competencias.get(self.competencia)
        return serie is not None and {p.value: v for p, v in self.valores.items()} == serie


Texto = Annotated[str, Field(min_length=1)]


class Forma(StrEnum):
    """Forma do lote para o fator de forma (aplicado só com coeficiente com fonte em geometria_lote.yaml)."""

    REGULAR = "regular"
    IRREGULAR = "irregular"


class Frente(_Modelo):
    """Uma frente do lote para uma via, como linha quebrada: comprimento de cada segmento em metros."""

    via: Texto
    segmentos: Annotated[list[PositiveFloat], Field(min_length=1)]
    principal: bool = False


class GeometriaLote(_Modelo):
    """Lote descrito pelas frentes. Com uma frente só, ela é a principal; com mais, uma é marcada (S2-01)."""

    frentes: Annotated[list[Frente], Field(min_length=1)]
    forma: Forma | None = None

    @model_validator(mode="after")
    def _uma_principal(self) -> GeometriaLote:
        principais = sum(f.principal for f in self.frentes)
        if principais > 1:
            raise ValueError("frentes: mais de uma frente marcada como principal")
        if principais == 0 and len(self.frentes) > 1:
            raise ValueError("frentes: com mais de uma frente, marque a principal (principal = true)")
        return self

    @property
    def principal(self) -> Frente:
        return next((f for f in self.frentes if f.principal), self.frentes[0])


class Avaliando(_Modelo):
    area_terreno: PositiveFloat
    area_construida: PositiveFloat | None = None
    padrao: Padrao | None = None
    idade_aparente: Annotated[float, Field(ge=0)] | None = None
    estado: Estado | None = None
    esquina: bool = False
    testada: PositiveFloat | None = None
    topografia: Topografia = Topografia.PLANO
    indice_local: PositiveFloat | None = None
    geometria: GeometriaLote | None = None
    """Frentes do lote. Com ela, testada e profundidade são equivalentes calculadas (geometria_lote.yaml)."""

    @model_validator(mode="after")
    def _testada_ou_geometria(self) -> Avaliando:
        if self.geometria is not None and self.testada is not None:
            raise ValueError(
                "testada: com geometria, a testada é calculada pelas frentes; não informe as duas"
            )
        return self


class _Amostra(_Modelo):
    id: Texto
    natureza: Natureza
    preco: PositiveFloat
    fonte: Texto
    """Origem verificável: URL do anúncio, placa, corretor, ITBI (LAI). Regra de qualidade de toda amostra."""
    usar: bool = True
    data_coleta: date | None = None
    esquina: bool | None = None
    indice_local: PositiveFloat | None = None
    endereco: Texto | None = None
    """Endereço ou face de quadra, para o laudo identificar a amostra. Sem nome de pessoa (LGPD)."""
    evidencia: Texto | None = None
    """Caminho do print ou documento que comprova a oferta ou a transação."""
    aviso_coleta: Texto | None = None
    """Aviso de qualidade da importação (duplicata, unitário fora da faixa) e o que o avaliador fez."""
    lat: Annotated[float, Field(ge=-90, le=90)] | None = None
    lon: Annotated[float, Field(ge=-180, le=180)] | None = None


class AmostraTerreno(_Amostra):
    area: PositiveFloat
    testada: PositiveFloat | None = None
    topografia: Topografia | None = None


class AmostraImovel(_Amostra):
    area_construida: PositiveFloat
    area_terreno: PositiveFloat | None = None
    padrao: Padrao | None = None
    idade_aparente: Annotated[float, Field(ge=0)] | None = None
    estado: Estado | None = None


class Benfeitoria(_Modelo):
    descricao: str
    area: PositiveFloat
    coef_equivalencia: PositiveFloat = 1.0
    padrao: Padrao
    idade_aparente: Annotated[float, Field(ge=0)]
    estado: Estado
    vida_util_anos: PositiveFloat | None = None


class PontuacaoInformada(_Modelo):
    """Itens do enquadramento que dependem de julgamento do avaliador (Tabela 3, itens 1 e 3).

    Ausente = 1 ponto, com aviso na trilha: o motor não presume qualidade que o avaliador não declarou.
    """

    caracterizacao_avaliando: Pontos | None = None
    identificacao_dados: Pontos | None = None


class Metodo(StrEnum):
    COMPARATIVO = "comparativo"
    EVOLUTIVO = "evolutivo"


class BaseMunicipal(_Modelo):
    """Valor de referência do Município (valor venal do IPTU, base do ITBI): piso no arbitramento do ITCD."""

    descricao: Texto
    valor: PositiveFloat


class Caso(_Modelo):
    id: str
    data_referencia: date
    avaliando: Avaliando
    premissas: Premissas = Field(default_factory=Premissas)
    cub: CUB | None = None
    amostras_terreno: list[AmostraTerreno] = Field(default_factory=list[AmostraTerreno])
    amostras_imovel: list[AmostraImovel] = Field(default_factory=list[AmostraImovel])
    benfeitorias: list[Benfeitoria] | None = None
    outras_benfeitorias: Annotated[float, Field(ge=0)] = 0.0
    fator_comercializacao: PositiveFloat = 1.0
    pontuacao_terreno: PontuacaoInformada = Field(default_factory=PontuacaoInformada)
    pontuacao_imovel: PontuacaoInformada = Field(default_factory=PontuacaoInformada)
    unitario_adotado_terreno: PositiveFloat | None = None
    unitario_adotado_imovel: PositiveFloat | None = None
    metodo_adotado: Metodo | None = None
    valor_referencia_sefaz: PositiveFloat | None = None
    bases_municipais: list[BaseMunicipal] = Field(default_factory=list[BaseMunicipal])

    @model_validator(mode="after")
    def _ids_unicos(self) -> Caso:
        for nome, lista in (("terreno", self.amostras_terreno), ("imovel", self.amostras_imovel)):
            ids = [a.id for a in lista]
            repetidos = sorted({i for i in ids if ids.count(i) > 1})
            if repetidos:
                raise ValueError(f"ids de amostra repetidos ({nome}): {repetidos}")
        return self

    @model_validator(mode="after")
    def _cub_nao_posterior(self) -> Caso:
        ref = self.data_referencia
        mes = meses(self.cub.competencia) if self.cub is not None else None
        if self.cub is not None and mes is not None and mes > ref.year * 12 + ref.month:
            raise ValueError(
                f"cub.competencia {self.cub.competencia} posterior à data de referência ({ref.isoformat()}): "
                "o custo de reedição é o da data da avaliação"
            )
        return self

    @model_validator(mode="after")
    def _cub_cobre_os_padroes(self) -> Caso:
        """Fator padrão e custo de reedição nunca viram 1,00 em silêncio por falta de CUB (QA-002)."""
        usados: set[Padrao] = set()
        if self.avaliando.padrao is not None:
            amostras = [a.padrao for a in self.amostras_imovel if a.usar and a.padrao is not None]
            usados |= set(amostras)
            if amostras:
                usados.add(self.avaliando.padrao)
        usados |= {b.padrao for b in self.benfeitorias or []}
        if not usados:
            return self
        if self.cub is None:
            raise ValueError(
                f"CUB ausente no caso, mas os padrões {sorted(p.value for p in usados)} são usados"
            )
        faltam = sorted(p.value for p in usados if p not in self.cub.valores)
        if faltam:
            raise ValueError(f"CUB sem valor para o padrão {', '.join(faltam)}")
        return self
