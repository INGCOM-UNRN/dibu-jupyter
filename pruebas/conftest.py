"""Las pruebas usan el dibu de `DIBU_BIN`, el de ../dibu (compilado) o el del PATH."""

import os
import shutil
from pathlib import Path

import pytest

import dibu_jupyter

RAIZ = Path(__file__).resolve().parents[1]
DIBU = RAIZ.parent / "dibu"


def _binario():
    if os.environ.get("DIBU_BIN"):
        return os.environ["DIBU_BIN"]
    for perfil in ("debug", "release"):
        candidato = DIBU / "target" / perfil / "dibu"
        if candidato.is_file():
            return str(candidato)
    return shutil.which("dibu")


BINARIO = _binario()


@pytest.fixture(autouse=True, scope="session")
def binario_dibu():
    if not BINARIO:
        pytest.skip("no hay binario de dibu (DIBU_BIN, ../dibu/target o el PATH)")
    os.environ["DIBU_BIN"] = BINARIO
    dibu_jupyter.usar_binario(BINARIO)
    return BINARIO


@pytest.fixture
def laminas():
    carpeta = DIBU / "fixtures" / "laminas"
    if not carpeta.is_dir():
        pytest.skip("no está ../dibu/fixtures/laminas")
    return carpeta


@pytest.fixture(scope="session")
def ip():
    """Un shell de IPython con la extensión cargada, que formatea como un notebook."""
    from IPython.testing.globalipapp import start_ipython

    shell = start_ipython()
    # El shell de pruebas sólo formatea text/plain; un notebook formatea todos.
    shell.display_formatter.active_types = list(shell.display_formatter.formatters)
    shell.run_line_magic("load_ext", "dibu_jupyter")
    return shell
