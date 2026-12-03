"""Ejecuta el notebook de ejemplo de punta a punta en un kernel de verdad."""

from pathlib import Path

import nbformat
import pytest
from nbclient import NotebookClient

EJEMPLO = Path(__file__).resolve().parents[1] / "ejemplos" / "introduccion.ipynb"


def test_el_notebook_de_ejemplo_corre_sin_errores(tmp_path):
    nb = nbformat.read(EJEMPLO, as_version=4)
    for celda in nb.cells:
        if celda.cell_type == "code":
            celda.outputs = []
    NotebookClient(
        nb, timeout=120, resources={"metadata": {"path": str(tmp_path)}}
    ).execute()
    svgs = [
        o
        for c in nb.cells
        if c.cell_type == "code"
        for o in c.outputs
        if "image/svg+xml" in o.get("data", {})
    ]
    errores = [
        o
        for c in nb.cells
        if c.cell_type == "code"
        for o in c.outputs
        if o.output_type == "error"
    ]
    assert not errores, errores
    assert len(svgs) >= 8
    assert (tmp_path / "salida" / "separador.svg").is_file()
    # La lámina A5 se muestra achicada pero se guarda en A5.
    assert 'width="210mm"' in (tmp_path / "salida" / "separador.svg").read_text(
        encoding="utf-8"
    )


@pytest.mark.parametrize("nombre", ["introduccion.ipynb"])
def test_el_ejemplo_versionado_tiene_las_salidas(nombre):
    nb = nbformat.read(EJEMPLO.parent / nombre, as_version=4)
    assert any(c.get("outputs") for c in nb.cells if c.cell_type == "code"), (
        "regenerar con ejemplos/generar.py"
    )
