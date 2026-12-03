import shutil

import pytest

import dibu_jupyter as dibu
from dibu_jupyter import Diagrama, Diagramas, ErrorDibu


def test_un_bloque_devuelve_un_diagrama_que_jupyter_muestra():
    d = dibu.dibujar({"type": "stack", "values": [3, 7, 1]})
    assert isinstance(d, Diagrama)
    assert d.tipo == "stack"
    assert d._repr_svg_().startswith("<svg")
    assert not d.es_lamina
    assert d.data_uri().startswith("data:image/svg+xml;base64,")


def test_varios_bloques_y_paletas():
    ds = dibu.dibujar("type: stack\nvalues: [1]\n---\ntype: queue\nvalues: [2]")
    assert isinstance(ds, Diagramas) and [d.tipo for d in ds] == ["stack", "queue"]
    tinta = dibu.dibujar({"type": "stack", "values": [1]}).svg
    color = dibu.dibujar({"type": "stack", "values": [1]}, color=True).svg
    oscuro = dibu.dibujar({"type": "stack", "values": [1]}, theme="dark").svg
    assert len({tinta, color, oscuro}) == 3


def test_error_de_dibu_con_el_bloque():
    with pytest.raises(ErrorDibu, match="no soportado"):
        dibu.dibujar({"type": "no_existe"})
    with pytest.raises(ErrorDibu, match=r"bloque 2 \(no_existe\)"):
        dibu.dibujar([{"type": "stack"}, {"type": "no_existe"}])


def test_ancho_para_mostrar_no_cambia_el_svg():
    d = dibu.dibujar({"type": "stack", "values": [1, 2]}, ancho=500)
    assert 'width="500"' in d._repr_svg_()
    assert 'width="500"' not in d.svg


def test_lamina_de_pagina_completa(laminas):
    d = dibu.dibujar(laminas / "a3_destilacion.yaml")
    assert d.es_lamina
    assert 'width="420mm"' in d.svg
    assert f'width="{dibu.diagrama.ANCHO_LAMINA}"' in d._repr_svg_()


def test_tipos_y_temas():
    assert "stack" in dibu.tipos()
    assert "dark" in dibu.temas()


def test_guardar(tmp_path):
    ds = dibu.dibujar(
        [{"type": "stack", "values": [1]}, {"type": "queue", "values": [1]}]
    )
    rutas = ds.save(tmp_path / "par.svg")
    assert [r.name for r in rutas] == ["par_1.svg", "par_2.svg"]
    assert rutas[0].read_text(encoding="utf-8").startswith("<svg")
    with pytest.raises(ErrorDibu, match="formato"):
        ds[0].save(tmp_path / "x.gif")


@pytest.mark.skipif(not shutil.which("rsvg-convert"), reason="sin rsvg-convert")
def test_guardar_pdf_y_png(tmp_path):
    d = dibu.dibujar({"type": "stack", "values": [1]})
    assert d.save(tmp_path / "p.pdf").read_bytes().startswith(b"%PDF")
    assert d.save(tmp_path / "p.png").read_bytes().startswith(b"\x89PNG")


def test_sin_binario(monkeypatch):
    import importlib

    # `dibu_jupyter.motor` es también la función que devuelve el motor: importar el módulo.
    motor = importlib.import_module("dibu_jupyter.motor")

    with pytest.raises(ErrorDibu, match="no se pudo ejecutar"):
        motor.Motor("/no/existe/dibu").dibujar([{"type": "stack"}])
    monkeypatch.delenv("DIBU_BIN")
    monkeypatch.setattr(motor, "buscar_binario", lambda: None)
    with pytest.raises(ErrorDibu, match="DIBU_BIN"):
        motor.Motor().dibujar([{"type": "stack"}])
