#!/usr/bin/env python3
"""Gera tests/dados/referencia-planilha-kit.json a partir da planilha do kit já preenchida e recalculada.

Uso: python3 scripts/extrair_referencia.py <planilha.xlsx> <planilha.py do kit>

A planilha do kit fica fora do Git porque o kit também gera a versão com os dados do caso piloto;
só os números do caso sintético entram aqui. Para refazer: gerar a planilha-modelo com
`python3 planilha.py ref.xlsx`, preencher as entradas de casos/exemplos/sintetico-01.json,
recalcular no LibreOffice e rodar este script.
"""

import hashlib
import json
import sys
from pathlib import Path

import openpyxl

TER = {
    "unitario_bruto": "O",
    "fator_oferta": "P",
    "area": "Q",
    "testada": "R",
    "topografia": "S",
    "esquina": "T",
    "localizacao": "U",
    "conjunto": "V",
    "unitario_homogeneizado": "W",
    "razao_chauvenet": "X",
}
IMO = {
    "unitario_bruto": "Q",
    "fator_oferta": "R",
    "area": "S",
    "padrao": "T",
    "conservacao": "U",
    "esquina": "V",
    "localizacao": "W",
    "conjunto": "X",
    "unitario_homogeneizado": "Y",
    "razao_chauvenet": "Z",
}
# Grandezas que precisam de tolerância maior que 1e-11. Em 19/12/2026 nenhuma precisou, nem as que dependem do
# t de Student (TINV do LibreOffice x scipy); se alguma precisar, entra aqui com o motivo.
TOL_FROUXA: set[str] = set()


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def main() -> None:
    xlsx, kit = Path(sys.argv[1]), Path(sys.argv[2])
    wb = openpyxl.load_workbook(xlsx, data_only=True)
    t, i, e, p = wb["Terreno"], wb["Imovel"], wb["Evolutivo"], wb["Parametros"]
    c = lambda ws, r: float(ws.cell(r, 3).value)  # noqa: E731
    g: dict[str, float] = {}
    for nome, ws, cols, ids in (("terreno", t, TER, "T"), ("imovel", i, IMO, "C")):
        for k in range(6):
            for campo, col in cols.items():
                v = ws[f"{col}{6 + k}"].value
                if isinstance(v, (int, float)):
                    g[f"{nome}.amostra.{ids}{k + 1}.{campo}"] = float(v)
        g[f"{nome}.saneamento.n_inicial"] = c(ws, 40)
        g[f"{nome}.saneamento.media_inicial"] = c(ws, 41)
        g[f"{nome}.saneamento.desvio_inicial"] = c(ws, 42)
        g[f"{nome}.saneamento.critico"] = c(ws, 43)
        g[f"{nome}.estimativa.n"] = c(ws, 44)
        for r, campo in (
            (45, "media"),
            (46, "desvio"),
            (47, "coef_variacao"),
            (48, "t_student"),
            (49, "ic_inferior"),
            (50, "ic_superior"),
            (51, "amplitude_relativa"),
        ):
            g[f"{nome}.estimativa.{campo}"] = c(ws, r)
        g[f"{nome}.campo.inferior"] = c(ws, 57)
        g[f"{nome}.campo.superior"] = c(ws, 58)
        g[f"{nome}.valor"] = c(ws, 62)
    for r, campo in ((38, "idade_relativa"), (39, "ross"), (40, "heidecke"), (41, "k"), (42, "fator")):
        g[f"avaliando.depreciacao.{campo}"] = float(p.cell(r, 2).value)
    g["evolutivo.custo_novo"] = float(e["N10"].value)
    g["evolutivo.custo_benfeitorias"] = float(e["O19"].value)
    g["evolutivo.valor"] = float(e["B25"].value)
    g["evolutivo.fc_observado"] = float(e["B24"].value)
    vc = g["imovel.valor"]
    g["conclusao.valor_calculado"] = vc
    g["conclusao.valor_adotado"] = float(round(vc, -3))
    g["conclusao.divergencia_metodos"] = (g["evolutivo.valor"] - vc) / vc
    g["conclusao.diferenca_sefaz"] = (round(vc, -3) - 2_200_000) / 2_200_000
    tol = {k: (1e-9 if any(f in k for f in TOL_FROUXA) else 1e-11) for k in g}
    ref = {
        "origem": {
            "planilha_sha256": sha(xlsx),
            "kit_planilha_py_sha256": sha(kit),
            "extraido_em": "2026-12-19",
            "como_refazer": __doc__.strip().splitlines()[2:],
            "tolerancia": "1e-11 relativa em todas as grandezas; nenhuma precisou de mais (ver TOL_FROUXA)",
        },
        "tolerancias": tol,
        "grandezas": g,
        "graus": {
            "terreno": {
                "itens": {"1": 2, "2": 2, "3": 2, "4": 3},
                "total": 9,
                "fundamentacao": "II",
                "precisao": "III",
                "excluidas": ["T6"],
                "critico": 1.73,
            },
            "imovel": {
                "itens": {"1": 2, "2": 2, "3": 2, "4": 2},
                "total": 8,
                "fundamentacao": "II",
                "precisao": "III",
                "excluidas": [],
                "critico": 1.73,
            },
            "conclusao": {"metodo": "comparativo", "abaixo_do_piso": False, "piso": 900000.0},
        },
    }
    Path("tests/dados/referencia-planilha-kit.json").write_text(
        json.dumps(ref, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(len(g), "grandezas")


if __name__ == "__main__":
    main()
