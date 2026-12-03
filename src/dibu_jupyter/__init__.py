"""dibu en Jupyter: diagramas educativos SVG en los notebooks.

Uso desde Python::

    import dibu_jupyter as dibu
    dibu.dibujar({"type": "stack", "values": [3, 7, 1]})

Uso declarativo, con los campos de cada tipo como argumentos::

    from dibu_jupyter import dg, blanco
    dg.stack(values=[3, 7, blanco(1)], show_addresses=True)

Uso con la magia de celda (``%load_ext dibu_jupyter``)::

    %%dibu --color
    type: stack
    values: [3, 7, 1]
"""

from __future__ import annotations

from importlib.metadata import PackageNotFoundError
from importlib.metadata import version as _version
from typing import Any

from .bloques import Fuente, bloques_de, leer_bloques
from .declarativo import (
    AvisoDibu,
    Bloque,
    Grupo,
    Proceso,
    Ref,
    blanco,
    dg,
    item,
    pagina,
)
from .diagrama import Diagrama, Diagramas
from .markdown import markdown
from .motor import ErrorDibu, buscar_binario, motor, usar_binario

__all__ = [
    "AvisoDibu",
    "Bloque",
    "Diagrama",
    "Diagramas",
    "ErrorDibu",
    "Grupo",
    "Proceso",
    "Ref",
    "blanco",
    "buscar_binario",
    "dg",
    "dibujar",
    "disponer",
    "item",
    "leer_bloques",
    "load_ipython_extension",
    "markdown",
    "pagina",
    "render",
    "temas",
    "tipos",
    "usar_binario",
]

try:
    __version__ = _version("dibu-jupyter")
except PackageNotFoundError:  # pragma: no cover - sin instalar
    __version__ = "0"


def dibujar_todos(
    fuente: Fuente,
    *,
    color: bool = False,
    theme: Any = None,
    ancho: float | None = None,
) -> Diagramas:
    """Dibuja todos los bloques de `fuente` y los devuelve en una lista de `Diagrama`."""
    bloques = bloques_de(fuente)
    resultados = motor().dibujar(bloques, color=color, theme=theme)
    salida = Diagramas()
    for i, (bloque, (svg, error)) in enumerate(zip(bloques, resultados), 1):
        if error is not None or svg is None:
            donde = (
                f"bloque {i} ({bloque.get('type')})"
                if len(bloques) > 1
                else str(bloque.get("type"))
            )
            raise ErrorDibu(f"{donde}: {error or 'error desconocido'}")
        salida.append(Diagrama(svg, bloque, ancho))
    return salida


def dibujar(
    fuente: Fuente,
    *,
    color: bool = False,
    theme: Any = None,
    ancho: float | None = None,
) -> Diagrama | Diagramas:
    """Dibuja un diagrama de dibu.

    `fuente` es un diccionario con `type`, una lista de bloques, un texto YAML/JSON (uno o
    varios bloques) o la ruta a un archivo `.yaml`/`.json`. Devuelve un `Diagrama`, o
    `Diagramas` si hay más de un bloque.

    - `color`: la paleta de color (por omisión, la de tinta, para imprimir en blanco y negro).
    - `theme`: un preset (`ink`, `color`, `high-contrast`, `dark`) o un objeto de theme.
    - `ancho`: el ancho en píxeles con que se muestra (no cambia el SVG que se guarda).
    """
    diagramas = dibujar_todos(fuente, color=color, theme=theme, ancho=ancho)
    return diagramas[0] if len(diagramas) == 1 else diagramas


#: Alias en inglés de `dibujar`.
render = dibujar


def disponer(texto: str, reset: bool = False) -> str:
    """El texto YAML con los `at` que elige la disposición automática (diagramas `process`).

    Completa los `at` que faltan (con `reset`, recalcula todos) sin tocar el resto del texto:
    comentarios, orden y estilo quedan como estaban.
    """
    return motor().layout(texto, reset=reset)


def tipos() -> list[str]:
    """Los tipos de diagrama que tiene el binario de dibu."""
    return motor().tipos()


def temas() -> list[str]:
    """Los presets de theme del binario de dibu."""
    return motor().temas()


def load_ipython_extension(ipython) -> None:
    """`%load_ext dibu_jupyter`: registra las magias `%%dibu` y `%dibu`."""
    from .magia import MagiasDibu

    ipython.register_magics(MagiasDibu)
