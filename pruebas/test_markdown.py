from dibu_jupyter import markdown
from dibu_jupyter.markdown import expandir


def test_bloques_dibu_estructura_y_statics_se_dibujan():
    texto = "# Pila\n\n```dibu\ntype: stack\nvalues: [1]\n```\n\n~~~estructura\ntype: queue\n~~~\n\n```python\nx = 1\n```\n"
    salida = expandir(texto)
    assert salida.count("data:image/svg+xml;base64,") == 2
    assert "```python\nx = 1\n```" in salida
    assert salida.startswith("# Pila")


def test_error_queda_en_el_texto():
    salida = expandir("```dibu\ntype: no_existe\n```\n")
    assert "Error de dibu" in salida


def test_markdown_devuelve_un_objeto_de_ipython():
    assert "data:image/svg+xml" in markdown("```dibu\ntype: stack\n```").data
