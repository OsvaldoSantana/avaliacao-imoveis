"""Geometria do lote: frentes, testada e profundidade equivalentes, esquina sem acúmulo e forma (S2-01)."""

from __future__ import annotations

import json
from typing import Any

import pytest
from pydantic import ValidationError
from typer.testing import CliRunner

from avaliacao import geometria, normas
from avaliacao.calculo import avaliar
from avaliacao.cli import app
from avaliacao.fatores import homogeneizar_terreno
from avaliacao.geometria import calcular, coef_profundidade
from avaliacao.modelos import AmostraTerreno, Avaliando, Caso, Natureza, Premissas

from .conftest import RAIZ

CASO_01 = RAIZ / "casos/exemplos/sintetico-01.json"
CASO_02 = RAIZ / "casos/exemplos/sintetico-02.json"
P = Premissas()


def _dados(caminho: Any = CASO_01) -> dict[str, Any]:
    return json.loads(caminho.read_text(encoding="utf-8"))


def _av(**geo: Any) -> dict[str, Any]:
    return {"area_terreno": 360.0, "geometria": geo}


def _uma_frente(*segmentos: float, **extra: Any) -> dict[str, Any]:
    return {"via": "Rua Fictícia", "segmentos": list(segmentos), **extra}


# 1 — o modelo rejeita geometria inválida com o nome do campo


@pytest.mark.parametrize(
    ("avaliando", "campo"),
    [
        (_av(frentes=[_uma_frente(12.0, 0.0)]), "segmentos"),
        (_av(frentes=[_uma_frente(-3.0)]), "segmentos"),
        (_av(frentes=[_uma_frente()]), "segmentos"),
        (_av(frentes=[]), "frentes"),
        (
            _av(frentes=[_uma_frente(10.0, principal=True), _uma_frente(20.0, principal=True)]),
            "mais de uma frente marcada como principal",
        ),
        (_av(frentes=[_uma_frente(10.0), _uma_frente(20.0)]), "marque a principal"),
        ({**_av(frentes=[_uma_frente(12.0)]), "testada": 12.0}, "testada"),
    ],
    ids=[
        "segmento-zero",
        "segmento-negativo",
        "frente-sem-segmento",
        "sem-frentes",
        "duas-principais",
        "sem-principal",
        "testada-e-geometria",
    ],
)
def test_geometria_invalida_e_rejeitada_com_o_campo(avaliando: dict[str, Any], campo: str) -> None:
    with pytest.raises(ValidationError) as erro:
        Avaliando.model_validate(avaliando)
    texto = " ".join(
        ".".join(str(p) for p in e["loc"]) + " " + e["msg"] for e in erro.value.errors(include_input=False)
    )
    assert campo in texto


# 2 — testada e profundidade equivalentes, com valores calculados à mão


def test_lote_retangular_12_x_30_da_os_fatores_do_s1() -> None:
    com_testada = Avaliando(area_terreno=360.0, testada=12.0, esquina=False)
    com_geometria = Avaliando.model_validate(_av(frentes=[_uma_frente(12.0)]))
    geo = calcular(com_geometria)
    assert geo is not None
    assert (geo.testada, geo.profundidade, geo.coef_profundidade) == (12.0, 30.0, 1.0)
    caso = Caso.model_validate(_dados())
    for a in caso.amostras_terreno:  # profundidades das amostras: 25 a 30 m, dentro do intervalo
        s1 = homogeneizar_terreno(a, com_testada, P)
        s2 = homogeneizar_terreno(a, com_geometria, P, geo)
        assert s2.fatores["profundidade"] == 1.0
        assert {k: v for k, v in s2.fatores.items() if k != "profundidade"} == s1.fatores
        assert s2.unitario_homogeneizado == s1.unitario_homogeneizado


