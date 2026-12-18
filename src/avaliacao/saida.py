"""Serializa o resultado de um caso em JSON estável (base do laudo, da memória de cálculo e da auditoria)."""

from __future__ import annotations

import dataclasses
import json
from typing import Any

from avaliacao.calculo import ResultadoCaso, ResultadoFatores


def _metodo(r: ResultadoFatores) -> dict[str, Any]:
    return {
        "area_base": r.area_base,
        "amostras": [
            {
                "id": h.id,
                "unitario_bruto": h.unitario_bruto,
                "fator_oferta": h.fator_oferta,
                "fatores": h.fatores,
                "conjunto": h.conjunto,
                "unitario_homogeneizado": h.unitario_homogeneizado,
                "razao_chauvenet": r.saneamento.razoes.get(h.id),
                "entra": h.id in r.entram,
                "fatores_neutralizados": list(h.neutralizados),
            }
            for h in r.amostras
        ],
        "amostras_nao_usadas": list(r.ignoradas),
        "saneamento": dataclasses.asdict(r.saneamento),
        "estimativa": dataclasses.asdict(r.estimativa),
        "campo_arbitrio": dataclasses.asdict(r.campo),
        "fundamentacao": {
            "itens": {str(k): v for k, v in r.fundamentacao.itens.items()},
            "total": r.fundamentacao.total,
            "grau": r.fundamentacao.grau,
            "motivos": list(r.fundamentacao.motivos),
        },
        "precisao": r.precisao,
        "unitario": r.unitario,
        "valor": r.valor,
    }


def para_dict(res: ResultadoCaso) -> dict[str, Any]:
    return {
        "cabecalho": res.cabecalho,
        "terreno": _metodo(res.terreno) if res.terreno else None,
        "imovel": _metodo(res.imovel) if res.imovel else None,
        "evolutivo": dataclasses.asdict(res.evolutivo) if res.evolutivo else None,
        "divergencia_metodos": res.divergencia_metodos,
        "trilha": [dataclasses.asdict(e) for e in res.trilha.eventos],
    }


def para_json(res: ResultadoCaso) -> str:
    return json.dumps(para_dict(res), ensure_ascii=False, indent=2, sort_keys=True)
