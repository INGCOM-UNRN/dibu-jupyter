"""Diagramas descritos en Python: `dg.stack(values=[3, 7, 1], show_addresses=True)`.

Cada tipo de dibu es una función de `dg` con los campos del tipo como argumentos con nombre, en
snake_case (`show_addresses` es el campo `showAddresses`). Devuelve un `Bloque`: la descripción
del diagrama, que el notebook muestra dibujado y que se puede cambiar (`con`), combinar (`+`),
dibujar con opciones (`dibujar`) o pasar a YAML para un apunte (`yaml`).

Los campos se contrastan con el esquema de dibu: como dibu ignora sin avisar un campo mal
escrito o un valor fuera de la lista, acá eso da un `AvisoDibu`.

Para los diagramas de proceso hay un constructor con referencias a los puertos::

    planta = dg.process(title="Lazo de nivel", page=pagina("A4"))
    t = planta.equipo("T-101", "tank", at=(2, 3), level=0.6)
    p = planta.equipo("P-101", "pump", at=(5, 4.5))
    planta.linea(t.outlet, p.suction)
"""

from __future__ import annotations

import copy
import difflib
import inspect
import json
import keyword
import re
import warnings
from functools import cache
from importlib import resources
from typing import Any

import yaml

from .motor import ErrorDibu


class AvisoDibu(UserWarning):
    """Un campo o un valor que dibu va a ignorar: el diagrama sale distinto de lo pedido."""


# --------------------------------------------------------------------------- esquema


@cache
def esquema() -> dict:
    """El esquema de dibu (`docs/manual/agentes/esquema.json`), copiado en el paquete."""
    texto = (
        resources.files(__package__)
        .joinpath("esquema.json")
        .read_text(encoding="utf-8")
    )
    return json.loads(texto)


def _parecidos(palabra: str, opciones) -> str:
    cerca = difflib.get_close_matches(palabra, list(opciones), n=3, cutoff=0.6)
    return f" (¿{', '.join(repr(c) for c in cerca)}?)" if cerca else ""


def _campos_validos(tipo: str) -> set[str] | None:
    t = esquema()["tipos"].get(tipo)
    if t is None:
        return None
    simples = {c for c in t["campos"] if "[" not in c and "." not in c}
    return simples | set(esquema()["comunes"]) | set(t.get("aceptados", [])) | {"type"}


def avisos(bloque: dict) -> list[str]:
    """Lo que dibu va a ignorar de un bloque: campos que no existen y valores fuera de la lista."""
    tipo = bloque.get("type")
    validos = _campos_validos(str(tipo))
    if validos is None:
        return []
    campos = esquema()["tipos"][tipo]["campos"]
    salida = []
    for clave, valor in bloque.items():
        if clave not in validos:
            salida.append(
                f"{tipo}: dibu ignora el campo '{clave}'{_parecidos(clave, validos)}"
            )
            continue
        c = campos.get(clave)
        if not c:
            continue
        if (
            c["valores"]
            and isinstance(valor, str)
            and not valor.endswith(".blank")
            and valor not in c["valores"]
        ):
            salida.append(
                f"{tipo}: '{clave}: {valor}' no es un valor admitido ({', '.join(c['valores'])})"
            )
        if (
            c["tipo"].startswith("sí/no")
            and isinstance(valor, str)
            and not valor.endswith(".blank")
        ):
            salida.append(
                f"{tipo}: '{clave}' espera True o False, no el texto {valor!r}"
            )
    return salida


# --------------------------------------------------------------------------- nombres y valores


def campo_dibu(nombre: str) -> str:
    """El nombre de campo de dibu para un argumento de Python.

    `show_addresses` → `showAddresses`; `from_` → `from` y `lambda_` → `lambda` (palabras
    reservadas de Python). Un nombre que ya está en camelCase queda igual.
    """
    if nombre.endswith("_") and keyword.iskeyword(nombre[:-1]):
        return nombre[:-1]
    partes = nombre.split("_")
    if len(partes) == 1 or not all(partes):
        return nombre
    return partes[0] + "".join(p[:1].upper() + p[1:] for p in partes[1:])


