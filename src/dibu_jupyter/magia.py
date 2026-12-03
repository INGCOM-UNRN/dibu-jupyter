"""Las magias de IPython: `%%dibu` para una celda YAML y `%dibu` para un archivo o variable."""

from __future__ import annotations

import re
import shlex
from pathlib import Path

from IPython.core.error import UsageError
from IPython.core.magic import Magics, cell_magic, line_magic, magics_class
from IPython.core.magic_arguments import argument, magic_arguments, parse_argstring
from IPython.display import display

from .motor import ErrorDibu


def _opciones(f):
    for a in reversed(
        [
            argument(
                "-c",
                "--color",
                action="store_true",
                help="Paleta de color (por omisión, la de tinta).",
            ),
            argument(
                "-t",
                "--theme",
                help="Preset de theme: ink, color, high-contrast o dark.",
            ),
            argument(
                "-w", "--width", type=float, help="Ancho en píxeles para mostrarlo."
            ),
            argument(
                "-o",
                "--save",
                metavar="RUTA",
                help="Guarda el diagrama (.svg, .png o .pdf).",
            ),
            argument(
                "-n",
                "--name",
                metavar="VARIABLE",
                help="Guarda el Diagrama en esta variable.",
            ),
            argument(
                "-q",
                "--quiet",
                action="store_true",
                help="No lo muestra (para usar con --save o --name).",
            ),
        ]
    ):
        f = a(f)
    return f


@magics_class
class MagiasDibu(Magics):
    def _dibujar(self, fuente, args) -> None:
        from . import dibujar

        try:
            resultado = dibujar(
                fuente, color=args.color, theme=args.theme, ancho=args.width
            )
            if args.save:
                resultado.save(Path(args.save).expanduser())
        except ErrorDibu as e:
            raise UsageError(f"dibu: {e}") from None
        if args.name:
            self.shell.user_ns[args.name] = resultado
        if not args.quiet:
            # Uno por uno, sin depender de `Diagramas._ipython_display_` (que IPython 7
            # deja de lado si su formateador está apagado, como en la consola).
            for d in resultado if isinstance(resultado, list) else [resultado]:
                display(d)

    @magic_arguments()
    @argument(
        "-l",
        "--layout",
        action="store_true",
        help="Escribe en la celda las posiciones que faltan (process, instrumentation, molecule).",
    )
    @_opciones
    @cell_magic
    def dibu(self, line: str, cell: str) -> None:
        """Dibuja los bloques YAML/JSON de la celda.

        Ejemplo::

            %%dibu --color
            type: stack
            values: [3, 7, 1]

        Varios bloques van separados por `---` o en una lista. Con `--layout`, lo que no tiene
        posición (equipos e instrumentos de un `process` o `instrumentation`, átomos y anillos
        de un `molecule`) recibe la que elige dibu y la celda se reescribe con ellas (sin
        `--layout`), para retocarlas a mano.
        """
        args = parse_argstring(self.dibu, line)
        if args.layout:
            cell = self._disponer_celda(line, cell)
        self._dibujar(cell, args)

    def _disponer_celda(self, line: str, cell: str) -> str:
        from .motor import motor

        # Cada documento por separado: `dibu layout` lee uno por vez.
        documentos = re.split(r"(?m)^---[ \t]*$", cell)
        try:
            nuevos = [motor().layout(d) if d.strip() else d for d in documentos]
        except ErrorDibu as e:
            raise UsageError(f"dibu: {e}") from None
        nueva = "---".join(nuevos)
        if nueva != cell:
            opciones = [o for o in shlex.split(line) if o not in ("-l", "--layout")]
            cabecera = " ".join(["%%dibu", *map(shlex.quote, opciones)])
            self.shell.set_next_input(f"{cabecera}\n{nueva.rstrip()}", replace=True)
        return nueva

    @magic_arguments()
    @argument(
        "fuente",
        help="Un archivo .yaml/.json o una variable con un bloque (dict o lista).",
    )
    @_opciones
    @line_magic("dibu")
    def dibu_linea(self, line: str) -> None:
        """Dibuja un archivo YAML/JSON o una variable de Python: `%dibu planta.yaml --color`."""
        args = parse_argstring(self.dibu_linea, line)
        fuente = args.fuente
        valor = self.shell.user_ns.get(fuente)
        if isinstance(valor, (dict, list)):
            self._dibujar(valor, args)
        elif Path(fuente).expanduser().is_file():
            self._dibujar(Path(fuente).expanduser(), args)
        else:
            raise UsageError(
                f"dibu: {shlex.quote(fuente)} no es un archivo ni una variable con un bloque"
            )

    @line_magic
    def dibu_tipos(self, line: str) -> None:
        """Lista los tipos de diagrama del binario de dibu."""
        from . import tipos

        try:
            print(", ".join(tipos()))
        except ErrorDibu as e:
            raise UsageError(f"dibu: {e}") from None
