"""Carrega os parâmetros normativos e as premissas padrão a partir dos YAML deste pacote (ADR 0003)."""

from __future__ import annotations

import hashlib
from functools import cache
from importlib import resources
from typing import Annotated, Literal

import yaml
from pydantic import BaseModel, ConfigDict, Field, PositiveFloat, model_validator

ARQUIVOS = (
    "nbr14653_2_2011.yaml",
    "tabelas_classicas.yaml",
    "premissas_padrao.yaml",
    "fontes.yaml",
    "geometria_lote.yaml",
)

Grau = Literal["III", "II", "I"]


class _Base(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")


class PorGrauInt(_Base):
    grau_3: int
    grau_2: int
    grau_1: int


class PorGrauFloat(_Base):
    grau_3: float
    grau_2: float
    grau_1: float


class PorGrauIntervalo(_Base):
    grau_3: tuple[float, float]
    grau_2: tuple[float, float]
    grau_1: tuple[float, float]


class ExigenciaGrau(_Base):
    pontos_minimos: int
    itens_obrigatorios_no_grau: list[int]
    demais_no_minimo: int


class EnquadramentoFatores(_Base):
    grau_3: ExigenciaGrau
    grau_2: ExigenciaGrau
    grau_1: ExigenciaGrau


class Fatores(_Base):
    fonte: str
    conferido: bool = False
    quantidade_minima: PorGrauInt
    intervalo_conjunto: PorGrauIntervalo
    enquadramento: EnquadramentoFatores


class Precisao(_Base):
    fonte: str
    conferido: bool = False
    nivel_confianca: float
    amplitude_maxima: PorGrauFloat


class CampoArbitrio(_Base):
    fonte: str
    amplitude: float


class FatorIndividual(_Base):
    fonte: str
    conferido: bool = False
    intervalo: tuple[float, float]


class AmostrasMinimas(_Base):
    fonte: str
    minimo: int


class Arredondamento(_Base):
    fonte: str
    conferido: bool = False
    limite: float


class NBR14653_2(_Base):  # noqa: N801 - nome da norma
    versao: str
    fatores: Fatores
    precisao: Precisao
    fator_individual: FatorIndividual
    amostras_minimas: AmostrasMinimas
    arredondamento: Arredondamento
    campo_arbitrio: CampoArbitrio

    @model_validator(mode="after")
    def _minimo_unico(self) -> NBR14653_2:
        """O mínimo de dados aparece duas vezes no YAML; os dois têm de andar juntos (REV-035)."""
        if self.amostras_minimas.minimo != self.fatores.quantidade_minima.grau_1:
            raise ValueError("amostras_minimas.minimo precisa ser igual a fatores.quantidade_minima.grau_1")
        return self


class EstadoHeidecke(_Base):
    percentual: float
    descricao: str


class Heidecke(_Base):
    fonte: str
    estados: dict[str, EstadoHeidecke]


class Chauvenet(_Base):
    fonte: str
    criticos: dict[int, float]


class TabelasClassicas(_Base):
    heidecke: Heidecke
    chauvenet: Chauvenet


class FatorAreaPadrao(_Base):
    limite_diferenca: float
    expoente_ate_limite: float
    expoente_acima_limite: float


class ImportacaoPadrao(_Base):
    """Triagem do CSV de captura: unitário bruto comparado com a mediana do mesmo tipo de amostra."""

    fonte: str
    razao_minima_mediana: PositiveFloat
    razao_maxima_mediana: PositiveFloat
    amostras_para_mediana: Annotated[int, Field(ge=1)]

    @model_validator(mode="after")
    def _faixa(self) -> ImportacaoPadrao:
        if not self.razao_minima_mediana < 1 < self.razao_maxima_mediana:
            raise ValueError("faixa de plausibilidade precisa conter a mediana (mínima < 1 < máxima)")
        return self


class CubPadrao(_Base):
    fonte: str
    defasagem_maxima_meses: Annotated[int, Field(ge=0)]


class PremissasPadrao(_Base):
    fonte: str
    bdi: float
    vida_util_anos: float
    valor_residual: float
    fator_oferta: float
    coeficiente_esquina: float
    fator_area: FatorAreaPadrao
    expoente_testada: float
    topografia: dict[str, float]
    limite_divergencia_metodos: float
    arredondamento_valor: float
    importacao: ImportacaoPadrao
    cub: CubPadrao


def _texto(nome: str) -> str:
    return resources.files(__package__).joinpath(nome).read_text(encoding="utf-8")


@cache
def nbr() -> NBR14653_2:
    return NBR14653_2.model_validate(yaml.safe_load(_texto("nbr14653_2_2011.yaml")))


@cache
def tabelas() -> TabelasClassicas:
    return TabelasClassicas.model_validate(yaml.safe_load(_texto("tabelas_classicas.yaml")))


@cache
def premissas_padrao() -> PremissasPadrao:
    return PremissasPadrao.model_validate(yaml.safe_load(_texto("premissas_padrao.yaml")))


class Equivalencia(_Base):
    fonte: str
    conferido: bool
    testada: Literal["soma_segmentos_frente_principal"]


class Profundidade(_Base):
    """Fator de profundidade: 1,00 entre a mínima e a máxima; (Pe/Pmi)^p abaixo e (Pma/Pe)^p acima."""

    fonte: str
    conferido: bool
    minima: PositiveFloat
    maxima: PositiveFloat
    expoente: Annotated[float, Field(ge=0, le=1)]

    @model_validator(mode="after")
    def _intervalo(self) -> Profundidade:
        if self.minima >= self.maxima:
            raise ValueError("profundidade mínima precisa ser menor que a máxima")
        return self


class Frentes(_Base):
    fonte: str
    conferido: bool
    regra: Literal["um_so_fator"]


class FormaLote(_Base):
    fonte: str
    conferido: bool
    coeficientes: dict[str, PositiveFloat]


class GeometriaLote(_Base):
    equivalencia: Equivalencia
    profundidade: Profundidade
    frentes: Frentes
    forma: FormaLote


@cache
def geometria() -> GeometriaLote:
    return GeometriaLote.model_validate(yaml.safe_load(_texto("geometria_lote.yaml")))


class Fontes(_Base):
    fonte: str
    fontes: dict[str, str]


@cache
def fontes() -> Fontes:
    return Fontes.model_validate(yaml.safe_load(_texto("fontes.yaml")))


def fonte(chave: str) -> str:
    """Texto da fonte normativa ou da regra do projeto, lido de fontes.yaml."""
    return fontes().fontes[chave]


@cache
def hash_normas() -> str:
    """SHA-256 do conteúdo dos YAML, na ordem de ARQUIVOS. Vai para a trilha de auditoria."""
    h = hashlib.sha256()
    for nome in ARQUIVOS:
        h.update(nome.encode())
        h.update(_texto(nome).encode())
    return h.hexdigest()
