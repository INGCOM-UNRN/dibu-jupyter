"""El motor: la CLI de dibu en modo lote (`dibu batch`).

`dibu batch` lee un pedido JSON por línea en stdin y contesta uno por línea en stdout. Cada
llamada (una celda, por ejemplo) manda todos sus bloques a un único proceso. Se usa la CLI, y no
el motor WebAssembly, porque es la que tiene todas las familias de diagramas, incluido el modo
de página completa (`page`).
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
from collections.abc import Iterable
from pathlib import Path
from typing import Any


class ErrorDibu(Exception):
    """Un diagrama que dibu no pudo dibujar, o un problema con el binario."""


def buscar_binario() -> str | None:
    """El binario de dibu: `DIBU_BIN`, el del entorno de Python o el primero en el PATH."""
    explicito = os.environ.get("DIBU_BIN", "").strip()
    if explicito:
        return explicito
    # El wheel de dibu (maturin, `bindings = "bin"`) lo deja junto al intérprete del entorno,
    # que puede no estar en el PATH del kernel.
    nombre = "dibu.exe" if os.name == "nt" else "dibu"
    for carpeta in ("Scripts", "bin"):
        candidato = Path(sys.prefix) / carpeta / nombre
        if candidato.is_file():
            return str(candidato)
    return shutil.which("dibu")


class Motor:
    """La CLI de dibu: `binario` o, si no se da, la que encuentra `buscar_binario`."""

    def __init__(self, binario: str | None = None):
        self._binario = binario

    @property
    def binario(self) -> str:
        ruta = self._binario or buscar_binario()
        if not ruta:
            raise ErrorDibu(
                "no se encontró el binario de dibu: instalá dibu (pip install "
                "'dibu-jupyter[motor]' o cargo install) o indicá su ruta en DIBU_BIN"
            )
        return ruta

    def dibujar(
        self, bloques: Iterable[dict], *, color: bool = False, theme: Any = None
    ) -> list[tuple[str | None, str | None]]:
        """Dibuja los bloques y devuelve un `(svg, error)` por bloque, en orden."""
        pedidos = []
        for i, bloque in enumerate(bloques):
            pedido: dict[str, Any] = {"id": str(i), "block": bloque, "tinta": not color}
            if theme is not None:
                pedido["theme"] = theme
            pedidos.append(json.dumps(pedido, ensure_ascii=False))
        try:
            r = subprocess.run(
                [self.binario, "batch"],
                input="\n".join(pedidos) + "\n",
                capture_output=True,
                text=True,
                encoding="utf-8",
                check=False,
            )
        except OSError as e:
            raise ErrorDibu(f"no se pudo ejecutar {self.binario}: {e}") from e
        if r.returncode != 0:
            raise ErrorDibu(f"dibu batch falló ({r.returncode}): {r.stderr.strip()}")
        respuestas = {}
        for linea in r.stdout.splitlines():
            if linea.strip():
                try:
                    dato = json.loads(linea)
                except ValueError as e:
                    raise ErrorDibu(f"respuesta inválida de dibu batch: {e}") from e
                respuestas[dato.get("id", "")] = (dato.get("svg"), dato.get("error"))
        return [
            respuestas.get(str(i), (None, "dibu batch no devolvió respuesta"))
            for i in range(len(pedidos))
        ]

    def layout(self, texto: str, *, reset: bool = False) -> str:
        """El YAML con los `at` que elige la disposición automática (`dibu layout -`).

        Sólo cambian los `at` que faltan (o todos, con `reset`); el resto del texto queda igual.
        """
        args = [self.binario, "layout", "-"] + (["--reset"] if reset else [])
        try:
            r = subprocess.run(
                args,
                input=texto,
                capture_output=True,
                text=True,
                encoding="utf-8",
                check=False,
            )
        except OSError as e:
            raise ErrorDibu(f"no se pudo ejecutar {self.binario}: {e}") from e
        if r.returncode != 0:
            error = r.stderr.strip()
            if "unrecognized subcommand" in error:
                raise ErrorDibu(
                    "este binario de dibu no tiene `layout` (disposición automática): "
                    "actualizalo"
                )
            raise ErrorDibu(error.removeprefix("Error: ") or f"dibu layout falló ({r.returncode})")
        return r.stdout

    def _consultar(self, *args: str) -> str:
        try:
            r = subprocess.run(
                [self.binario, *args],
                capture_output=True,
                text=True,
                encoding="utf-8",
                check=True,
            )
        except (OSError, subprocess.CalledProcessError) as e:
            raise ErrorDibu(f"dibu {' '.join(args)} falló: {e}") from e
        return r.stdout

    def tipos(self) -> list[str]:
        """Los tipos de diagrama que tiene este binario."""
        return [
            t.strip() for t in self._consultar("list-types").splitlines() if t.strip()
        ]

    def temas(self) -> list[str]:
        """Los presets de theme del binario."""
        return [
            t.strip() for t in self._consultar("list-themes").splitlines() if t.strip()
        ]

    def version(self) -> str:
        return self._consultar("--version").strip()


_motor = Motor()


def motor() -> Motor:
    """El motor que usan `dibujar`, las magias y `markdown`."""
    return _motor


def usar_binario(ruta: str | None) -> None:
    """Usa este binario de dibu (o vuelve a buscarlo, con `None`)."""
    global _motor
    _motor = Motor(ruta)
