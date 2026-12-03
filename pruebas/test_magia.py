import pytest
from IPython.testing.globalipapp import start_ipython
from IPython.utils.capture import capture_output


@pytest.fixture(scope="module")
def ip():
    shell = start_ipython()
    # El shell de pruebas sólo formatea text/plain; un notebook formatea todos.
    shell.display_formatter.active_types = list(shell.display_formatter.formatters)
    shell.run_line_magic("load_ext", "dibu_jupyter")
    return shell


def test_magia_de_celda_muestra_el_svg(ip):
    with capture_output() as cap:
        ip.run_cell_magic("dibu", "--color", "type: stack\nvalues: [3, 7]\n")
    assert len(cap.outputs) == 1
    assert cap.outputs[0].data["image/svg+xml"].startswith("<svg")


def test_magia_guarda_variable_y_archivo(ip, tmp_path):
    destino = tmp_path / "cola.svg"
    with capture_output() as cap:
        ip.run_cell_magic(
            "dibu", f"-q -n cola -o {destino}", "type: queue\nvalues: [1, 2]\n"
        )
    assert cap.outputs == []
    assert ip.user_ns["cola"].tipo == "queue"
    assert destino.read_text(encoding="utf-8").startswith("<svg")


def test_varios_bloques_se_muestran_todos(ip):
    with capture_output() as cap:
        ip.run_cell_magic("dibu", "", "type: stack\n---\ntype: queue\n")
    assert len(cap.outputs) == 2


def test_error_sin_traceback(ip):
    from IPython.core.error import UsageError

    with pytest.raises(UsageError, match="no soportado"):
        ip.run_cell_magic("dibu", "", "type: no_existe\n")


def test_magia_de_linea_con_variable_y_archivo(ip, tmp_path):
    ip.user_ns["pila"] = {"type": "stack", "values": [5]}
    with capture_output() as cap:
        ip.run_line_magic("dibu", "pila -w 300")
    assert 'width="300"' in cap.outputs[0].data["image/svg+xml"]
    archivo = tmp_path / "heap.yaml"
    archivo.write_text("type: heap\nvalues: [9, 4, 7]\n", encoding="utf-8")
    with capture_output() as cap:
        ip.run_line_magic("dibu", str(archivo))
    assert len(cap.outputs) == 1
    from IPython.core.error import UsageError

    with pytest.raises(UsageError, match="no es un archivo"):
        ip.run_line_magic("dibu", "no_hay_tal_cosa")


def test_tipos(ip):
    with capture_output() as cap:
        ip.run_line_magic("dibu_tipos", "")
    assert "stack" in cap.stdout
