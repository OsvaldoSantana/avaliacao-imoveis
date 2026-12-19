"""Importação do CSV de captura (S2-03): critérios de aceite 1 a 8 do sprint 2."""

from __future__ import annotations

from pathlib import Path

import pytest
from typer.testing import CliRunner

from avaliacao.calculo import avaliar
from avaliacao.cli import app
from avaliacao.importacao import ColunaProibidaError, Relatorio, importar
from avaliacao.modelos import Caso

from .conftest import RAIZ

BASE = RAIZ / "casos/exemplos/sintetico-01.json"
MODELO = RAIZ / "casos/exemplos/captura-modelo.csv"
ERROS = RAIZ / "casos/exemplos/captura-erros.csv"
CAB = (
    "id;tipo;fonte;data_coleta;print;endereco;natureza;preco;area_terreno;area_construida;testada;"
    "padrao;idade_aparente;estado;esquina;topografia;indice_local;usar;confirmada"
)


def _base() -> Caso:
    return Caso.model_validate_json(BASE.read_text(encoding="utf-8"))


def _terreno(id_: str, preco: str, area: str = "100", **extra: str) -> str:
    c = {
        "fonte": f"https://exemplo.invalido/{id_}",
        "data": "2026-12-01",
        "endereco": f"Rua Exemplo, Qd. {id_}, Bairro Fictício",
        "usar": "S",
        "confirmada": "",
        "esquina": "",
    }
    c.update(extra)
    return (
        f"{id_};terreno;{c['fonte']};{c['data']};prints/{id_}.png;{c['endereco']};oferta;{preco};{area};;;;;;"
        f"{c['esquina']};;;{c['usar']};{c['confirmada']}"
    )


def _csv(*linhas: str) -> str:
    return "\n".join((CAB, *linhas)) + "\n"


def _importar(*linhas: str) -> tuple[Caso, Relatorio]:
    return importar(_csv(*linhas), _base())


def _usar(caso: Caso) -> dict[str, bool]:
    return {a.id: a.usar for a in [*caso.amostras_terreno, *caso.amostras_imovel]}


def _codigos(rel: Relatorio, id_: str) -> set[str]:
    return {o.codigo for o in rel.avisos if o.id == id_}


# 1 — comando grava um caso válido e não sobrescreve sem --sobrescrever


def test_comando_grava_caso_valido_e_protege_a_saida(tmp_path: Path) -> None:
    saida = tmp_path / "caso.json"
    args = ["importar", str(MODELO), "--caso", str(BASE), "--saida", str(saida)]
    r = CliRunner().invoke(app, args)
    assert r.exit_code == 0, r.output
    caso = Caso.model_validate_json(saida.read_text(encoding="utf-8"))
    assert [a.id for a in caso.amostras_terreno] == ["T1"]
    assert caso.amostras_terreno[0].evidencia == "prints/T1.png"
    antes = saida.read_bytes()
    r = CliRunner().invoke(app, args)
    assert r.exit_code == 1
    assert "--sobrescrever" in r.output
    assert saida.read_bytes() == antes
    saida.write_text("{}", encoding="utf-8")
    r = CliRunner().invoke(app, [*args, "--sobrescrever"])
    assert r.exit_code == 0, r.output
    Caso.model_validate_json(saida.read_text(encoding="utf-8"))


# 2 — coluna obrigatória ausente ou vazia rejeita a linha, com número da linha e coluna


def test_csv_de_erros_rejeita_cada_linha_com_linha_e_coluna() -> None:
    _, rel = importar(ERROS.read_text(encoding="utf-8"), _base())
    por_linha = {o.linha: o for o in rel.rejeicoes}
    esperado = {
        2: "preco",
        3: "fonte",
        4: "preco",
        5: "area_terreno",
        6: "area_construida",
        7: "tipo",
        8: "data_coleta",
        9: "natureza",
        10: "preco",
        11: "usar",
        12: "print",
    }
    assert {n: o.coluna for n, o in por_linha.items()} == esperado
    for o in rel.rejeicoes:
        assert o.coluna is not None
        assert o.coluna in o.descricao
    assert (rel.lidas, rel.importadas, rel.rejeitadas) == (11, 0, 11)
    assert "linha 6" in rel.texto()


def test_coluna_obrigatoria_ausente_do_cabecalho_rejeita_todas_as_linhas() -> None:
    cab = CAB.replace("print;", "")
    linha = _terreno("T1", "100000").replace("prints/T1.png;", "")
    _, rel = importar(f"{cab}\n{linha}\n", _base())
    assert [(o.linha, o.coluna) for o in rel.rejeicoes] == [(2, "print")]


# 3 — duplicata entra com usar = false e AMOSTRA_DUPLICADA


