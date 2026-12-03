import inspect
import json
import warnings

import pytest

import dibu_jupyter as dibu
from dibu_jupyter import AvisoDibu, Bloque, Grupo, blanco, dg, item, pagina
from dibu_jupyter.bloques import leer_bloques
from dibu_jupyter.declarativo import argumento_python, campo_dibu, esquema

from .conftest import DIBU


def test_nombres_de_python_y_de_dibu():
    assert campo_dibu("show_addresses") == "showAddresses"
    assert campo_dibu("showAddresses") == "showAddresses"
    assert campo_dibu("values") == "values"
    assert campo_dibu("from_") == "from" and campo_dibu("lambda_") == "lambda"
    assert argumento_python("showAddresses") == "show_addresses"
    assert argumento_python("from") == "from_"


def test_un_tipo_es_una_funcion_con_sus_campos():
    firma = inspect.signature(dg.stack)
    assert {"values", "capacity", "show_addresses", "title", "page"} <= set(
        firma.parameters
    )
    assert "Pila" in dg.stack.__doc__
    assert "stack" in dir(dg) and "process" in dir(dg)
    with pytest.raises(AttributeError, match="'stack'"):
        dg.stak  # noqa: B018


def test_bloque_con_blancos_y_yaml_de_ida_y_vuelta():
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        pila = dg.stack(values=[3, 7, blanco(1)], show_addresses=True, title="Pila")
    assert pila.bloque == {
        "type": "stack",
        "values": [3, 7, "1.blank"],
        "showAddresses": True,
        "title": "Pila",
    }
    texto = pila.yaml()
    assert "values: [3, 7, !blank 1]" in texto
    assert "showAddresses: true" in texto
    assert leer_bloques(texto)[0] == pila.bloque
    assert (
        repr(pila)
        == "dg.stack(values=[3, 7, blanco(1)], show_addresses=True, title='Pila')"
    )


def test_avisos_de_lo_que_dibu_ignora():
    with pytest.warns(AvisoDibu, match=r"'valuse' \(¿'values'\?\)"):
        dg.stack(valuse=[1])
    with pytest.warns(AvisoDibu, match="no es un valor admitido"):
        dg.matrix(variant="maping", rows=[[1]])
    with pytest.warns(AvisoDibu, match="espera True o False"):
        dg.stack(values=[1], show_addresses="sí")
    # Un tipo que el esquema no conoce: sin avisos.
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        assert dg.tipo("nuevo", foo=1).bloque == {"type": "nuevo", "foo": 1}


def test_con_copia_y_grupo():
    a = dg.queue(values=[1, 2])
    b = a.con(values=[1, 2, 3], title="Cola")
    assert a.bloque["values"] == [1, 2] and b.bloque["values"] == [1, 2, 3]
    assert "title" not in b.con(title=None).bloque
    g = a + b + dg.stack(values=[1])
    assert isinstance(g, Grupo) and len(g) == 3
    assert g.yaml().count("---") == 2
    assert [d.tipo for d in g.dibujar()] == ["queue", "queue", "stack"]


def test_dibujar_y_guardar(tmp_path):
    d = dg.tree(variant="avl", insert=[10, 20, 30]).dibujar(color=True)
    assert d.svg.startswith("<svg")
    ruta = dg.stack(values=[1]).save(tmp_path / "p.svg")
    assert ruta.read_text(encoding="utf-8").startswith("<svg")


def test_item_y_pagina():
    assert item(label_at="above", from_="A") == {"labelAt": "above", "from": "A"}
    p = pagina(
        "A3", title_block={"drawn_by": "dibu"}, max_scale=1.5, revisions=[{"rev": "A"}]
    )
    assert p == {
        "size": "A3",
        "titleBlock": {"drawnBy": "dibu"},
        "maxScale": 1.5,
        "revisions": [{"rev": "A"}],
    }


def test_proceso_con_referencias_a_puertos():
    planta = dg.process(title="Lazo de nivel", page=pagina("A5"))
    t = planta.equipo("T-101", "tank", at=(2, 3), level=0.6, label_at="above")
    p = planta.equipo("P-101", "pump", at=(5, 4.5))
    v = planta.equipo("LV-101", "control_valve", at=(7, 4.05), fail="closed")
    lt = planta.instrumento("LT 101", (3.8, 1.5))
    lic = planta.instrumento("LIC 101", (6, 1.5), "dcs")
    planta.linea(t.outlet, p.suction).linea(p.discharge, v.puerto("in")).linea(
        v.out, (9, 4.05)
    )
    planta.linea(t.puerto("e", 0.2), lt, kind="capillary", arrow=False)
    planta.linea(lt, lic, kind="electric").linea(lic, v.actuator, kind="pneumatic")
    planta.area("Área 100", (0, 0), (10, 6))
    planta.corrientes(["N.º", "Fluido"], [(1, "Agua")], title="Corrientes")
    b = planta.bloque
    assert b["equipment"][0] == {
        "id": "T-101",
        "kind": "tank",
        "at": [2, 3],
        "level": 0.6,
        "labelAt": "above",
    }
    assert b["lines"][0] == {"from": "T-101.outlet", "to": "P-101.suction"}
    assert b["lines"][3]["from"] == "T-101.e@0.2"
    assert b["instruments"][1] == {"tag": "LIC 101", "at": [6, 1.5], "location": "dcs"}
    assert b["streamTable"]["rows"] == [[1, "Agua"]]
    d = planta.dibujar()
    assert d.es_lamina and ">LV-101<" in d.svg
    assert leer_bloques(planta.yaml())[0] == b


def test_se_muestra_solo_en_ipython(ip):
    from IPython.utils.capture import capture_output

    with capture_output() as cap:
        dg.stack(values=[1])._ipython_display_()
    assert len(cap.outputs) == 1
    with capture_output() as cap:
        Bloque(
            "stack", {"values": [1], "variant": "x"}, validar=False
        )._ipython_display_()
        dg.tipo("no_existe")._ipython_display_()
    assert "dibu:" in cap.stdout


def test_esquema_al_dia():
    """El esquema del paquete tiene los mismos tipos, campos y valores que el de ../dibu."""
    origen = DIBU / "docs" / "manual" / "agentes" / "esquema.json"
    if not origen.is_file():
        pytest.skip("no está ../dibu")

    def forma(e):
        return {
            t: {c: d["valores"] for c, d in v["campos"].items()}
            for t, v in e["tipos"].items()
        }

    assert forma(esquema()) == forma(json.loads(origen.read_text(encoding="utf-8"))), (
        "el esquema de dibu cambió: correr scripts/actualizar_esquema.py"
    )
    assert set(esquema()["tipos"]) <= set(dibu.tipos())