def test_lote_irregular_de_esquina_tres_segmentos_na_principal() -> None:
    caso = Caso.model_validate(_dados(CASO_02))
    geo = calcular(caso.avaliando)
    assert geo is not None
    # testada = 8,0 + 6,5 + 4,2 = 18,7 m; profundidade = 380 / 18,7 = 20,3208556... m (< 25 m)
    # coeficiente = (20,3208556 / 25)^0,5 = 0,8128342^0,5 = 0,9015732
    assert geo.testada == pytest.approx(18.7, rel=1e-12)
    assert geo.profundidade == pytest.approx(20.32085561497326, rel=1e-12)
    assert geo.coef_profundidade == pytest.approx(0.9015731942548705, rel=1e-12)
    assert (geo.frentes, geo.esquina_ou_frentes) == (2, True)


# 3 — fator de profundidade: 1,00 no intervalo, expoente fora, nos dois lados e nos limites exatos


@pytest.mark.parametrize(
    ("profundidade", "esperado"),
    [
        (25.0, 1.0),
        (25.0 * (1 - 1e-13), 1.0),  # dentro da tolerância do limite (mesma do fator de área)
        (300 / 12, 1.0),
        (24.99, (24.99 / 25) ** 0.5),
        (20.0, 0.8944271909999159),
        (40.0, 1.0),
        (40.0 * (1 + 1e-13), 1.0),
        (40.01, (40 / 40.01) ** 0.5),
        (50.0, 0.8944271909999159),
        (32.5, 1.0),
    ],
)
def test_coeficiente_de_profundidade(profundidade: float, esperado: float) -> None:
    assert coef_profundidade(profundidade) == pytest.approx(esperado, rel=1e-12)


def test_fator_de_profundidade_da_amostra_e_razao_dos_coeficientes() -> None:
    av = Avaliando.model_validate({"area_terreno": 400.0, "geometria": {"frentes": [_uma_frente(20.0)]}})
    geo = calcular(av)  # profundidade 20 m: coeficiente (20/25)^0,5
    assert geo is not None
    rasa = AmostraTerreno(
        id="A", fonte="teste", natureza=Natureza.OFERTA, preco=1.0, area=500.0, testada=10.0
    )
    h = homogeneizar_terreno(rasa, av, P, geo)  # amostra com 50 m: coeficiente (40/50)^0,5
    assert h.fatores["profundidade"] == pytest.approx(1.0, rel=1e-12)
    sem_testada = AmostraTerreno(id="B", fonte="teste", natureza=Natureza.OFERTA, preco=1.0, area=500.0)
    h = homogeneizar_terreno(sem_testada, av, P, geo)
    assert h.fatores["profundidade"] == 1.0
    assert "profundidade" in h.neutralizados


# 4 — esquina e frentes múltiplas não se acumulam


@pytest.mark.parametrize("esquina", [True, False])
def test_duas_frentes_recebem_um_so_fator(esquina: bool) -> None:
    d = _dados(CASO_02)
    d["avaliando"]["esquina"] = esquina
    caso = Caso.model_validate(d)
    geo = calcular(caso.avaliando)
    assert geo is not None
    meio = next(a for a in caso.amostras_terreno if a.esquina is False)
    h = homogeneizar_terreno(meio, caso.avaliando, caso.premissas, geo)
    c = caso.premissas.coeficiente_esquina
    assert h.fatores["esquina"] == pytest.approx(c, rel=1e-12)
    assert not {"frentes", "frentes_multiplas"} & set(h.fatores)
    outros = 1.0
    for nome, v in h.fatores.items():
        if nome != "esquina":
            outros *= v
    assert h.conjunto == pytest.approx(outros * c, rel=1e-12)
    assert h.conjunto != pytest.approx(outros * c * c, rel=1e-6)
    res = avaliar(caso)
    assert "ESQUINA_OU_FRENTES_MULTIPLAS" in res.trilha.codigos()


