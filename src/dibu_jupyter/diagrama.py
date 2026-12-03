"""Los diagramas dibujados: objetos que Jupyter muestra solos y que se pueden guardar."""

from __future__ import annotations

import base64
import re
import shutil
import subprocess
from pathlib import Path

from .motor import ErrorDibu

# Ancho con que se muestran las láminas de página completa: el SVG trae el tamaño de la hoja
# en milímetros (una A0 mide 1189 mm), que en pantalla no entra.
ANCHO_LAMINA = 960

_RAIZ = re.compile(r"<svg\b[^>]*>")


def _atributo(etiqueta: str, nombre: str) -> str | None:
    m = re.search(rf'\s{nombre}="([^"]*)"', etiqueta)
    return m.group(1) if m else None


def _con_atributo(etiqueta: str, nombre: str, valor: str) -> str:
    if _atributo(etiqueta, nombre) is not None:
        return re.sub(
            rf'(\s{nombre}=")[^"]*(")', rf"\g<1>{valor}\g<2>", etiqueta, count=1
        )
    return etiqueta.replace("<svg", f'<svg {nombre}="{valor}"', 1)


def _con_ancho(svg: str, ancho: float) -> str:
    """El SVG con `ancho` píxeles de ancho y el alto que le corresponde según su viewBox."""
    m = _RAIZ.search(svg)
    if not m:
        return svg
    raiz = m.group(0)
    caja = _atributo(raiz, "viewBox")
    if not caja:
        return svg
    try:
        _, _, w, h = (float(x) for x in caja.replace(",", " ").split())
    except ValueError:
        return svg
    nueva = _con_atributo(raiz, "width", f"{ancho:g}")
    nueva = _con_atributo(nueva, "height", f"{ancho * h / w:.1f}")
    return svg[: m.start()] + nueva + svg[m.end() :]


class Diagrama:
    """Un diagrama de dibu ya dibujado.

    En un notebook se muestra solo (es la última expresión de la celda o se pasa a `display`).
    `svg` tiene el SVG tal como sale de dibu; `save` lo guarda como SVG, PNG o PDF.
    """

    def __init__(self, svg: str, bloque: dict, ancho: float | None = None):
        self.svg = svg
        self.bloque = bloque
        self.ancho = ancho

    @property
    def tipo(self) -> str:
        return str(self.bloque.get("type", ""))

    @property
    def es_lamina(self) -> bool:
        """Si es una lámina de página completa (un SVG con el tamaño de la hoja en mm)."""
        m = _RAIZ.search(self.svg)
        return bool(m and (_atributo(m.group(0), "width") or "").endswith("mm"))

    def svg_para_mostrar(self) -> str:
        """El SVG con el ancho para la pantalla: `ancho` si se pidió, o el de lámina."""
        if self.ancho is not None:
            return _con_ancho(self.svg, self.ancho)
        if self.es_lamina:
            return _con_ancho(self.svg, ANCHO_LAMINA)
        return self.svg

    def _repr_svg_(self) -> str:
        return self.svg_para_mostrar()

    def data_uri(self) -> str:
        datos = base64.b64encode(self.svg_para_mostrar().encode("utf-8")).decode(
            "ascii"
        )
        return f"data:image/svg+xml;base64,{datos}"

    def __repr__(self) -> str:
        return f"<Diagrama {self.tipo}: {len(self.svg)} bytes de SVG>"

    def __str__(self) -> str:
        return self.svg

    def save(self, ruta: str | Path) -> Path:
        """Guarda el diagrama; el formato sale de la extensión: `.svg`, `.png` o `.pdf`.

        El SVG y el PDF conservan el tamaño original (una lámina A3 sale en A3). Para PNG y PDF
        hace falta `cairosvg` (`pip install 'dibu-jupyter[export]'`) o `rsvg-convert`.
        """
        ruta = Path(ruta)
        ruta.parent.mkdir(parents=True, exist_ok=True)
        formato = ruta.suffix.lower()
        if formato == ".svg":
            ruta.write_text(self.svg, encoding="utf-8")
        elif formato in (".png", ".pdf"):
            _convertir(self.svg, ruta, formato[1:])
        else:
            raise ErrorDibu(f"formato desconocido {formato!r}: usá .svg, .png o .pdf")
        return ruta


def _convertir(svg: str, ruta: Path, formato: str) -> None:
    try:
        import cairosvg  # type: ignore[import-not-found]
    except ImportError:
        cairosvg = None
    if cairosvg is not None:
        convertir = cairosvg.svg2png if formato == "png" else cairosvg.svg2pdf
        convertir(bytestring=svg.encode("utf-8"), write_to=str(ruta), dpi=96)
        return
    rsvg = shutil.which("rsvg-convert")
    if rsvg is None:
        raise ErrorDibu(
            f"para guardar en {formato.upper()} hace falta cairosvg "
            "(pip install 'dibu-jupyter[export]') o rsvg-convert"
        )
    try:
        subprocess.run(
            [rsvg, "-f", formato, "-o", str(ruta)],
            input=svg.encode("utf-8"),
            check=True,
            capture_output=True,
        )
    except subprocess.CalledProcessError as e:
        raise ErrorDibu(
            f"rsvg-convert falló: {e.stderr.decode(errors='replace')}"
        ) from e


class Diagramas(list):
    """Varios diagramas: en un notebook se muestran uno debajo del otro."""

    def _ipython_display_(self) -> None:
        from IPython.display import display

        for d in self:
            display(d)

    def save(self, ruta: str | Path) -> list[Path]:
        """Guarda cada diagrama: `pilas.svg` queda como `pilas_1.svg`, `pilas_2.svg`…"""
        ruta = Path(ruta)
        if len(self) == 1:
            return [self[0].save(ruta)]
        return [
            d.save(ruta.with_name(f"{ruta.stem}_{i}{ruta.suffix}"))
            for i, d in enumerate(self, 1)
        ]
