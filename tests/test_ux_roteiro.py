"""S2-06: estrutura do roteiro do teste de usabilidade, do SUS e do CSV de respostas."""

import re

from .conftest import RAIZ

ROTEIRO = (RAIZ / "docs/ux/roteiro-teste.md").read_text(encoding="utf-8")


def test_cinco_tarefas_com_criterio_e_tempo() -> None:
    secoes = re.split(r"^## ", ROTEIRO, flags=re.MULTILINE)
    tarefas = [s for s in secoes if re.match(r"Tarefa \d", s)]
    assert [re.match(r"Tarefa (\d)", t).group(1) for t in tarefas] == ["1", "2", "3", "4", "5"]  # pyright: ignore[reportOptionalMemberAccess]
    for t in tarefas:
        assert "Critério de sucesso" in t
        assert "Tempo-limite" in t
        assert "Termina em" in t
    assert any("amostra-invalida" in t for t in tarefas)


def test_sus_tem_dez_itens_e_regra_de_pontuacao() -> None:
    sus = ROTEIRO.split("## Questionário SUS")[1].split("\n## ")[0]
    itens = re.findall(r"^(\d+)\. ", sus, flags=re.MULTILINE)
    assert itens == [str(i) for i in range(1, 11)]
    assert "2,5" in sus
    assert "ímpares" in sus


def test_csv_modelo_tem_o_cabecalho_e_so_codigos() -> None:
    linhas = (RAIZ / "docs/ux/sus-respostas-modelo.csv").read_text(encoding="utf-8").splitlines()
    q = ";".join(f"q{i}" for i in range(1, 11))
    assert linhas[0] == f"participante;tarefa;sucesso;tempo_s;{q}"
    assert all(re.match(r"P\d+;", linha) for linha in linhas[1:])


def test_sus_so_na_linha_da_tarefa_sus() -> None:
    """REV-038: q1 a q10 só na linha tarefa = SUS, para cada participante pesar uma vez na média."""
    linhas = [
        ln.split(";")
        for ln in (RAIZ / "docs/ux/sus-respostas-modelo.csv").read_text("utf-8").splitlines()[1:]
    ]
    for c in linhas:
        respostas = [x for x in c[4:] if x]
        assert (len(respostas) == 10) is (c[1] == "SUS")
        assert not respostas or c[1] == "SUS"
