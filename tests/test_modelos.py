from datetime import date

import pytest
from pydantic import ValidationError

from avaliacao.modelos import AmostraTerreno, Avaliando, Caso, Natureza, Premissas


def test_premissas_padrao_vem_do_yaml() -> None:
    p = Premissas()
    assert (p.bdi, p.vida_util_anos, p.fator_oferta, p.coeficiente_esquina) == (0.20, 70, 0.90, 1.05)


def test_area_zero_e_rejeitada() -> None:
    with pytest.raises(ValidationError):
        Avaliando(area_terreno=0)


def test_campo_desconhecido_e_rejeitado() -> None:
    with pytest.raises(ValidationError):
        Avaliando.model_validate({"area_terreno": 300, "area_terreo": 10})


def test_ids_repetidos_sao_rejeitados() -> None:
    a = AmostraTerreno(id="T1", fonte="teste", natureza=Natureza.OFERTA, preco=1, area=1)
    with pytest.raises(ValidationError, match="repetidos"):
        Caso(
            id="x",
            data_referencia=date(2026, 12, 19),
            avaliando=Avaliando(area_terreno=1),
            amostras_terreno=[a, a],
        )  # pyright: ignore[reportArgumentType]
