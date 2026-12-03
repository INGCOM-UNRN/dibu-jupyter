"""La disposición automática: `Proceso.autolayout`, `disponer` y `%%dibu --layout`."""

import importlib
import json
import stat

import pytest

from dibu_jupyter import ErrorDibu, Ref, dg, disponer, leer_bloques


def _planta():
    planta = dg.process(title="Lazo de nivel")
    t = planta.equipo("T-101", "tank", level=0.6)
    p = planta.equipo("P-101", "pump")
    v = planta.equipo("LV-101", "control_valve", fail="closed")
    sal = planta.equipo("SAL", "offpage", label="A PLANTA")
    lt = planta.instrumento("LT 101")
    lic = planta.instrumento("LIC 101", location="dcs")
    planta.linea(t.outlet, p.suction).linea(p.discharge, v.puerto("in"))
    planta.linea(v.out, sal)
    planta.linea(t.puerto("e", 0.3), lt, kind="capillary", arrow=False)
    planta.linea(lt, lic, kind="electric").linea(lic, v.actuator, kind="pneumatic")
    return planta


def test_sin_posiciones_se_dibuja_igual():
    planta = _planta()
    assert all("at" not in e for e in planta.bloque["equipment"])
    assert ">LV-101<" in planta.dibujar().svg


def test_autolayout_completa_los_at_y_respeta_los_dados():
    planta = _planta()
    planta.campos["equipment"][0]["at"] = [2, 3]
    assert planta.autolayout() is planta
    b = planta.bloque
    posiciones = {e["id"]: e["at"] for e in b["equipment"]}
    assert posiciones["T-101"] == [2, 3]
    # La cadena va de izquierda a derecha.
    assert posiciones["T-101"][0] < posiciones["P-101"][0] < posiciones["LV-101"][0]
    assert all(len(i["at"]) == 2 for i in b["instruments"])
    # El YAML los trae, después de `kind` (o de `tag`).
    assert "{id: P-101, kind: pump, at: [" in planta.yaml()
    assert leer_bloques(planta.yaml())[0] == b
    # Con todo escrito, una segunda pasada no cambia nada; con reset, se recalcula el tanque.
    assert planta.autolayout().bloque == b
    assert planta.autolayout(reset=True).bloque["equipment"][0]["at"] != [2, 3]


def test_disponer_no_toca_el_resto_del_texto():
    texto = (
        "# un comentario\n"
        "type: process\n"
        "equipment:\n"
        "  - id: T-1   # el tanque\n"
        "    kind: tank\n"
        "  - {id: P-1, kind: pump, at: [9, 9]}\n"
        "lines:\n"
        "  - {from: T-1.outlet, to: P-1.suction}\n"
    )
    nuevo = disponer(texto)
    renglones = nuevo.splitlines()
    assert renglones[:5] == texto.splitlines()[:5]
    assert renglones[5].startswith("    at: [")
    assert "{id: P-1, kind: pump, at: [9, 9]}" in nuevo
    assert disponer(nuevo) == nuevo


def test_magia_layout_reescribe_la_celda(ip, monkeypatch):
    llamadas = []
    monkeypatch.setattr(
        ip, "set_next_input", lambda texto, replace=False: llamadas.append((texto, replace))
    )
    celda = "type: process\nequipment:\n  - {id: T-1, kind: tank}\n---\ntype: stack\n"
    ip.run_cell_magic("dibu", "--layout -q -n p", celda)
    ((texto, replace),) = llamadas
    assert replace
    assert texto.startswith("%%dibu -q -n p\ntype: process\nequipment:\n  - {id: T-1, kind: tank, at: [")
    assert texto.endswith("---\ntype: stack")
    assert len(ip.user_ns["p"]) == 2
    # Si ya está todo, no reescribe.
    llamadas.clear()
    ip.run_cell_magic("dibu", "-l -q", texto.split("\n", 1)[1])
    assert llamadas == []


def test_binario_sin_layout(tmp_path):
    motor = importlib.import_module("dibu_jupyter.motor")
    viejo = tmp_path / "dibu"
    viejo.write_text(
        "#!/bin/sh\necho \"error: unrecognized subcommand 'layout'\" >&2\nexit 2\n"
    )
    viejo.chmod(viejo.stat().st_mode | stat.S_IEXEC)
    with pytest.raises(ErrorDibu, match="no tiene `layout`"):
        motor.Motor(str(viejo)).layout("type: process\n")


def test_autolayout_de_instrumentation():
    b = dg.instrumentation(
        equipment=[
            {"id": "TK", "kind": "tank", "label": "TK-1"},
            {"id": "P1", "kind": "pump"},
        ],
        instruments=[{"id": "LT", "tag": "LT 1"}],
        lines=[{"from": "TK", "to": "P1"}, {"from": "TK", "to": "LT", "kind": "capillary"}],
    )
    equipos = b.campos["equipment"]
    b.autolayout()
    assert all("at" in e for e in b.bloque["equipment"] + b.bloque["instruments"])
    assert b.bloque["equipment"][0]["at"][0] < b.bloque["equipment"][1]["at"][0]
    # Los diccionarios del usuario no se tocan.
    assert all("at" not in e for e in equipos)
    with pytest.raises(ErrorDibu, match="no tiene disposición automática"):
        dg.stack(values=[1]).autolayout()


def test_area_por_miembros():
    planta = _planta()
    tanque, bomba = Ref("T-101"), Ref("P-101")
    planta.area("Área 100", miembros=[tanque, bomba, "LT 101"])
    planta.area("Área 200", (0, 0), (5, 5))
    areas = planta.bloque["areas"]
    assert areas[0] == {"label": "Área 100", "members": ["T-101", "P-101", "LT 101"]}
    assert areas[1] == {"label": "Área 200", "from": [0, 0], "to": [5, 5]}
    with pytest.raises(ValueError, match="no los dos"):
        planta.area("X", (0, 0), (1, 1), miembros=[tanque])
    with pytest.raises(ValueError, match="faltan"):
        planta.area("X")
    planta.campos["areas"] = areas[:1]
    assert 'stroke-dasharray="12 4 3 4"' in planta.autolayout().dibujar().svg


def test_autolayout_de_molecule():
    atomos = [
        {"id": "c1", "el": "CH3"},
        {"id": "c2"},
        {"id": "o1", "el": "O", "from": "c2", "bond": 2},
        "OH",
    ]
    m = dg.molecule(
        rings=[
            {"size": 6, "ids": ["x1", "x2", "x3", "x4", "x5", "x6"]},
            {"size": 6, "ids": ["x1", "x6", "y1", "y2", "y3", "y4"]},
        ],
        atoms=atomos,
        bonds=[["x3", "c1"], ["c1", "c2"], ["c2", "a3"]],
    )
    m.autolayout()
    anillo = m.bloque["rings"][1]
    assert list(anillo)[:4] == ["size", "center", "start", "ids"]
    a = m.bloque["atoms"]
    assert list(a[0])[:4] == ["id", "el", "from", "angle"] and a[0]["from"] == "x3"
    assert a[1]["from"] == "c1" and "angle" in a[1]
    assert list(a[2]) == ["id", "el", "from", "angle", "bond"]
    # El átomo escrito como texto pasa a diccionario.
    assert a[3]["el"] == "OH" and a[3]["from"] == "c2"
    assert atomos[1] == {"id": "c2"}, "los diccionarios del usuario no se tocan"
    # Ya está todo ubicado: otra pasada no cambia nada, y se dibuja.
    antes = json.dumps(m.bloque)
    assert json.dumps(m.autolayout().bloque) == antes
    assert "<svg" in m.dibujar().svg
