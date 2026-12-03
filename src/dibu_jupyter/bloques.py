"""Lectura de bloques de dibu desde YAML/JSON, con la misma sintaxis que la CLI."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml

from .motor import ErrorDibu


class CargadorDibu(yaml.SafeLoader):
    """`yaml.SafeLoader` que entiende `!blank X`, el valor en blanco de dibu.

    Lo escribe como el texto `"X.blank"`, que dibu lee igual: usa el valor para calcular y lo
    dibuja como un renglón para completar.
    """


def _con_sufijo_blank(valor: Any) -> Any:
    if isinstance(valor, list):
        return [_con_sufijo_blank(x) for x in valor]
    if isinstance(valor, dict):
        return {k: _con_sufijo_blank(x) for k, x in valor.items()}
    if valor is None:
        return None
    if isinstance(valor, bool):
        return f"{'true' if valor else 'false'}.blank"
    return f"{valor}.blank"


def _construir_blank(cargador: yaml.SafeLoader, nodo: yaml.Node) -> Any:
    if isinstance(nodo, yaml.SequenceNode):
        return _con_sufijo_blank(cargador.construct_sequence(nodo, deep=True))
    if isinstance(nodo, yaml.MappingNode):
        return _con_sufijo_blank(cargador.construct_mapping(nodo, deep=True))
    return f"{nodo.value}.blank"


CargadorDibu.add_constructor("!blank", _construir_blank)

Fuente = str | Path | dict | list


def _a_lista(dato: Any) -> list:
    if isinstance(dato, dict) and "blocks" in dato:
        dato = dato["blocks"]
    return dato if isinstance(dato, list) else [dato]


def leer_bloques(texto: str) -> list[dict]:
    """Los bloques de un texto YAML/JSON.

    Vale un bloque, una lista de bloques, un documento con `blocks: [...]` (el formato de
    statics) o varios documentos YAML separados por `---`.
    """
    try:
        documentos = [
            d for d in yaml.load_all(texto, Loader=CargadorDibu) if d is not None
        ]
    except yaml.YAMLError as e:
        raise ErrorDibu(f"el bloque no es YAML/JSON válido: {e}") from e
    bloques = [b for d in documentos for b in _a_lista(d)]
    validar(bloques)
    return bloques


def validar(bloques: list) -> None:
    if not bloques:
        raise ErrorDibu("no hay ningún bloque para dibujar")
    for i, b in enumerate(bloques, 1):
        if not isinstance(b, dict) or "type" not in b:
            raise ErrorDibu(
                f"bloque {i}: cada bloque tiene que ser un diccionario con 'type'"
            )


def bloques_de(fuente: Fuente) -> list[dict]:
    """Los bloques de un diccionario, una lista, un texto YAML/JSON o la ruta a un archivo."""
    if isinstance(fuente, dict):
        bloques = _a_lista(fuente)
    elif isinstance(fuente, list):
        bloques = list(fuente)
    elif isinstance(fuente, Path):
        return leer_bloques(fuente.read_text(encoding="utf-8"))
    elif isinstance(fuente, str):
        texto = fuente.strip()
        # Un nombre de archivo de una línea, no un bloque YAML.
        if (
            "\n" not in texto
            and ": " not in texto
            and texto.endswith((".yaml", ".yml", ".json"))
        ):
            return leer_bloques(Path(texto).read_text(encoding="utf-8"))
        return leer_bloques(fuente)
    else:
        raise TypeError(
            f"no sé dibujar un {type(fuente).__name__}: pasá un dict, una lista o YAML"
        )
    validar(bloques)
    return bloques
