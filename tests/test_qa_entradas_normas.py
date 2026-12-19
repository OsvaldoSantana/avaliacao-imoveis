"""QA de fechamento do sprint 1 — entradas inválidas, premissas, normas por valor e linhas da referência que o
fixture não cobre (S1-01, S1-02, S1-04, S1-05, S1-11).

Testes marcados xfail(strict=True) expõem defeitos registrados em docs/qa/2026-12-19-sprint-01-fechamento.md.
"""

import copy
import json
import random
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st
from pydantic import ValidationError
from typer.testing import CliRunner

from avaliacao import normas
from avaliacao.calculo import ResultadoCaso, avaliar
from avaliacao.cli import app
from avaliacao.depreciacao import ross_heidecke
from avaliacao.fatores import homogeneizar_imovel
from avaliacao.modelos import CUB, AmostraImovel, Avaliando, Caso, Estado, Natureza, Padrao, Premissas
from avaliacao.saida import para_json

from .conftest import RAIZ

CASO = RAIZ / "casos/exemplos/sintetico-01.json"
# JSON cru (Any vem de json.loads).
Dados = dict[str, Any]


def _base() -> Dados:
    return copy.deepcopy(json.loads(CASO.read_text(encoding="utf-8")))


def _avaliar(d: Dados) -> ResultadoCaso:
    return avaliar(Caso.model_validate(d))


# --- S1-02.2: normas e premissas por valor -----------------------------------------------------------


def test_normas_e_premissas_por_valor() -> None:
    n, t, p = normas.nbr(), normas.tabelas(), normas.premissas_padrao()
    assert t.chauvenet.criticos[6] == 1.73
    assert t.heidecke.estados["c"].percentual == 2.52
    q = n.fatores.quantidade_minima
    assert (q.grau_3, q.grau_2, q.grau_1) == (12, 5, 3)
    i = n.fatores.intervalo_conjunto
    assert (i.grau_3, i.grau_2, i.grau_1) == ((0.80, 1.25), (0.50, 2.00), (0.40, 2.50))
    e = n.fatores.enquadramento
    assert (e.grau_3.pontos_minimos, e.grau_2.pontos_minimos, e.grau_1.pontos_minimos) == (10, 6, 4)
    a = n.precisao.amplitude_maxima
    assert (a.grau_3, a.grau_2, a.grau_1) == (0.30, 0.40, 0.50)
    assert n.precisao.nivel_confianca == 0.80
    assert n.campo_arbitrio.amplitude == 0.15
    assert (p.bdi, p.vida_util_anos, p.valor_residual, p.fator_oferta, p.coeficiente_esquina) == (
        0.20,
        70,
        0.20,
        0.90,
        1.05,
    )
    fa = p.fator_area
    assert (fa.expoente_ate_limite, fa.expoente_acima_limite, fa.limite_diferenca) == (0.25, 0.125, 0.30)
    assert p.expoente_testada == 0.25


def test_blocos_a_conferir_estao_marcados() -> None:
    """S1-02.5: Tabela 4, Tabela 5 e o intervalo do fator isolado ficam com conferido: false."""
    n = normas.nbr()
    assert (n.fatores.conferido, n.precisao.conferido, n.fator_individual.conferido) == (False, False, False)


# --- S1-02.4: hash das normas muda com um byte -------------------------------------------------------


