"""Memória de cálculo em Excel (S2-04): abas, fórmulas vivas, recálculo no LibreOffice e hashes."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
from functools import cache
from pathlib import Path
from typing import Any

import pytest
from openpyxl import load_workbook
from typer.testing import CliRunner

from avaliacao import geometria, normas
from avaliacao.calculo import ResultadoCaso, ResultadoFatores, avaliar
from avaliacao.cli import app
from avaliacao.depreciacao import ross_heidecke
from avaliacao.memoria import ABAS, Mapa, gerar
from avaliacao.modelos import Caso
from avaliacao.saida import hash_resultado

from .conftest import RAIZ

CASOS = {n: RAIZ / f"casos/exemplos/{n}.json" for n in ("sintetico-01", "sintetico-02")}
FIXTURE: dict[str, Any] = json.loads((RAIZ / "tests/dados/referencia-planilha-kit.json").read_text("utf-8"))
SOFFICE = shutil.which("soffice")
NO_CI = bool(os.environ.get("CI"))


@cache
def _caso(nome: str) -> Caso:
    return Caso.model_validate_json(CASOS[nome].read_text(encoding="utf-8"))


@cache
def _res(nome: str) -> ResultadoCaso:
    return avaliar(_caso(nome))


def _metodo(res: ResultadoCaso, nome: str) -> ResultadoFatores:
    r = res.terreno if nome == "terreno" else res.imovel
    assert r is not None
    return r


def valor_do_motor(caso: Caso, res: ResultadoCaso, chave: str) -> object:  # noqa: PLR0911, PLR0912
    """O mesmo número que o motor grava no resultado.json, pela chave do mapa da memória."""
    p = chave.split(".")
    if p[0] == "hash_entradas":
        return res.hash_entradas
    if p[0] == "hash_resultado":
        return hash_resultado(res)
    if p[0] == "hash_normas":
        return normas.hash_normas()
    if p[0] == "geometria":
        geo = geometria.calcular(caso.avaliando)
        assert geo is not None
        return getattr(geo, p[1])
    if p[0] == "avaliando":
        av, pr = caso.avaliando, caso.premissas
        assert av.idade_aparente is not None
        assert av.estado is not None
        return getattr(
            ross_heidecke(av.idade_aparente, pr.vida_util_anos, av.estado, pr.valor_residual), p[2]
        )
    if p[0] in {"terreno", "imovel"}:
        r = _metodo(res, p[0])
        if p[1] == "amostra":
            h = next(a for a in r.amostras if a.id == p[2])
            if p[3] in h.fatores:
                return h.fatores[p[3]]
            if p[3] == "razao_chauvenet":
                return r.saneamento.razoes[p[2]]
            if p[3] == "entra":
                return 0 if p[2] in r.saneamento.excluidas else 1
            return getattr(h, p[3])
        if p[1] == "fundamentacao":
            if len(p) == 2:
                return r.fundamentacao.grau or "sem grau"
            if p[2] == "total":
                return r.fundamentacao.total
            return r.fundamentacao.itens[int(p[2].removeprefix("item_"))]
        if p[1] == "precisao":
            return r.precisao or "sem grau"
        if p[1] in {"valor", "unitario"}:
            return getattr(r, p[1])
        return getattr({"saneamento": r.saneamento, "estimativa": r.estimativa, "campo": r.campo}[p[1]], p[2])
    if p[0] == "evolutivo":
        ev = res.evolutivo
        assert ev is not None
        if p[1] == "custo_novo":
            return ev.benfeitorias[0].custo_novo
        if p[1] == "fc_observado":
            assert res.imovel is not None
            return res.imovel.valor / (ev.valor_terreno + ev.custo_benfeitorias)
        return getattr(ev, p[1])
    assert res.conclusao is not None
    v = getattr(res.conclusao, p[1])
    return v.value if p[1] == "metodo" else v


# 1 — comando e abas


def test_comando_grava_a_memoria_com_as_abas(tmp_path: Path) -> None:
    r = CliRunner().invoke(app, ["memoria", str(CASOS["sintetico-01"]), "--saida", str(tmp_path)])
    assert r.exit_code == 0, r.output
    wb = load_workbook(tmp_path / "memoria.xlsx")
    assert tuple(wb.sheetnames) == ABAS == (
        "Caso", "Terreno", "Imovel", "Evolutivo", "Enquadramento", "Conclusao", "Normas", "Trilha",
    )  # fmt: skip


# 2 — fórmulas vivas, não valores colados

FORMULAS = (
    ".unitario_bruto", ".fator_oferta", ".area", ".testada", ".profundidade", ".topografia", ".esquina",
    ".localizacao", ".padrao", ".conservacao", ".forma", ".conjunto", ".unitario_homogeneizado",
    ".estimativa.media", ".estimativa.desvio", ".estimativa.coef_variacao", ".estimativa.t_student",
    ".estimativa.ic_inferior", ".estimativa.ic_superior", ".estimativa.amplitude_relativa", ".campo.inferior",
    ".campo.superior", "evolutivo.custo_benfeitorias", "evolutivo.valor_terreno", "evolutivo.valor",
    "conclusao.valor_adotado", "terreno.valor", "imovel.valor",
    # REV-029: graus, itens calculados e método também são fórmulas, para o recálculo provar alguma coisa
    ".fundamentacao", ".item_2", ".item_4", ".precisao", "conclusao.metodo", "conclusao.valor_calculado",
)  # fmt: skip


@pytest.mark.parametrize("nome", list(CASOS))
def test_grandezas_calculadas_sao_formulas(nome: str) -> None:
    wb, mapa = gerar(_caso(nome), _res(nome))
    alvo = sorted(k for k in mapa if k.endswith(FORMULAS) or k in FORMULAS)
    assert len(alvo) > 60
    nao = [k for k in alvo if wb[mapa[k][0]][mapa[k][1]].data_type != "f"]
    assert nao == []


def test_profundidade_e_forma_viram_formulas_no_sintetico_02(monkeypatch: pytest.MonkeyPatch) -> None:
    original = normas.geometria()
    forma = original.forma.model_copy(update={"coeficientes": {"irregular": 0.9}})
    monkeypatch.setattr(geometria.normas, "geometria", lambda: original.model_copy(update={"forma": forma}))
    caso = _caso("sintetico-02")
    wb, mapa = gerar(caso, avaliar(caso))
    for campo in ("profundidade", "forma"):
        aba, cel = mapa[f"terreno.amostra.T1.{campo}"]
        assert wb[aba][cel].data_type == "f"


# 4 — parâmetros com fonte na aba Normas


def test_aba_normas_traz_parametros_com_fonte() -> None:
    wb, _ = gerar(_caso("sintetico-01"), _res("sintetico-01"))
    ws = wb["Normas"]
    linhas = [(r[0].value, r[1].value, r[2].value) for r in ws.iter_rows(min_row=4, max_col=3) if r[0].value]
    assert len(linhas) >= 20
    assert all(fonte for _, _, fonte in linhas)
    valores = {rot: v for rot, v, _ in linhas}
    assert valores["Nível de confiança"] == normas.nbr().precisao.nivel_confianca
    assert valores["Campo de arbítrio (amplitude)"] == normas.nbr().campo_arbitrio.amplitude


# 5 — hashes iguais aos do resultado.json


def test_hashes_iguais_aos_do_resultado(tmp_path: Path) -> None:
    caso = CASOS["sintetico-01"]
    assert CliRunner().invoke(app, ["calcular", str(caso), "--saida", str(tmp_path)]).exit_code == 0
    assert CliRunner().invoke(app, ["memoria", str(caso), "--saida", str(tmp_path)]).exit_code == 0
    resultado = json.loads((tmp_path / "resultado.json").read_text(encoding="utf-8"))
    _, mapa = gerar(_caso("sintetico-01"), _res("sintetico-01"))
    ws = load_workbook(tmp_path / "memoria.xlsx")
    lido = {k: ws[mapa[k][0]][mapa[k][1]].value for k in ("hash_entradas", "hash_resultado", "hash_normas")}
    assert lido == {
        "hash_entradas": resultado["hash_entradas"],
        "hash_resultado": resultado["hash_resultado"],
        "hash_normas": resultado["ambiente"]["hash_normas"],
    }


# 3, 6 e 7 — recalculada no LibreOffice, confere com o motor


def _recalcular(origem: Path, pasta: Path) -> Path:
    assert SOFFICE is not None
    subprocess.run(
        [SOFFICE, f"-env:UserInstallation={(pasta / 'perfil').as_uri()}", "--headless", "--calc",
         "--convert-to", "xlsx", "--outdir", str(pasta / "recalculada"), str(origem)],
        check=True, capture_output=True, timeout=180,
    )  # fmt: skip
    return pasta / "recalculada" / origem.name


def _comparar(nome: str, mapa: Mapa, recalculada: Path) -> list[str]:
    wb = load_workbook(recalculada, data_only=True)
    caso, res = _caso(nome), _res(nome)
    erros: list[str] = []
    for chave, (aba, cel) in sorted(mapa.items()):
        lido, esperado = wb[aba][cel].value, valor_do_motor(caso, res, chave)
        if esperado is None:
            ok = lido in (None, "")
        elif isinstance(esperado, bool | str):
            ok = lido == esperado
        else:
            assert isinstance(esperado, int | float)
            ok = isinstance(lido, int | float) and lido == pytest.approx(esperado, rel=1e-9, abs=1e-12)
        if not ok:
            erros.append(f"{chave}: planilha {lido!r} x motor {esperado!r}")
    return erros


@pytest.mark.skipif(
    SOFFICE is None and not NO_CI, reason="LibreOffice (soffice) não instalado; no CI ele é exigido"
)
@pytest.mark.parametrize("nome", list(CASOS))
def test_memoria_recalculada_confere_com_o_motor(nome: str, tmp_path: Path) -> None:
    wb, mapa = gerar(_caso(nome), _res(nome))
    origem = tmp_path / "memoria.xlsx"
    wb.save(origem)
    assert _comparar(nome, mapa, _recalcular(origem, tmp_path)) == []
    if nome == "sintetico-01":
        fixture = set(FIXTURE["grandezas"])
        assert fixture - set(mapa) == set()
        for chave in ("terreno.fundamentacao", "terreno.precisao", "conclusao.metodo"):
            assert chave in mapa
        excluidas = {
            k.split(".")[2] for k in mapa if k.startswith("terreno.amostra.") and k.endswith(".entra")
        }
        assert excluidas == {a.id for a in _res(nome).terreno.amostras}  # pyright: ignore[reportOptionalMemberAccess]


def test_xlsx_gerado_fica_fora_do_git() -> None:
    saida = subprocess.run(
        ["git", "check-ignore", "-q", "qualquer/memoria.xlsx"], cwd=RAIZ, check=False, capture_output=True
    )
    assert saida.returncode == 0


@pytest.mark.skipif(
    SOFFICE is None and not NO_CI, reason="LibreOffice (soffice) não instalado; no CI ele é exigido"
)
def test_arredondamento_com_passo_que_nao_e_potencia_de_10(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """REV-037: passo de R$ 500 nas premissas; a memória não pode arredondar a R$ 1.000."""
    original = normas.premissas_padrao()
    monkeypatch.setattr(
        normas, "premissas_padrao", lambda: original.model_copy(update={"arredondamento_valor": 500.0})
    )
    caso = _caso("sintetico-01")
    res = avaliar(caso)
    assert res.conclusao is not None
    wb, mapa = gerar(caso, res)
    origem = tmp_path / "memoria.xlsx"
    wb.save(origem)
    lido = load_workbook(_recalcular(origem, tmp_path), data_only=True)
    aba, cel = mapa["conclusao.valor_adotado"]
    assert lido[aba][cel].value == pytest.approx(res.conclusao.valor_adotado, abs=1e-6)
    assert res.conclusao.valor_adotado % 500 == 0