def argumento_python(campo: str) -> str:
    """El argumento de Python para un campo de dibu (la inversa de `campo_dibu`)."""
    if keyword.iskeyword(campo):
        return campo + "_"
    return re.sub(r"(?<=[a-z0-9])([A-Z])", lambda m: "_" + m.group(1).lower(), campo)


class Blanco:
    """Un valor que dibu usa para calcular y dibuja como un renglón para completar."""

    def __init__(self, valor: Any):
        self.valor = valor

    def __repr__(self) -> str:
        return f"blanco({self.valor!r})"


def blanco(valor: Any) -> Blanco:
    """`blanco(7)` es el `!blank 7` del YAML: el modo ejercicio para un valor."""
    return Blanco(valor)


def a_dibu(valor: Any) -> Any:
    """Un valor de Python como lo lee dibu: tuplas a listas, `blanco` a `"X.blank"`, bloques y
    referencias a su forma de dibu."""
    if isinstance(valor, Blanco):
        interno = a_dibu(valor.valor)
        if isinstance(interno, list):
            return [a_dibu(Blanco(x)) for x in interno]
        if isinstance(interno, dict):
            return {k: a_dibu(Blanco(x)) for k, x in interno.items()}
        if isinstance(interno, bool):
            return f"{'true' if interno else 'false'}.blank"
        return f"{interno}.blank"
    if isinstance(valor, Bloque):
        return valor.bloque
    if isinstance(valor, Ref):
        return str(valor)
    if isinstance(valor, dict):
        return {str(k): a_dibu(v) for k, v in valor.items()}
    if isinstance(valor, (list, tuple)):
        return [a_dibu(x) for x in valor]
    return valor


def item(**campos: Any) -> dict:
    """Un objeto anidado (un equipo, una transición, un nodo…) con los nombres en snake_case.

    `item(label_at="above", from_="A")` es `{"labelAt": "above", "from": "A"}`.
    """
    return {campo_dibu(k): a_dibu(v) for k, v in campos.items()}


def pagina(size: str = "A4", orientation: str | None = None, **campos: Any) -> dict:
    """El campo `page` de una lámina de página completa (sólo en la CLI de dibu).

    `pagina("A3", title_block={"drawing": "PID-100", "drawn_by": "dibu"}, notes=[...])`.
    Los objetos anidados (`title_block`, `revisions`) también aceptan snake_case.
    """
    salida: dict[str, Any] = {"size": size}
    if orientation is not None:
        salida["orientation"] = orientation
    for k, v in campos.items():
        if isinstance(v, dict):
            v = item(**v)
        elif isinstance(v, list) and all(isinstance(x, dict) for x in v):
            v = [item(**x) for x in v]
        salida[campo_dibu(k)] = a_dibu(v)
    return salida


# --------------------------------------------------------------------------- bloques