def test_esquina_com_uma_frente_so_avisa_inconsistencia() -> None:
    d = _dados(CASO_02)
    d["avaliando"]["geometria"]["frentes"] = [_uma_frente(18.7)]
    res = avaliar(Caso.model_validate(d))
    assert "GEOMETRIA_INCONSISTENTE" in res.trilha.codigos()


# 5 — fator de forma só com forma informada e coeficiente com fonte


@pytest.mark.parametrize("forma", [None, "irregular"])
def test_forma_sem_coeficiente_nao_e_aplicada_e_avisa(forma: str | None) -> None:
    d = _dados(CASO_02)
    if forma is None:
        del d["avaliando"]["geometria"]["forma"]
    else:
        d["avaliando"]["geometria"]["forma"] = forma
    res = avaliar(Caso.model_validate(d))
    assert "FATOR_FORMA_NAO_APLICADO" in res.trilha.codigos()
    assert res.terreno is not None
    assert all("forma" not in h.fatores for h in res.terreno.amostras)


def test_forma_com_coeficiente_no_yaml_e_aplicada(monkeypatch: pytest.MonkeyPatch) -> None:
    original = normas.geometria()
    forma = original.forma.model_copy(update={"coeficientes": {"irregular": 0.9}})
    monkeypatch.setattr(geometria.normas, "geometria", lambda: original.model_copy(update={"forma": forma}))
    res = avaliar(Caso.model_validate(_dados(CASO_02)))
    assert "FATOR_FORMA_NAO_APLICADO" not in res.trilha.codigos()
    assert res.terreno is not None
    assert all(h.fatores["forma"] == 0.9 for h in res.terreno.amostras)


def test_forma_regular_nao_aplica_fator_nem_avisa() -> None:
    d = _dados(CASO_02)
    d["avaliando"]["geometria"]["forma"] = "regular"
    res = avaliar(Caso.model_validate(d))
    assert "FATOR_FORMA_NAO_APLICADO" not in res.trilha.codigos()


# 6 — parâmetros com fonte; os de fonte secundária com conferido: false


def test_parametros_da_geometria_tem_fonte_e_nao_estao_conferidos() -> None:
    g = normas.geometria()
    for bloco in (g.equivalencia, g.profundidade, g.frentes, g.forma):
        assert bloco.fonte
        assert bloco.conferido is False
    assert "IBAPE" in g.profundidade.fonte
    assert "geometria_lote.yaml" in normas.ARQUIVOS


# 8 — sintetico-02 valida, roda na CLI e todo evento da trilha tem fonte


def test_sintetico_02_roda_na_cli_e_a_trilha_tem_fonte() -> None:
    r = CliRunner().invoke(app, ["calcular", str(CASO_02)])
    assert r.exit_code == 0, r.output
    for caminho in (CASO_01, CASO_02):
        res = avaliar(Caso.model_validate(_dados(caminho)))
        assert all(e.fonte for e in res.trilha.eventos), caminho.name
    res = avaliar(Caso.model_validate(_dados(CASO_02)))
    assert {"GEOMETRIA_EQUIVALENTE", "FATOR_PROFUNDIDADE"} <= set(res.trilha.codigos())


def test_esquina_false_com_duas_frentes_avisa_e_vale_nos_dois_metodos() -> None:
    """QA-027 / REV-026: o mesmo lote não pode ser esquina no terreno e meio de quadra no imóvel."""
    d = _dados(CASO_02)
    d["avaliando"]["esquina"] = False
    res = avaliar(Caso.model_validate(d))
    assert "ESQUINA_SOBREPOSTA_PELA_GEOMETRIA" in res.trilha.codigos()
    assert res.imovel is not None
    c = Caso.model_validate(d).premissas.coeficiente_esquina
    meio = {a.id for a in Caso.model_validate(d).amostras_imovel if a.esquina is False}
    fatores = [h.fatores["esquina"] for h in res.imovel.amostras if h.id in meio]
    assert fatores
    assert fatores == pytest.approx([c] * len(fatores), rel=1e-12)
