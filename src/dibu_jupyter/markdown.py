"""Markdown con bloques de dibu: la misma sintaxis de los apuntes y de `dibu sync-md`."""

from __future__ import annotations

import re
from typing import Any

from .motor import ErrorDibu

# ```dibu y los nombres heredados de statics y alucarD (```estructura, ```statics); la valla
# de cierre tiene que ser igual a la de apertura.
_BLOQUE = re.compile(
    r"^(?P<valla>`{3,}|~{3,})[ \t]*(?:dibu|estructura|statics)[ \t]*\n"
    r"(?P<cuerpo>.*?)"
    r"^(?P=valla)[ \t]*$",
    re.MULTILINE | re.DOTALL,
)


def expandir(texto: str, *, color: bool = False, theme: Any = None) -> str:
    """El texto con cada bloque ```dibu reemplazado por su imagen (un SVG en data URI)."""
    from . import dibujar_todos

    piezas = []
    ultimo = 0
    for m in _BLOQUE.finditer(texto):
        piezas.append(texto[ultimo : m.start()])
        try:
            diagramas = dibujar_todos(m.group("cuerpo"), color=color, theme=theme)
        except ErrorDibu as e:
            piezas.append(f"\n> **Error de dibu:** {e}\n")
        else:
            piezas.append("\n".join(f"![{d.tipo}]({d.data_uri()})" for d in diagramas))
        ultimo = m.end()
    piezas.append(texto[ultimo:])
    return "".join(piezas)


def markdown(texto: str, *, color: bool = False, theme: Any = None):
    """Muestra Markdown con bloques ```dibu dibujados (como en los apuntes)."""
    from IPython.display import Markdown

    return Markdown(expandir(texto, color=color, theme=theme))