class Bloque:
    """La descripción de un diagrama de dibu.

    En el notebook se muestra dibujado. `bloque` es el diccionario que recibe dibu; `con(...)`
    devuelve una copia con campos cambiados; `+` junta varios en un `Grupo`; `dibujar(...)`
    acepta `color`, `theme` y `ancho`; `yaml()` lo escribe como un bloque ```dibu.
    """

    def __init__(
        self, tipo: str, campos: dict[str, Any] | None = None, *, validar: bool = True
    ):
        self.tipo = tipo
        self.campos: dict[str, Any] = {}
        self._validar = validar
        self._actualizar(campos or {})

    def _actualizar(self, campos: dict[str, Any]) -> None:
        for k, v in campos.items():
            if v is None:
                self.campos.pop(campo_dibu(k), None)
            else:
                self.campos[campo_dibu(k)] = v
        if self._validar:
            for aviso in avisos(self.bloque):
                warnings.warn(aviso, AvisoDibu, stacklevel=4)

    @property
    def bloque(self) -> dict:
        """El bloque tal como lo recibe dibu."""
        return {"type": self.tipo, **{k: a_dibu(v) for k, v in self.campos.items()}}

    def con(self, **campos: Any) -> Bloque:
        """Una copia con estos campos cambiados (`None` quita un campo)."""
        nuevo = copy.deepcopy(self)
        nuevo._actualizar(campos)
        return nuevo

    def dibujar(
        self, *, color: bool = False, theme: Any = None, ancho: float | None = None
    ):
        """Lo dibuja: devuelve un `Diagrama` (con `svg` y `save`)."""
        from . import dibujar

        return dibujar(self.bloque, color=color, theme=theme, ancho=ancho)

    def save(self, ruta, **opciones) -> Any:
        """Lo dibuja y lo guarda como `.svg`, `.png` o `.pdf`."""
        return self.dibujar(**opciones).save(ruta)

    def yaml(self) -> str:
        """El bloque en YAML, listo para un apunte o un banco de preguntas."""
        return _a_yaml(self.bloque)

    def autolayout(self, reset: bool = False) -> Bloque:
        """Escribe en el bloque las posiciones que elige la disposición automática.

        En `process` e `instrumentation` completa los `at` que faltan en equipos e
        instrumentos; en `molecule`, el `from` y `angle` (o `at`) de los átomos sin posición,
        el `angle` de los `from` sin ángulo y el `center` y `start` de los anillos sin centro.
        Con `reset` recalcula también lo que ya está (en `molecule`, salvo los `at`). Devuelve
        el mismo bloque, para encadenar: `planta.autolayout().yaml()`. Las posiciones dadas se
        respetan y lo demás se acomoda alrededor.
        """
        from .bloques import leer_bloques
        from .motor import motor

        listas = _POSICIONES.get(self.tipo)
        if listas is None:
            raise ErrorDibu(
                f"{self.tipo} no tiene disposición automática "
                "(la tienen process, instrumentation y molecule)"
            )
        texto = motor().layout(
            json.dumps(self.bloque, ensure_ascii=False), reset=reset
        )
        (nuevo,) = leer_bloques(texto)
        for lista, claves in listas.items():
            # Copias: los diccionarios pueden ser del usuario.
            propios = [
                dict(e) if isinstance(e, dict) else e
                for e in self.campos.get(lista, [])
            ]
            for i, calculado in enumerate(nuevo.get(lista, [])):
                if not isinstance(calculado, dict) or i >= len(propios):
                    continue
                valores = {c: calculado[c] for c in claves if c in calculado}
                if not isinstance(propios[i], dict):
                    # Un átomo escrito como texto (`"O"`): pasa a diccionario.
                    if valores:
                        propios[i] = calculado
                    continue
                _poner(propios[i], valores, _ANCLAS[lista])
            if propios:
                self.campos[lista] = propios
        return self

    def __add__(self, otro: Bloque | Grupo) -> Grupo:
        return Grupo([self]) + otro

    def _ipython_display_(self) -> None:
        _mostrar(self.bloque)

    def __eq__(self, otro: object) -> bool:
        return isinstance(otro, Bloque) and otro.bloque == self.bloque

    def __repr__(self) -> str:
        args = ", ".join(f"{argumento_python(k)}={v!r}" for k, v in self.campos.items())
        return f"dg.{self.tipo}({args})"


