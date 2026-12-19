"""Conclusão, avisos da trilha e garantias de rastreabilidade (S1-02, S1-08, S1-09; REV-002 a REV-007)."""

import copy
import json
import re
from pathlib import Path
from typing import Any

import pytest
import yaml
from typer.testing import CliRunner

from avaliacao import normas
from avaliacao.calculo import avaliar
from avaliacao.cli import app
from avaliacao.conclusao import arredondamento
from avaliacao.enquadramento import pontos_intervalo, precisao
from avaliacao.modelos import Caso
from avaliacao.saida import hash_resultado

from .conftest import RAIZ

CASO = RAIZ / "casos/exemplos/sintetico-01.json"


def _base() -> dict[str, Any]:
    return copy.deepcopy(json.loads(CASO.read_text(encoding="utf-8")))


def test_conclusao_do_caso_de_referencia(caso_sintetico: Caso) -> None:
    c = avaliar(caso_sintetico).conclusao
    assert c is not None
    assert c.metodo.value == "comparativo"
    assert c.valor_adotado == 1_466_000.0
    assert c.divergencia_metodos == pytest.approx(0.24116391038191473, rel=1e-9)


def test_divergencia_acima_de_15_porcento_gera_aviso(caso_sintetico: Caso) -> None:
    assert "DIVERGENCIA_METODOS" in avaliar(caso_sintetico).trilha.codigos()


def test_fc_arbitrado_avisa_o_fc_observado(caso_sintetico: Caso) -> None:
    aviso = next(e for e in avaliar(caso_sintetico).trilha.eventos if e.codigo == "FC_ARBITRADO")
    assert aviso.detalhes["fc_observado"] == pytest.approx(0.8056953571041997, rel=1e-9)


@pytest.mark.parametrize(("venal", "abaixo"), [(900_000.0, False), (1_500_000.0, True)])
def test_piso_municipal(venal: float, abaixo: bool) -> None:
    d = _base()
    d["bases_municipais"] = [{"descricao": "valor venal IPTU", "valor": venal}]
    d["valor_referencia_sefaz"] = 2_200_000.0
    res = avaliar(Caso.model_validate(d))
    assert res.conclusao is not None
    assert res.conclusao.abaixo_do_piso is abaixo
    assert ("PISO_MUNICIPAL" in res.trilha.codigos()) is abaixo
    assert res.conclusao.diferenca_sefaz == pytest.approx(1_466_000 / 2_200_000 - 1)


def test_fator_isolado_fora_do_intervalo_gera_aviso() -> None:
    d = _base()
    d["amostras_terreno"][0]["indice_local"] = 100.0  # fator de localização 3,0
    res = avaliar(Caso.model_validate(d))
    avisos = [e for e in res.trilha.eventos if e.codigo == "FATOR_FORA_DO_INTERVALO"]
    assert avisos
    assert avisos[0].detalhes["amostra"] == "T1"


def test_residual_zero_com_idade_na_vida_util_e_erro_claro() -> None:
    d = _base()
    d["premissas"] = {"valor_residual": 0.0}
    d["amostras_imovel"][0]["idade_aparente"] = 70
    d["amostras_imovel"][0]["estado"] = "a"
    with pytest.raises(ValueError, match="fator de depreciação zero"):
        avaliar(Caso.model_validate(d))


def test_hash_resultado_reprodutivel_e_sensivel(caso_sintetico: Caso) -> None:
    h = hash_resultado(avaliar(caso_sintetico))
    assert h == hash_resultado(avaliar(caso_sintetico))
    d = _base()
    d["amostras_terreno"][0]["preco"] += 1
    assert hash_resultado(avaliar(Caso.model_validate(d))) != h


def test_esquema_valida_o_caso_sintetico() -> None:
    r = CliRunner().invoke(app, ["esquema"])
    assert r.exit_code == 0
    esquema = json.loads(r.output)
    assert "avaliando" in esquema["properties"]
    assert "fonte" in esquema["$defs"]["AmostraTerreno"]["required"]


def test_todo_bloco_de_norma_tem_fonte() -> None:
    pasta = Path(normas.__file__).parent
    for arquivo in pasta.glob("*.yaml"):
        dados: dict[str, Any] = yaml.safe_load(arquivo.read_text(encoding="utf-8"))
        if "fonte" in dados:
            assert dados["fonte"], arquivo.name
            continue
        blocos: list[dict[str, Any]] = [v for v in dados.values() if isinstance(v, dict)]
        assert blocos, arquivo.name
        assert all(b.get("fonte") for b in blocos), arquivo.name