@pytest.fixture
def normas_em_pasta_temporaria(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Iterator[Path]:
    original = {nome: normas._texto(nome) for nome in normas.ARQUIVOS}  # pyright: ignore[reportPrivateUsage]
    for nome, texto in original.items():
        (tmp_path / nome).write_text(texto, encoding="utf-8")

    def _texto(nome: str) -> str:
        return (tmp_path / nome).read_text(encoding="utf-8")

    monkeypatch.setattr(normas, "_texto", _texto)
    normas.hash_normas.cache_clear()
    yield tmp_path
    normas.hash_normas.cache_clear()


@pytest.mark.parametrize("arquivo", normas.ARQUIVOS)
def test_hash_das_normas_muda_com_um_byte(normas_em_pasta_temporaria: Path, arquivo: str) -> None:
    antes = normas.hash_normas()
    normas.hash_normas.cache_clear()
    assert normas.hash_normas() == antes
    alvo = normas_em_pasta_temporaria / arquivo
    alvo.write_text(alvo.read_text(encoding="utf-8") + " ", encoding="utf-8")
    normas.hash_normas.cache_clear()
    assert normas.hash_normas() != antes


# --- linhas da tabela de referência do sprint que o fixture não traz (S1-11.1) -----------------------


@pytest.fixture(scope="module")
def referencia() -> ResultadoCaso:
    return avaliar(Caso.model_validate_json(CASO.read_text(encoding="utf-8")))


def test_contagens_critico_e_pontos_da_referencia(referencia: ResultadoCaso) -> None:
    t, i = referencia.terreno, referencia.imovel
    assert t is not None
    assert i is not None
    assert (t.saneamento.n_inicial, t.estimativa.n, t.saneamento.critico) == (6, 5, 1.73)
    assert (i.saneamento.n_inicial, i.estimativa.n) == (6, 6)
    assert (t.fundamentacao.total, i.fundamentacao.total) == (9, 8)


def test_depreciacao_do_avaliando_da_referencia(referencia: ResultadoCaso) -> None:
    assert referencia.evolutivo is not None
    dep = referencia.evolutivo.benfeitorias[0].depreciacao
    assert dep.ross == pytest.approx(0.183673469387755, rel=1e-9)
    assert dep.heidecke == pytest.approx(0.0252, rel=1e-9)
    assert dep.k == pytest.approx(0.204244897959184, rel=1e-9)
    assert dep.fator == pytest.approx(0.836604081632653, rel=1e-9)


def test_fc_observado_e_metodo_da_referencia(referencia: ResultadoCaso) -> None:
    assert referencia.evolutivo is not None
    assert referencia.imovel is not None
    assert referencia.conclusao is not None
    vt_cb = referencia.evolutivo.valor_terreno + referencia.evolutivo.custo_benfeitorias
    assert referencia.imovel.valor / vt_cb == pytest.approx(0.8056953571041997, rel=1e-9)
    assert referencia.conclusao.metodo.value == "comparativo"


def test_unitario_bruto_e_oferta_de_t1_e_c1(referencia: ResultadoCaso) -> None:
    """S1-04.1 e S1-05.1: exemplos do sprint (T1 1.111,11 e C1 3.571,43 antes dos fatores; oferta 0,90)."""
    assert referencia.terreno is not None
    assert referencia.imovel is not None
    t1 = next(h for h in referencia.terreno.amostras if h.id == "T1")
    c1 = next(h for h in referencia.imovel.amostras if h.id == "C1")
    assert t1.unitario_bruto == pytest.approx(1111.11111111111, rel=1e-12)
    assert c1.unitario_bruto == pytest.approx(3571.42857142857, rel=1e-12)
    assert (t1.fator_oferta, c1.fator_oferta) == (0.90, 0.90)


# --- propriedades ------------------------------------------------------------------------------------


@settings(max_examples=80)
@given(
    area=st.floats(min_value=30, max_value=3000),
    idade=st.floats(min_value=0, max_value=120),
    estado=st.sampled_from(list(Estado)),
    padrao=st.sampled_from(list(Padrao)),
    esquina=st.booleans(),
    indice=st.floats(min_value=10, max_value=5000),
)
def test_casa_identica_ao_avaliando_tem_todos_os_fatores_iguais_a_1(  # noqa: PLR0917 - Hypothesis
    area: float, idade: float, estado: Estado, padrao: Padrao, esquina: bool, indice: float
) -> None:
    p = Premissas()
    cub = CUB(
        competencia="x", fonte="x", valores={Padrao.BAIXO: 2300, Padrao.NORMAL: 2807.15, Padrao.ALTO: 3500}
    )
    av = Avaliando(
        area_terreno=500,
        area_construida=area,
        padrao=padrao,
        idade_aparente=idade,
        estado=estado,
        esquina=esquina,
        indice_local=indice,
    )
    a = AmostraImovel(
        id="I",
        fonte="teste",
        natureza=Natureza.TRANSACAO,
        preco=area * 3000,
        area_construida=area,
        padrao=padrao,
        idade_aparente=idade,
        estado=estado,
        esquina=esquina,
        indice_local=indice,
    )
    fd = ross_heidecke(idade, p.vida_util_anos, estado, p.valor_residual).fator
    h = homogeneizar_imovel(a, av, p, cub, fd)
    assert h.fatores == {k: 1.0 for k in h.fatores}
    assert h.neutralizados == ()
    assert h.unitario_homogeneizado == pytest.approx(3000.0, rel=1e-12)


@settings(max_examples=25, deadline=None)
@given(semente=st.integers(min_value=0, max_value=10_000))
def test_ordem_das_amostras_nao_muda_valores_nem_graus(semente: int) -> None:
    ref = _avaliar(_base())
    d = _base()
    rnd = random.Random(semente)
    rnd.shuffle(d["amostras_terreno"])
    rnd.shuffle(d["amostras_imovel"])
    res = _avaliar(d)
    for a, b in ((ref.terreno, res.terreno), (ref.imovel, res.imovel)):
        assert a is not None
        assert b is not None
        assert b.valor == pytest.approx(a.valor, rel=1e-12)
        assert (b.fundamentacao.total, b.fundamentacao.grau, b.precisao) == (
            a.fundamentacao.total,
            a.fundamentacao.grau,
            a.precisao,
        )
        assert set(b.saneamento.excluidas) == set(a.saneamento.excluidas)
    assert res.conclusao is not None
    assert ref.conclusao is not None
    assert res.conclusao.valor_adotado == ref.conclusao.valor_adotado


# --- valores não finitos (QA-021) --------------------------------------------------------------------


_NAO_FINITOS = [
    ('"preco": 500000', '"preco": Infinity'),
    ('"area_terreno": 520.0', '"area_terreno": Infinity'),
    ('"N": 2807.15', '"N": Infinity'),
    ('"id": "sintetico-01"', '"id": "sintetico-01", "outras_benfeitorias": Infinity'),
    ('"id": "sintetico-01"', '"id": "sintetico-01", "valor_referencia_sefaz": Infinity'),
    ('"id": "sintetico-01"', '"id": "sintetico-01", "premissas": {"bdi": Infinity}'),
]


@pytest.mark.xfail(strict=True, reason="QA-021")
@pytest.mark.parametrize(("de", "para"), _NAO_FINITOS, ids=["preco", "area", "cub", "outras", "sefaz", "bdi"])
def test_valor_nao_finito_e_rejeitado_na_validacao(de: str, para: str) -> None:
    texto = CASO.read_text(encoding="utf-8")
    assert de in texto
    with pytest.raises(ValidationError):
        Caso.model_validate_json(texto.replace(de, para, 1))


def test_resultado_do_caso_valido_e_json_estrito(referencia: ResultadoCaso) -> None:
    def recusar(constante: str) -> float:
        raise ValueError(constante)

    json.loads(para_json(referencia), parse_constant=recusar)


# --- premissas (QA-022) ------------------------------------------------------------------------------


@pytest.mark.xfail(strict=True, reason="QA-022")
def test_premissa_absurda_nao_gera_valor_adotado_zero() -> None:
    d = _base()
    d["premissas"] = {"fator_oferta": 1e-7}
    try:
        res = _avaliar(d)
    except (ValidationError, ValueError):
        return
    assert res.conclusao is not None
    assert res.conclusao.valor_adotado > 0


@pytest.mark.xfail(strict=True, reason="QA-022")
def test_premissa_diferente_do_padrao_fica_registrada_na_trilha() -> None:
    d = _base()
    d["premissas"] = {"fator_oferta": 0.80}
    res = _avaliar(d)
    textos = [e.descricao.lower() + json.dumps(e.detalhes, default=str) for e in res.trilha.eventos]
    assert any("oferta" in t for t in textos)


# --- Fd do avaliando igual a zero (QA-026, mesmo cenário de REV-014) ---------------------------------


@pytest.mark.xfail(strict=True, reason="QA-026")
@pytest.mark.parametrize("idade", [70, 80])
def test_avaliando_com_fd_zero_sai_com_codigo_2_sem_traceback(tmp_path: Path, idade: int) -> None:
    d = _base()
    d["premissas"] = {"valor_residual": 0.0}
    d["avaliando"]["idade_aparente"] = idade
    arq = tmp_path / "caso.json"
    arq.write_text(json.dumps(d), encoding="utf-8")
    r = CliRunner().invoke(app, ["calcular", str(arq)])
    assert isinstance(r.exception, SystemExit), repr(r.exception)
    assert r.exit_code == 2
