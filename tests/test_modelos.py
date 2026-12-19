import json
from datetime import date
from typing import Any

import jsonschema
import pytest
from pydantic import ValidationError

from avaliacao.calculo import avaliar
from avaliacao.modelos import AmostraTerreno, Avaliando, Caso, Natureza, Premissas

from .conftest import RAIZ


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


def _caso_base() -> dict[str, Any]:
    return json.loads((RAIZ / "casos/exemplos/sintetico-01.json").read_text(encoding="utf-8"))


REMOVER = object()


def _aplicar(d: Any, caminho: str, valor: object) -> None:
    *pais, chave = caminho.split(".")
    alvo: Any = d
    for p in pais:
        alvo = alvo[int(p)] if p.isdigit() else alvo[p]
    if valor is REMOVER:
        del alvo[chave]
    else:
        alvo[chave] = valor


@pytest.mark.parametrize(
    ("caminho", "valor", "campo"),
    [
        ("avaliando.area_terreno", 0, "area_terreno"),
        ("amostras_imovel.0.estado", "z", "estado"),
        ("amostras_imovel.2.padrao", "X", "padrao"),
        ("data_referencia", REMOVER, "data_referencia"),
        ("amostras_terreno.0.fonte", REMOVER, "fonte"),
        ("cub", REMOVER, "CUB"),
    ],
    ids=["area-zero", "estado-invalido", "padrao-invalido", "sem-data", "sem-fonte", "padrao-sem-cub"],
)
def test_caso_invalido_aponta_o_campo(caminho: str, valor: object, campo: str) -> None:
    d = _caso_base()
    _aplicar(d, caminho, valor)
    with pytest.raises(ValidationError, match=campo):
        Caso.model_validate(d)


def test_amostra_desmarcada_nao_entra_no_calculo() -> None:
    d: Any = _caso_base()
    d["amostras_terreno"][0]["usar"] = False
    r = avaliar(Caso.model_validate(d)).terreno
    assert r is not None
    assert "T1" not in [h.id for h in r.amostras]
    assert r.ignoradas == ("T1",)


def test_esquema_json_valida_o_caso_sintetico() -> None:
    jsonschema.validate(_caso_base(), Caso.model_json_schema())
