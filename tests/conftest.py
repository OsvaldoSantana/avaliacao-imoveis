from pathlib import Path

import pytest

from avaliacao.modelos import Caso

RAIZ = Path(__file__).resolve().parents[1]


@pytest.fixture
def caso_sintetico() -> Caso:
    return Caso.model_validate_json((RAIZ / "casos/exemplos/sintetico-01.json").read_text(encoding="utf-8"))
