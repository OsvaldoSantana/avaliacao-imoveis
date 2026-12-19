"""Serializa o resultado de um caso em JSON estável (base do laudo, da memória de cálculo e da auditoria).

`hash_resultado` cobre só o cálculo (entradas, valores, graus e trilha), não o ambiente: o mesmo caso dá
o mesmo hash em qualquer máquina com o mesmo motor e as mesmas normas.
"""

from __future__ import annotations

import dataclasses
import json

from avaliacao.calculo import ResultadoCaso, ResultadoFatores
from avaliacao.trilha import ambiente, json_canonico, sha256

Dados = dict[str, object]


def _metodo(r: ResultadoFatores) -> Dados:
    return {
        "area_base": r.area_base,
        "insuficiente": r.insuficiente,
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
            "explicacoes": {str(k): v for k, v in r.fundamentacao.explicacoes.items()},
        },
        "precisao": r.precisao,
        "unitario": r.unitario,
        "valor": r.valor,
    }


def trilha_dict(res: ResultadoCaso) -> list[Dados]:
    return [dataclasses.asdict(e) for e in res.trilha.eventos]


def calculo_dict(res: ResultadoCaso) -> Dados:
    """A parte determinística do resultado: é o que o hash_resultado cobre."""
    return {
        "hash_entradas": res.hash_entradas,
        "terreno": _metodo(res.terreno) if res.terreno else None,
        "imovel": _metodo(res.imovel) if res.imovel else None,
        "evolutivo": dataclasses.asdict(res.evolutivo) if res.evolutivo else None,
        "conclusao": dataclasses.asdict(res.conclusao) if res.conclusao else None,
        "trilha": trilha_dict(res),
    }


def hash_resultado(res: ResultadoCaso) -> str:
    return sha256(json_canonico(calculo_dict(res)))


def para_dict(res: ResultadoCaso) -> Dados:
    dados = calculo_dict(res)
    dados["hash_resultado"] = hash_resultado(res)
    dados["ambiente"] = ambiente()
    return dados


def para_json(res: ResultadoCaso) -> str:
    return json.dumps(para_dict(res), ensure_ascii=False, indent=2, sort_keys=True, allow_nan=False)


CAMPOS_FORA_DO_CALCULO = ("hash_resultado", "ambiente", "hash_arquivo_caso")


def divergencias(gravado: Dados, res: ResultadoCaso) -> list[str]:
    """Campos em que um resultado gravado difere do cálculo refeito (vazio = confere).

    Compara o conteúdo, não só o hash: um arquivo com o valor adulterado e o hash antigo não confere (QA-013).
    """
    esperado: Dados = json.loads(json.dumps(calculo_dict(res), allow_nan=False))
    achados: list[str] = []
    _comparar(esperado, {k: v for k, v in gravado.items() if k not in CAMPOS_FORA_DO_CALCULO}, "", achados)
    if gravado.get("hash_resultado") != hash_resultado(res):
        achados.append("hash_resultado")
    return achados


def _comparar(a: object, b: object, caminho: str, achados: list[str]) -> None:
    if len(achados) >= 20:
        return
    if isinstance(a, dict) and isinstance(b, dict):
        da: dict[str, object] = a  # pyright: ignore[reportUnknownVariableType]
        db: dict[str, object] = b  # pyright: ignore[reportUnknownVariableType]
        for k in sorted(set(da) | set(db)):
            _comparar(da.get(k), db.get(k), f"{caminho}.{k}" if caminho else k, achados)
    elif isinstance(a, list) and isinstance(b, list):
        la: list[object] = a  # pyright: ignore[reportUnknownVariableType]
        lb: list[object] = b  # pyright: ignore[reportUnknownVariableType]
        if len(la) != len(lb):
            achados.append(f"{caminho} (tamanho)")
            return
        for i, (x, y) in enumerate(zip(la, lb, strict=True)):
            _comparar(x, y, f"{caminho}[{i}]", achados)
    elif a != b:
        achados.append(caminho)
