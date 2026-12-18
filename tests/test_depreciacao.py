import pytest

from avaliacao.depreciacao import ross_heidecke
from avaliacao.modelos import Estado


def test_valores_da_planilha_validada() -> None:
    d = ross_heidecke(20, 70, Estado.C, 0.20)
    assert d.ross == pytest.approx(0.183673469387755, rel=1e-12)
    assert d.k == pytest.approx(0.204244897959184, rel=1e-12)
    assert d.fator == pytest.approx(0.836604081632653, rel=1e-12)


def test_novo_em_estado_a_nao_deprecia() -> None:
    assert ross_heidecke(0, 70, Estado.A, 0.20).fator == 1.0


def test_idade_acima_da_vida_util_fica_no_residual() -> None:
    assert ross_heidecke(200, 70, Estado.A, 0.20).fator == pytest.approx(0.20)


def test_vida_util_invalida() -> None:
    with pytest.raises(ValueError, match="vida útil"):
        ross_heidecke(10, 0, Estado.A, 0.2)