class Grupo(list):
    """Varios bloques: se muestran uno debajo del otro y se escriben separados por `---`."""

    def __add__(self, otro):  # type: ignore[override]
        if isinstance(otro, Bloque):
            return Grupo([*self, otro])
        return Grupo([*self, *otro])

    def dibujar(
        self, *, color: bool = False, theme: Any = None, ancho: float | None = None
    ):
        from . import dibujar_todos

        return dibujar_todos(
            [b.bloque for b in self], color=color, theme=theme, ancho=ancho
        )

    def yaml(self) -> str:
        return "---\n".join(b.yaml() for b in self)

    def _ipython_display_(self) -> None:
        for b in self:
            b._ipython_display_()


def _mostrar(bloque: dict) -> None:
    from IPython.display import display

    from . import dibujar

    try:
        display(dibujar(bloque))
    except ErrorDibu as e:
        # Como la magia: el mensaje de dibu, sin traceback.
        print(f"dibu: {e}")


class _Volcador(yaml.SafeDumper):
    """Escribe como en los apuntes: el bloque en líneas y lo de adentro compacto."""

    raiz: Any = None

    def increase_indent(self, flow: bool = False, indentless: bool = False):
        # `  - {…}` dentro de una clave, como en los apuntes.
        return super().increase_indent(flow, False)


def _escalar(v: Any) -> bool:
    return not isinstance(v, (dict, list))


def _simple(v: Any) -> bool:
    """Un escalar, una lista de escalares o una lista de listas de escalares (`[[3, 4.5]]`)."""
    return _escalar(v) or (
        isinstance(v, list)
        and all(
            _escalar(x) or (isinstance(x, list) and all(map(_escalar, x))) for x in v
        )
    )


def _lista(volcador: _Volcador, datos: list):
    # `values: [3, 7, 1]` en una línea.
    return volcador.represent_sequence(
        "tag:yaml.org,2002:seq", datos, flow_style=all(_simple(x) for x in datos)
    )


def _dict(volcador: _Volcador, datos: dict):
    # `{id: T-101, kind: tank, at: [2, 3]}` en una línea, salvo el bloque mismo.
    compacto = (
        datos is not volcador.raiz
        and len(datos) <= 10
        and all(_simple(v) for v in datos.values())
    )
    return volcador.represent_mapping(
        "tag:yaml.org,2002:map", datos, flow_style=compacto
    )


_Volcador.add_representer(list, _lista)
_Volcador.add_representer(dict, _dict)


def _a_yaml(bloque: dict) -> str:
    _Volcador.raiz = bloque
    try:
        salida = yaml.dump(
            bloque, Dumper=_Volcador, allow_unicode=True, sort_keys=False, width=100
        )
    finally:
        _Volcador.raiz = None
    # `"X.blank"` se escribe `!blank X`, como se escribe a mano.
    salida = re.sub(r"""(['"])([^'"\n]*?)\.blank\1""", r"!blank \1\2\1", salida)
    return re.sub(r"""([^\s,\[\]{}'"!]+)\.blank(?=[\s,\]}]|$)""", r"!blank \1", salida)


# --------------------------------------------------------------------------- proceso


class Ref:
    """Un equipo o instrumento de un diagrama de proceso; sus atributos son sus puertos.

    `bomba.discharge` es `"P-101.discharge"`, `tanque.e` es `"T-101.e"` y
    `tanque.puerto("e", 0.3)` es `"T-101.e@0.3"`.
    """

    def __init__(self, id: str):
        self.id = id

    def puerto(self, nombre: str, fraccion: float | None = None) -> str:
        return (
            f"{self.id}.{nombre}"
            if fraccion is None
            else f"{self.id}.{nombre}@{fraccion:g}"
        )

    def __getattr__(self, nombre: str) -> str:
        if nombre.startswith("_"):
            raise AttributeError(nombre)
        return f"{self.id}.{nombre}"

    def __str__(self) -> str:
        return self.id

    def __repr__(self) -> str:
        return f"Ref({self.id!r})"


def _punto(p: Any) -> Any:
    if isinstance(p, Ref):
        return p.id
    if isinstance(p, tuple):
        return list(p)
    return p