def test_duplicata_por_url_e_por_endereco_preco_area() -> None:
    caso, rel = _importar(
        _terreno("T1", "100000"),
        _terreno("T2", "120000", fonte="https://exemplo.invalido/T1/"),
        _terreno("T3", "130000", fonte="placa", endereco="Rua Igual, Qd. 9"),
        _terreno("T4", "130000", fonte="corretor", endereco="rua igual qd 9"),
        _terreno("T5", "130000", fonte="placa", endereco="Rua Igual, Qd. 9", area="101"),
    )
    assert _usar(caso) == {"T1": True, "T2": False, "T3": True, "T4": False, "T5": True}
    assert "AMOSTRA_DUPLICADA" in _codigos(rel, "T2")
    assert "AMOSTRA_DUPLICADA" in _codigos(rel, "T4")
    assert "AMOSTRA_DUPLICADA" not in _codigos(rel, "T5")


# 4 — preço ou área ≤ 0 rejeita; faixa de plausibilidade dos dois lados de cada limite


@pytest.mark.parametrize(("preco", "area", "coluna"), [("0", "100", "preco"), ("1000", "0", "area_terreno")])
def test_preco_ou_area_nao_positivos_rejeitam(preco: str, area: str, coluna: str) -> None:
    _, rel = _importar(_terreno("T1", preco, area))
    assert [(o.linha, o.coluna) for o in rel.rejeicoes] == [(2, coluna)]


@pytest.mark.parametrize(
    ("preco_baixo", "preco_alto", "esperado"),
    [
        ("50000", "200000", (True, True)),  # exatamente 0,50 e 2,00 da mediana: dentro
        ("49999", "200001", (False, False)),  # logo abaixo e logo acima: fora
    ],
)
def test_faixa_de_plausibilidade_nos_dois_limites(
    preco_baixo: str, preco_alto: str, esperado: tuple[bool, bool]
) -> None:
    comuns = [_terreno(f"M{i}", "100000") for i in range(5)]
    caso, rel = _importar(*comuns, _terreno("B", preco_baixo), _terreno("A", preco_alto))
    usar = _usar(caso)
    assert (usar["B"], usar["A"]) == esperado
    for id_, ok in (("B", esperado[0]), ("A", esperado[1])):
        assert ("UNITARIO_IMPLAUSIVEL" in _codigos(rel, id_)) is not ok
    assert all(usar[f"M{i}"] for i in range(5))


def test_poucas_amostras_nao_verificam_a_faixa_e_avisam() -> None:
    caso, rel = _importar(_terreno("T1", "100000"), _terreno("T2", "900000"))
    assert all(_usar(caso).values())
    assert any(o.codigo == "PLAUSIBILIDADE_NAO_VERIFICADA" for o in rel.avisos)


# 5 — confirmação humana


def test_importador_nunca_liga_amostra_marcada_n() -> None:
    caso, _ = _importar(_terreno("T1", "100000", usar="N", confirmada="S"))
    assert _usar(caso) == {"T1": False}


def test_aviso_de_qualidade_so_entra_no_calculo_com_confirmacao() -> None:
    comuns = [_terreno(f"M{i}", "100000") for i in range(5)]
    caso, rel = _importar(*comuns, _terreno("X", "900000"), _terreno("Y", "900000", confirmada="S"))
    assert _usar(caso)["X"] is False
    assert _usar(caso)["Y"] is True
    assert "AVISO_CONFIRMADO" in _codigos(rel, "Y")
    res = avaliar(caso)
    assert res.terreno is not None
    usadas = {a.id for a in res.terreno.amostras}
    assert "X" not in usadas
    assert "Y" in usadas


# 6 — coluna de contato ou desconhecida: código 2, sem ecoar o conteúdo


@pytest.mark.parametrize("coluna", ["nome", "telefone", "email", "anunciante", "contato", "Observacao"])
def test_coluna_de_contato_ou_desconhecida_para_tudo(tmp_path: Path, coluna: str) -> None:
    conteudo = "conteudo-sigiloso-xyz"
    csv = tmp_path / "captura.csv"
    csv.write_text(f"{CAB};{coluna}\n{_terreno('T1', '100000')};{conteudo}\n", encoding="utf-8")
    saida = tmp_path / "caso.json"
    r = CliRunner().invoke(app, ["importar", str(csv), "--caso", str(BASE), "--saida", str(saida)])
    assert r.exit_code == 2
    assert coluna.lower() in r.output
    assert conteudo not in r.output
    assert not saida.exists()
    with pytest.raises(ColunaProibidaError):
        importar(csv.read_text(encoding="utf-8"), _base())


# 7 — separador, decimal com vírgula, BOM e os quatro números do relatório


