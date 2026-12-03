#!/usr/bin/env python3
"""Genera ejemplos/introduccion.ipynb y lo ejecuta, para que quede con los diagramas dibujados.

Uso (desde la raíz del repositorio): uv run python ejemplos/generar.py

Necesita el binario de dibu (DIBU_BIN, el de ../dibu/target o el del PATH).
"""

from pathlib import Path

import nbformat
from nbclient import NotebookClient
from nbformat.v4 import new_code_cell, new_markdown_cell, new_notebook

AQUI = Path(__file__).resolve().parent

CELDAS = [
    new_markdown_cell(
        "# dibu en Jupyter\n\n"
        "[dibu](https://github.com/INGCOM-UNRN/dibu) dibuja diagramas educativos (estructuras de "
        "datos, control de procesos, química, sistemas digitales, señales…) a partir de bloques "
        "YAML. Con `dibu-jupyter` se dibujan en el notebook: con la magia `%%dibu`, desde Python o "
        "dentro de un texto Markdown.\n\n"
        "```sh\npip install 'dibu-jupyter[motor] @ git+https://github.com/INGCOM-UNRN/dibu-jupyter'\n```"
    ),
    new_code_cell("%load_ext dibu_jupyter"),
    new_markdown_cell(
        "## La magia `%%dibu`\n\nLa celda es el mismo YAML de los apuntes y de los bancos de "
        "preguntas. Por omisión se dibuja con la paleta de tinta (para imprimir); `--color` usa la "
        "de color."
    ),
    new_code_cell(
        "%%dibu\n"
        "type: stack\n"
        "title: Pila después de tres push\n"
        "values: [3, 7, 1]\n"
        "capacity: 5"
    ),
    new_code_cell(
        "%%dibu --color\n"
        "type: linked_list\n"
        "title: Lista circular doblemente enlazada\n"
        "variant: circular_doubly\n"
        'values: ["α", "β", "γ"]\n'
        'pointers: "actual:1"\n'
        "---\n"
        "type: karnaugh\n"
        "title: Mapa de Karnaugh de 4 variables\n"
        "vars: [A, B, C, D]\n"
        "minterms: [0, 1, 2, 5, 6, 7, 8, 9, 10, 14]\n"
        "implicants: true"
    ),
    new_markdown_cell(
        "Las opciones: `-c/--color`, `-t/--theme` (`ink`, `color`, `high-contrast`, `dark`), "
        "`-w/--width` (el ancho en pantalla), `-o/--save` (guarda `.svg`, `.png` o `.pdf`), "
        "`-n/--name` (guarda el diagrama en una variable) y `-q/--quiet` (no lo muestra). "
        "`%dibu_tipos` lista los tipos disponibles."
    ),
    new_code_cell(
        "%%dibu --theme dark --width 520\n"
        "type: bode\n"
        "title: Bode de L(s) = 10 / (s(s+1)(s+10))\n"
        "system: {k: 10, poles: [0, -1, -10]}\n"
        "asymptotes: true\n"
        "margins: true"
    ),
    new_markdown_cell(
        "## Desde Python\n\n`dibujar` acepta un diccionario, una lista de bloques, un texto YAML "
        "o la ruta a un archivo, así que los diagramas se pueden armar con datos calculados."
    ),
    new_code_cell(
        "import dibu_jupyter as dibu\n\n"
        "inserciones = [10, 20, 30, 40, 50, 25]\n"
        "dibu.dibujar({\n"
        '    "type": "tree",\n'
        '    "title": f"AVL después de insertar {inserciones}",\n'
        '    "variant": "avl",\n'
        '    "insert": inserciones,\n'
        "}, color=True)"
    ),
    new_markdown_cell(
        "## Modo ejercicio\n\n`!blank X` usa el valor para calcular y lo dibuja como un renglón "
        "para completar; `blank: true` deja en blanco todo lo que el diagrama calcula."
    ),
    new_code_cell(
        "%%dibu\n"
        "type: stack\n"
        "title: ¿Qué queda en el tope?\n"
        "values: [3, 7, !blank 1]\n"
        "---\n"
        "type: karnaugh\n"
        'title: "Ejercicio: agrupar y simplificar"\n'
        "expr: \"A'B'C + A'BC + AB'C + ABC'\"\n"
        "blank: true"
    ),
    new_markdown_cell(
        "## Markdown con bloques de dibu\n\n`dibu.markdown` muestra un texto Markdown con los "
        "bloques ```` ```dibu ```` (o ```` ```estructura ````) dibujados, como en los apuntes."
    ),
    new_code_cell(
        "dibu.markdown('''\n"
        "Un *heap* binario guarda el árbol en un arreglo:\n\n"
        "```dibu\n"
        "type: tree\n"
        "variant: heap\n"
        "values: [90, 70, 80, 30]\n"
        "showArray: true\n"
        "```\n"
        "''')"
    ),
    new_markdown_cell(
        "## Láminas de página completa\n\nCon `page`, el diagrama ocupa una hoja A0 a A6 con "
        "marco y cajetín (sólo con la CLI de dibu, no en la versión web). En el notebook se "
        "muestra achicado; `save` lo guarda con el tamaño real de la hoja."
    ),
    new_code_cell(
        "%%dibu -n lamina\n"
        "type: process\n"
        "title: Separador flash\n"
        "page:\n"
        "  size: A5\n"
        '  titleBlock: {drawing: PID-300, date: "2026-12-03", drawnBy: dibu, sheet: 1/1}\n'
        "equipment:\n"
        "  - {id: V-301, kind: vessel, at: [5, 3], name: Separador, level: 0.4}\n"
        "  - {id: CV-301, kind: control_valve, at: [1.5, 2.55]}\n"
        "  - {id: PSV-301, kind: safety_valve, at: [7.5, 0.4]}\n"
        "  - {id: F-301, kind: filter, at: [9, 5.2]}\n"
        "instruments:\n"
        "  - {tag: PIC 301, at: [3, 0.4], location: plc}\n"
        "  - {tag: LAH 301, at: [8, 2.5], location: interlock}\n"
        "lines:\n"
        "  - {from: [0, 2.55], to: CV-301.in}\n"
        "  - {from: CV-301.out, to: V-301.w@0.27}\n"
        "  - {from: V-301.vent, to: PSV-301.in, kind: minor}\n"
        "  - {from: V-301.outlet, to: F-301.in, route: vh}\n"
        "  - {from: PIC 301, to: CV-301.actuator, kind: software}\n"
        "  - {from: V-301.e@0.6, to: LAH 301, kind: signal}"
    ),
    new_code_cell("lamina.save('salida/separador.svg')  # o .pdf / .png, en A5"),
]


def main() -> None:
    nb = new_notebook(cells=CELDAS)
    nb.metadata["kernelspec"] = {
        "name": "python3",
        "display_name": "Python 3",
        "language": "python",
    }
    NotebookClient(
        nb, timeout=120, resources={"metadata": {"path": str(AQUI)}}
    ).execute()
    destino = AQUI / "introduccion.ipynb"
    nbformat.write(nb, destino)
    print(f"✓ {destino}")


if __name__ == "__main__":
    main()
