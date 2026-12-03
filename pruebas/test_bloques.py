import pytest

from dibu_jupyter import ErrorDibu, leer_bloques
from dibu_jupyter.bloques import bloques_de


def test_un_bloque_una_lista_y_varios_documentos():
    assert leer_bloques("type: stack\nvalues: [1]") == [
        {"type": "stack", "values": [1]}
    ]
    assert len(leer_bloques("- {type: stack}\n- {type: queue}")) == 2
    assert len(leer_bloques("type: stack\n---\ntype: queue\n---\n")) == 2
    assert leer_bloques("blocks:\n  - {type: heap}")[0]["type"] == "heap"


def test_blank_llega_con_el_sufijo_que_entiende_dibu():
    b = leer_bloques("type: queue\nvalues: [!blank 4, 5]\nmeta: !blank {a: 1}")[0]
    assert b["values"] == ["4.blank", 5]
    assert b["meta"] == {"a": "1.blank"}


def test_errores_claros():
    with pytest.raises(ErrorDibu, match="YAML"):
        leer_bloques("type: [")
    with pytest.raises(ErrorDibu, match="'type'"):
        leer_bloques("values: [1]")
    with pytest.raises(ErrorDibu, match="ningún bloque"):
        leer_bloques("")
    with pytest.raises(TypeError):
        bloques_de(42)


def test_fuentes(tmp_path):
    archivo = tmp_path / "pila.yaml"
    archivo.write_text("type: stack\nvalues: [1, 2]\n", encoding="utf-8")
    assert bloques_de(archivo)[0]["values"] == [1, 2]
    assert bloques_de(str(archivo))[0]["type"] == "stack"
    assert bloques_de({"type": "stack"}) == [{"type": "stack"}]
    assert len(bloques_de([{"type": "stack"}, {"type": "queue"}])) == 2