# Las claves de posición que escribe `dibu layout`, por tipo y lista.
_POSICIONES: dict[str, dict[str, tuple[str, ...]]] = {
    "process": {"equipment": ("at",), "instruments": ("at",)},
    "instrumentation": {"equipment": ("at",), "instruments": ("at",)},
    "molecule": {
        "atoms": ("from", "angle", "length", "at"),
        "rings": ("center", "start", "clockwise"),
    },
}

# Después de qué clave van las que faltan, como en los ejemplos de dibu (y en la CLI).
_ANCLAS: dict[str, tuple[str, ...]] = {
    "equipment": ("kind", "tag", "id"),
    "instruments": ("tag", "id"),
    "atoms": ("from", "el", "label", "id"),
    "rings": ("size", "ids"),
}


def _poner(elemento: dict, valores: dict, anclas: tuple[str, ...]) -> None:
    """Reemplaza las claves que ya están y agrega las demás después de la primera ancla."""
    faltan = {}
    for clave, valor in valores.items():
        if clave in elemento:
            elemento[clave] = valor
        else:
            faltan[clave] = valor
    if not faltan:
        return
    ancla = next((c for c in anclas if c in elemento), None)
    items = list(elemento.items())
    k = [c for c, _ in items].index(ancla) + 1 if ancla else len(items)
    items[k:k] = faltan.items()
    elemento.clear()
    elemento.update(items)


def _poner_at(elemento: dict, at: Any) -> None:
    """Deja `at` después de `kind` (o de `tag`, o del id), como en los ejemplos de dibu."""
    _poner(elemento, {"at": at}, ("kind", "tag", "id"))


class Proceso(Bloque):
    """Un diagrama de proceso (P&ID) que se arma equipo por equipo.

    Las posiciones (`at`) son opcionales: lo que no las tiene se ubica solo al dibujar, y
    `autolayout()` las escribe en el bloque para verlas (`yaml()`) y retocarlas.
    """

    def _lista(self, campo: str) -> list:
        return self.campos.setdefault(campo, [])

    def equipo(self, id: str, kind: str, at=None, **campos: Any) -> Ref:
        """Agrega un equipo (`kind`: `tank`, `pump`, `control_valve`…) y devuelve su referencia.

        Sin `at`, la posición es automática.
        """
        datos = {"id": id, "kind": kind}
        if at is not None:
            datos["at"] = _punto(at)
        self._lista("equipment").append({**datos, **item(**campos)})
        return Ref(id)

    def instrumento(
        self, tag: str, at=None, location: str = "field", **campos: Any
    ) -> Ref:
        """Agrega un instrumento (`"LIC 101"`; `location`: `field`, `dcs`, `plc`…).

        Sin `at`, la posición es automática.
        """
        datos = {"tag": tag}
        if at is not None:
            datos["at"] = _punto(at)
        datos.update(item(**campos))
        if location != "field":
            datos["location"] = location
        self._lista("instruments").append(datos)
        return Ref(campos.get("id", tag))

    def linea(self, desde, hacia, kind: str | None = None, **campos: Any) -> Proceso:
        """Agrega una línea entre dos puertos, equipos o puntos `(x, y)`.

        `kind`: `process` (por omisión), `minor`, `utility`, `electric`, `pneumatic`, `data`,
        `software`, `capillary` o `signal`. `via` son los puntos intermedios.
        """
        datos = {"from": _punto(desde), "to": _punto(hacia)}
        if kind is not None:
            datos["kind"] = kind
        if "via" in campos:
            campos["via"] = [_punto(p) for p in campos["via"]]
        datos.update(item(**campos))
        self._lista("lines").append(datos)
        return self

    def area(self, label: str, desde=None, hasta=None, *, miembros=None) -> Proceso:
        """Agrega un área o límite de batería: entre dos esquinas (`desde`, `hasta`) o la que
        envuelve a sus `miembros` (referencias o ids de equipos e instrumentos), que la
        disposición automática acomoda juntos.
        """
        if miembros is not None:
            if desde is not None or hasta is not None:
                raise ValueError("area: desde y hasta, o miembros (no los dos)")
            datos = {"label": label, "members": [str(m) for m in miembros]}
        elif desde is None or hasta is None:
            raise ValueError("area: faltan desde y hasta (o miembros)")
        else:
            datos = {"label": label, "from": _punto(desde), "to": _punto(hasta)}
        self._lista("areas").append(datos)
        return self

    def corrientes(
        self, columns: list, rows: list, title: str | None = None
    ) -> Proceso:
        """La tabla de corrientes de abajo."""
        tabla: dict[str, Any] = {
            "columns": list(columns),
            "rows": [list(r) for r in rows],
        }
        if title is not None:
            tabla = {"title": title, **tabla}
        self.campos["streamTable"] = tabla
        return self