def test_formato_brasileiro_bom_e_relatorio(tmp_path: Path) -> None:
    texto = _csv(
        _terreno("T1", "1.500.000,00", "1.000"),
        _terreno("T2", "1500000,5", "1000,25"),
        _terreno("T3", "0", "1000"),
        _terreno("T4", "1400000", "1000", usar="N"),
    )
    csv = tmp_path / "captura.csv"
    csv.write_bytes("\ufeff".encode() + texto.encode("utf-8"))
    saida = tmp_path / "caso.json"
    r = CliRunner().invoke(app, ["importar", str(csv), "--caso", str(BASE), "--saida", str(saida)])
    assert r.exit_code == 0, r.output
    for linha in ("Linhas lidas: 4", "Importadas: 3", "Com usar = false: 1", "Rejeitadas: 1"):
        assert linha in r.output
    caso = Caso.model_validate_json(saida.read_text(encoding="utf-8"))
    t1, t2 = caso.amostras_terreno[0], caso.amostras_terreno[1]
    assert (t1.preco, t1.area) == (1_500_000.0, 1000.0)
    assert (t2.preco, t2.area) == (1_500_000.5, 1000.25)


# 8 — coleta posterior à data de referência


def test_coleta_posterior_a_data_de_referencia_avisa() -> None:
    data_ref = _base().data_referencia.isoformat()
    _, rel = _importar(_terreno("T1", "100000", data=data_ref), _terreno("T2", "100000", data="2099-01-01"))
    assert "DATA_COLETA_POSTERIOR" not in _codigos(rel, "T1")
    assert "DATA_COLETA_POSTERIOR" in _codigos(rel, "T2")


# Bordas


def test_id_repetido_rejeita_a_segunda_linha() -> None:
    caso, rel = _importar(_terreno("T1", "100000"), _terreno("T1", "110000", fonte="placa"))
    assert [a.id for a in caso.amostras_terreno] == ["T1"]
    assert [(o.linha, o.codigo) for o in rel.rejeicoes] == [(3, "ID_REPETIDO")]


def test_celulas_a_mais_rejeitam_a_linha() -> None:
    _, rel = _importar(_terreno("T1", "100000") + ";sobra")
    assert [o.codigo for o in rel.rejeicoes] == ["LINHA_INVALIDA"]


def test_coluna_de_outro_tipo_e_ignorada_com_aviso() -> None:
    linha = "C1;casa;placa;2026-12-01;prints/C1.png;Rua X, Qd. 1;oferta;900000;400;300;12;N;10;c;N;plano;;S;"
    caso, rel = _importar(linha)
    assert caso.amostras_imovel[0].area_terreno == 400.0
    assert "COLUNA_IGNORADA" in _codigos(rel, "C1")


def test_caso_resultante_invalido_nao_grava(tmp_path: Path) -> None:
    linha = "C1;casa;placa;2026-12-01;prints/C1.png;Rua X, Qd. 1;oferta;900000;;300;;A;10;c;;;;S;"
    base = _base().model_dump(mode="json")
    base["cub"]["valores"] = {"N": base["cub"]["valores"]["N"]}
    base["amostras_imovel"] = []
    base["benfeitorias"] = None
    arq_base = tmp_path / "base.json"
    arq_base.write_text(Caso.model_validate(base).model_dump_json(), encoding="utf-8")
    csv = tmp_path / "captura.csv"
    csv.write_text(_csv(linha), encoding="utf-8")
    saida = tmp_path / "caso.json"
    r = CliRunner().invoke(app, ["importar", str(csv), "--caso", str(arq_base), "--saida", str(saida)])
    assert r.exit_code == 1
    assert "Nada gravado" in r.output
    assert not saida.exists()


def test_csv_que_nao_e_utf8_da_codigo_2(tmp_path: Path) -> None:
    csv = tmp_path / "captura.csv"
    csv.write_bytes(_csv(_terreno("T1", "100000")).replace("í", "\u00ed").encode("latin-1"))
    r = CliRunner().invoke(
        app, ["importar", str(csv), "--caso", str(BASE), "--saida", str(tmp_path / "c.json")]
    )
    assert r.exit_code == 2


def test_csv_sem_cabecalho_nao_repete_o_conteudo_da_primeira_linha() -> None:
    """REV-036: a mensagem não pode trazer endereço, URL ou telefone digitados na primeira linha."""
    linha = _terreno("T1", "100000", endereco="Rua Sigilosa Xyz")
    with pytest.raises(ColunaProibidaError) as erro:
        importar(linha + "\n" + linha.replace("T1", "T2") + "\n", _base())
    assert "cabeçalho ausente" in str(erro.value)
    assert "sigilosa" not in str(erro.value).lower()
