"""Aula 1.8: o seu validador de JSON Schema (SOLUÇÃO DE REFERÊNCIA do professor).

Um subconjunto do JSON Schema: type, enum, minimum, maximum, pattern, minItems, items,
properties, required e additionalProperties: false.
"""
import re

_PY = {"object": "object", "array": "array", "string": "string", "integer": "integer",
       "number": "number", "boolean": "boolean", "null": "null"}


def _confere_tipo(valor, tipo):
    if tipo == "null":
        return valor is None
    if tipo == "boolean":
        return isinstance(valor, bool)
    if tipo == "integer":                      # em Python, True é int: bool não conta como número
        return isinstance(valor, int) and not isinstance(valor, bool)
    if tipo == "number":
        return isinstance(valor, (int, float)) and not isinstance(valor, bool)
    if tipo == "string":
        return isinstance(valor, str)
    if tipo == "array":
        return isinstance(valor, list)
    if tipo == "object":
        return isinstance(valor, dict)
    raise ValueError(f"tipo desconhecido no esquema: {tipo!r}")


def _tipo_json(valor):
    for tipo in ("null", "boolean", "integer", "number", "string", "array", "object"):
        if _confere_tipo(valor, tipo):
            return tipo
    return type(valor).__name__


def _eh_numero(valor):
    return isinstance(valor, (int, float)) and not isinstance(valor, bool)


def validar(obj, esquema: dict, caminho: str = "$") -> list[str]:
    """Devolve a lista de erros (vazia = válido). Contrato completo no stub do aluno."""
    if "type" in esquema:
        tipos = esquema["type"] if isinstance(esquema["type"], list) else [esquema["type"]]
        if not any(_confere_tipo(obj, t) for t in tipos):
            return [f"{caminho}: esperado {' ou '.join(tipos)}, veio {_tipo_json(obj)} ({obj!r:.40})"]

    erros = []
    if "enum" in esquema:
        if not any(obj == v and isinstance(obj, bool) == isinstance(v, bool) for v in esquema["enum"]):
            erros.append(f"{caminho}: valor {obj!r} fora da lista permitida {esquema['enum']}")
    if _eh_numero(obj):
        if "minimum" in esquema and obj < esquema["minimum"]:
            erros.append(f"{caminho}: {obj} é menor que o mínimo {esquema['minimum']}")
        if "maximum" in esquema and obj > esquema["maximum"]:
            erros.append(f"{caminho}: {obj} é maior que o máximo {esquema['maximum']}")
    if isinstance(obj, str) and "pattern" in esquema:
        if re.search(esquema["pattern"], obj) is None:     # no JSON Schema, pattern é busca, não casamento total
            erros.append(f"{caminho}: {obj!r} não segue o padrão {esquema['pattern']}")
    if isinstance(obj, list):
        if "minItems" in esquema and len(obj) < esquema["minItems"]:
            erros.append(f"{caminho}: a lista tem {len(obj)} itens, o mínimo é {esquema['minItems']}")
        if "items" in esquema:
            for i, valor in enumerate(obj):
                erros += validar(valor, esquema["items"], f"{caminho}[{i}]")
    if isinstance(obj, dict):
        props = esquema.get("properties", {})
        for campo in esquema.get("required", []):
            if campo not in obj:
                erros.append(f"{caminho}: falta o campo obrigatório '{campo}'")
        for campo, sub in props.items():
            if campo in obj:
                erros += validar(obj[campo], sub, f"{caminho}.{campo}")
        if esquema.get("additionalProperties") is False:
            for campo in obj:
                if campo not in props:
                    erros.append(f"{caminho}: campo não permitido '{campo}'")
    return erros