# --------------------------------------------------------------------------- catálogo


def _anotacion(tipo_campo: str) -> str:
    return {
        "número": "float",
        "texto": "str",
        "sí/no": "bool",
        "lista": "list",
        "objeto": "dict",
    }.get(tipo_campo.split(" ")[0], "Any")


def _fabrica(tipo: str):
    t = esquema()["tipos"][tipo]
    clase = Proceso if tipo == "process" else Bloque
    nombres = [c for c in t["campos"] if "[" not in c and "." not in c]
    nombres += [c for c in esquema()["comunes"] if c not in nombres]
    parametros = [
        inspect.Parameter(
            argumento_python(c), inspect.Parameter.KEYWORD_ONLY, default=None
        )
        for c in nombres
    ]
    parametros.append(inspect.Parameter("campos", inspect.Parameter.VAR_KEYWORD))

    def fabrica(**campos: Any) -> Bloque:
        return clase(tipo, campos)

    fabrica.__name__ = fabrica.__qualname__ = tipo
    fabrica.__signature__ = inspect.Signature(
        parametros, return_annotation=clase.__name__
    )
    lineas = [f"{t['nombre']}: {t['para']}", ""]
    for c in nombres:
        datos = t["campos"].get(c)
        descripcion = datos["descripcion"] if datos else esquema()["comunes"][c]
        if datos and datos["valores"]:
            descripcion += f" Valores: {', '.join(datos['valores'])}."
        lineas.append(
            f"{argumento_python(c)} ({_anotacion(datos['tipo']) if datos else 'Any'}): {descripcion}"
        )
    if t.get("variantes"):
        lineas += ["", "Variantes (variant):"]
        lineas += [f"  {v}: {d}" for v, d in t["variantes"].items()]
    fabrica.__doc__ = "\n".join(lineas)
    return fabrica


class Catalogo:
    """Los tipos de dibu como funciones: `dg.stack(values=[1, 2])`, `dg.process(...)`.

    `dg.tipo("nombre", ...)` crea un bloque de un tipo que el esquema no conoce (sin avisos).
    """

    def __getattr__(self, tipo: str):
        if tipo.startswith("_"):
            raise AttributeError(tipo)
        if tipo not in esquema()["tipos"]:
            raise AttributeError(
                f"dibu no tiene el tipo {tipo!r}{_parecidos(tipo, esquema()['tipos'])}"
            )
        fabrica = _fabrica(tipo)
        setattr(self, tipo, fabrica)
        return fabrica

    def __dir__(self):
        return sorted(esquema()["tipos"]) + ["tipo"]

    def tipo(self, nombre: str, **campos: Any) -> Bloque:
        validar = nombre in esquema()["tipos"]
        return (Proceso if nombre == "process" else Bloque)(
            nombre, campos, validar=validar
        )

    def __repr__(self) -> str:
        return f"<dibu: {len(esquema()['tipos'])} tipos de diagrama>"


dg = Catalogo()