def test_sem_numeros_normativos_no_codigo() -> None:
    """Os valores das tabelas vivem nos YAML (ADR 0003); nenhum aparece como literal em src/avaliacao/*.py."""
    t = normas.tabelas()
    proibidos = {f"{v:g}" for v in t.chauvenet.criticos.values() if v != int(v)}
    proibidos |= {f"{e.percentual:g}" for e in t.heidecke.estados.values() if e.percentual}
    proibidos |= {"1.25", "2.5", "0.125"}
    # S2-01: limites de profundidade do YAML. O expoente (0,5) coincide com faixas de sanidade das premissas e
    # fica de fora; os limites entram na forma em que um literal float apareceria (25.0, 40.0).
    prof = normas.geometria().profundidade
    proibidos |= {f"{v:.1f}" for v in (prof.minima, prof.maxima)}
    codigo = " ".join(p.read_text(encoding="utf-8") for p in Path(normas.__file__).parents[1].glob("*.py"))
    achados = sorted(n for n in proibidos if re.search(rf"(?<![\w.]){re.escape(n)}(?![\w])", codigo))
    assert achados == []


@pytest.mark.parametrize(
    ("calculado", "adotado", "passo"),
    [(1_466_500.0, 1_467_000.0, 1000.0), (1_466_499.99, 1_466_000.0, 1000.0), (4_678.0, 4_700.0, 100.0)],
    ids=["meio-para-cima", "abaixo-do-meio", "passo-reduzido-pelo-limite-de-1%"],
)
def test_arredondamento_meio_para_cima_e_limite(calculado: float, adotado: float, passo: float) -> None:
    assert arredondamento(calculado) == (adotado, passo)


def test_avaliando_sem_esquina_e_topografia_gera_aviso() -> None:
    d = _base()
    del d["avaliando"]["esquina"]
    del d["avaliando"]["topografia"]
    avisos = [e for e in avaliar(Caso.model_validate(d)).trilha.avisos() if e.codigo == "PADRAO_DO_AVALIANDO"]
    assert {e.detalhes["campo"] for e in avisos} == {"esquina", "topografia"}


def test_chauvenet_por_formula_acima_de_30_dados_gera_aviso() -> None:
    d = _base()
    base = d["amostras_terreno"][0]
    d["amostras_terreno"] = [{**base, "id": f"T{i}", "preco": base["preco"] + i * 1000} for i in range(31)]
    res = avaliar(Caso.model_validate(d))
    assert "CHAUVENET_POR_FORMULA" in res.trilha.codigos()


def test_comparativo_insuficiente_nao_entra_na_conclusao_com_metodo_informado() -> None:
    d = _base()
    d["amostras_imovel"] = d["amostras_imovel"][:2]
    d["metodo_adotado"] = "comparativo"
    with pytest.raises(ValueError, match="abaixo do mínimo"):
        avaliar(Caso.model_validate(d))


def test_nenhum_evento_da_trilha_sem_fonte(caso_sintetico: Caso) -> None:
    assert [e.codigo for e in avaliar(caso_sintetico).trilha.eventos if not e.fonte] == []


def test_cli_nao_mostra_variaveis_locais_em_traceback() -> None:
    assert app.pretty_exceptions_show_locals is False


def test_limites_de_enquadramento_com_tolerancia_de_ponto_flutuante() -> None:
    assert precisao(0.30000000000000004) == "III"
    assert pontos_intervalo([0.7999999999999999, 1.2500000000000002]) == 3


def test_benfeitorias_sem_area_construida_nao_e_lote_vago() -> None:
    """REV-028: com benfeitorias, o valor do terreno sozinho não pode virar o valor do imóvel."""
    d = json.loads((RAIZ / "casos/exemplos/sintetico-01.json").read_text(encoding="utf-8"))
    del d["avaliando"]["area_construida"]
    d["amostras_imovel"] = []
    d["benfeitorias"] = [
        {"descricao": "casa", "area": 300.0, "padrao": "N", "idade_aparente": 10, "estado": "c"},
    ]
    res = avaliar(Caso.model_validate(d))
    assert res.conclusao is not None
    assert res.evolutivo is not None
    assert res.conclusao.metodo.value == "evolutivo"
    assert "METODO_ESCOLHIDO_PELO_MOTOR" in res.trilha.codigos()
