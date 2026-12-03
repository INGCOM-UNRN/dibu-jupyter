#!/usr/bin/env python3
"""Copia el esquema de dibu (../dibu/docs/manual/agentes/esquema.json) al paquete.

La API declarativa (`dg.stack(...)`) lo usa para los argumentos de cada tipo, su documentación
y los avisos de campos mal escritos. Correrlo cuando dibu agrega tipos o campos; la prueba
`test_esquema_al_dia` avisa cuando hace falta.

Uso: python3 scripts/actualizar_esquema.py [RUTA_A_DIBU]
"""

import shutil
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
DIBU = Path(sys.argv[1]) if len(sys.argv) > 1 else RAIZ.parent / "dibu"
ORIGEN = DIBU / "docs" / "manual" / "agentes" / "esquema.json"
DESTINO = RAIZ / "src" / "dibu_jupyter" / "esquema.json"

if not ORIGEN.is_file():
    sys.exit(f"no está {ORIGEN}")
shutil.copyfile(ORIGEN, DESTINO)
print(f"✓ {DESTINO.relative_to(RAIZ)}")
