# dibu-jupyter

Integración de [dibu](https://github.com/INGCOM-UNRN/dibu) con Jupyter: los diagramas educativos
de dibu (estructuras de datos, control de procesos, química, sistemas digitales, señales,
láminas de proceso industrial…) se dibujan en el notebook a partir del mismo YAML de los apuntes
y de los bancos de alucarD.

- La magia `%%dibu`: la celda es un bloque YAML y la salida, el diagrama.
- Una API declarativa: `dg.stack(values=[3, 7, 1], show_addresses=True)`, con los campos de
  cada tipo como argumentos, autocompletado, avisos de campos mal escritos y un constructor de
  diagramas de proceso con referencias a los puertos.
- `dibujar(...)`, para dibujar un diccionario, YAML o un archivo.
- `markdown(...)`: un texto Markdown con bloques ```` ```dibu ```` dibujados, como en los apuntes.
- Guardar como SVG, PNG o PDF; las láminas de página completa salen con el tamaño de la hoja.

El notebook [`ejemplos/introduccion.ipynb`](ejemplos/introduccion.ipynb) muestra todo con las
salidas ya dibujadas.

## Instalación

dibu-jupyter usa la CLI de dibu (en modo lote, `dibu batch`). Con el extra `motor` se instala
también dibu, como wheel, en el mismo entorno:

```sh
pip install 'dibu-jupyter[motor] @ git+https://github.com/INGCOM-UNRN/dibu-jupyter'
```

Hace falta Rust para compilar dibu. Si dibu ya está instalado (`cargo install --path
crates/dibu-cli --locked`, ver el README de dibu), alcanza con
`pip install 'dibu-jupyter @ git+https://github.com/INGCOM-UNRN/dibu-jupyter'`.

### Google Colab

En una celda (Colab ya trae Rust, así que compila dibu; tarda unos minutos la primera vez):

```python
%pip install -q 'dibu-jupyter[motor] @ git+https://github.com/INGCOM-UNRN/dibu-jupyter'
%load_ext dibu_jupyter
```

Funciona con el IPython 7.34 que trae Colab: no lo actualiza, así que no hace falta reiniciar
el entorno de ejecución.

El binario se busca en este orden: la variable `DIBU_BIN`, el del entorno de Python (junto al
intérprete, donde lo deja el wheel) y el primero del `PATH`. También se puede fijar desde el
notebook con `dibu_jupyter.usar_binario("/ruta/a/dibu")`.

Para guardar en PNG o PDF hace falta `cairosvg` (extra `export`) o `rsvg-convert`.

## Uso

### Magia `%%dibu`

```python
%load_ext dibu_jupyter
```

```yaml
%%dibu --color
type: stack
title: Pila después de tres push
values: [3, 7, 1]
capacity: 5
```

Varios bloques van separados por `---` (o en una lista) y se muestran uno debajo del otro.

| Opción | |
| --- | --- |
| `-c`, `--color` | Paleta de color (por omisión, la de tinta, para imprimir). |
| `-t`, `--theme` | Preset de theme: `ink`, `color`, `high-contrast` o `dark`. |
| `-w`, `--width` | Ancho en píxeles para mostrarlo (no cambia el SVG que se guarda). |
| `-o`, `--save RUTA` | Guarda el diagrama: `.svg`, `.png` o `.pdf` (varios: `ruta_1.svg`, `ruta_2.svg`…). |
| `-n`, `--name VARIABLE` | Guarda el `Diagrama` en una variable del notebook. |
| `-q`, `--quiet` | No lo muestra (para usar con `--save` o `--name`). |
| `-l`, `--layout` | Escribe en la celda las posiciones que faltan en un `process`, `instrumentation` o `molecule` (ver [Disposición automática](#disposición-automática)). |

`%dibu planta.yaml` dibuja un archivo, y `%dibu bloque` una variable con un diccionario o una
lista de bloques. `%dibu_tipos` lista los tipos que tiene el binario. Los errores de dibu se
muestran como un mensaje, sin traceback.

### Desde Python

```python
import dibu_jupyter as dibu

inserciones = [10, 20, 30, 40, 50, 25]
dibu.dibujar({"type": "tree", "variant": "avl", "insert": inserciones}, color=True)
```

`dibujar(fuente, color=False, theme=None, ancho=None)` acepta un diccionario, una lista de
bloques, un texto YAML/JSON o la ruta a un archivo, y devuelve un `Diagrama` (o `Diagramas`, si
hay más de uno), que Jupyter muestra solo. `Diagrama.svg` tiene el SVG y `Diagrama.save(ruta)`
lo guarda. `render` es un alias de `dibujar`. Si dibu no puede dibujar un bloque, lanza
`ErrorDibu` con el mensaje de dibu.

### Diagramas descritos en Python

`dg` tiene una función por cada tipo de dibu, con los campos del tipo como argumentos en
snake_case (`show_addresses` es el campo `showAddresses`; `from_` y `lambda_` son `from` y
`lambda`). El autocompletado y Shift+Tab muestran los campos de cada tipo, qué hacen y los
valores admitidos.

```python
from dibu_jupyter import blanco, dg

pila = dg.stack(values=[3, 7, 1], capacity=5, show_addresses=True, title="Pila")
pila                                              # se muestra dibujado
ejercicio = pila.con(values=[3, 7, blanco(1)])    # copia con cambios; blanco(x) es !blank x
pila + ejercicio                                  # un Grupo: se muestran uno debajo del otro
print(pila.yaml())                                # el bloque en YAML, para un apunte
pila.dibujar(color=True).save("pila.pdf")
```

Un `Bloque` se muestra solo en el notebook; `bloque` es el diccionario que recibe dibu,
`con(...)` devuelve una copia con campos cambiados (`None` quita uno), `+` junta bloques,
`dibujar(color=, theme=, ancho=)` devuelve el `Diagrama` y `yaml()` lo escribe como en los
apuntes (con `!blank`). `item(...)` arma un objeto anidado con nombres en snake_case y
`pagina("A3", title_block={...})`, el campo `page` de una lámina.

dibu ignora sin avisar un campo mal escrito o un valor fuera de la lista, y el diagrama sale
distinto de lo pedido. Acá eso da un `AvisoDibu` (un `warning`):

```text
AvisoDibu: queue: dibu ignora el campo 'valeus' (¿'values'?)
```

Los diagramas de proceso se arman equipo por equipo. Cada equipo o instrumento es una
referencia cuyos atributos son sus puertos:

```python
from dibu_jupyter import pagina

planta = dg.process(title="Tanque con control de nivel", page=pagina("A5"))
tanque = planta.equipo("T-101", "tank", at=(2, 3), level=0.6)
bomba = planta.equipo("P-101", "pump", at=(5, 4.5))
valvula = planta.equipo("LV-101", "control_valve", at=(7.5, 4.05), fail="closed")
lt = planta.instrumento("LT 101", (4, 1.2))
lic = planta.instrumento("LIC 101", (7.5, 1.2), "dcs")

planta.linea(tanque.outlet, bomba.suction)
planta.linea(bomba.discharge, valvula.puerto("in"))      # `in` es palabra reservada
planta.linea(valvula.out, (10, 4.05))
planta.linea(tanque.puerto("e", 0.2), lt, kind="capillary", arrow=False)   # T-101.e@0.2
planta.linea(lt, lic, kind="electric").linea(lic, valvula.actuator, kind="pneumatic")
planta
```

#### Disposición automática

Las posiciones (`at`) son opcionales: lo que no las tiene se ubica solo al dibujar, por capas en
la dirección del flujo, con las cañerías rectas y los instrumentos al lado de lo que miden.
`autolayout()` escribe esas posiciones en el bloque, para verlas con `yaml()` y retocarlas; las
que se dan se respetan y lo demás se acomoda alrededor:

```python
planta = dg.process(title="Sin posiciones")
tanque = planta.equipo("T-101", "tank", level=0.6)
bomba = planta.equipo("P-101", "pump")
planta.linea(tanque.outlet, bomba.suction)
print(planta.autolayout().yaml())     # autolayout(reset=True) recalcula también las dadas
```

En una celda `%%dibu`, `--layout` reescribe la celda con los `at` que faltan (y sin `--layout`),
para seguir desde ahí a mano. Con un texto YAML, `dibu_jupyter.disponer(texto)` devuelve el mismo
texto con los `at` escritos, sin tocar comentarios ni formato. Las tres usan `dibu layout`: con
un binario de dibu anterior, dan un error que pide actualizarlo.

`autolayout()` también anda con `dg.instrumentation(...)` y con `dg.molecule(...)`. En una
molécula, los átomos sin `at` ni `from` se ubican según sus enlaces (cadenas en zigzag,
sustituyentes en el hueco más libre) y los anillos sin `center` al lado de lo que los toca;
`autolayout()` escribe `from` y `angle` (así, al mover un átomo lo siguen los que cuelgan de él)
y el `center` y `start` de los anillos:

```python
m = dg.molecule(
    skeletal=True,
    rings=[{"size": 6, "ids": ["r1", "r2", "r3", "r4", "r5", "r6"], "aromatic": True}],
    atoms=[{"id": "c1"}, {"id": "o1", "el": "O"}, {"id": "o2", "el": "OH"}],
    bonds=[["r1", "c1"], ["c1", "o1", 2], ["c1", "o2"]],
)
print(m.autolayout().yaml())
```

También están `corrientes(columns, rows, title)` y `area(label, desde, hasta)`, o
`area(label, miembros=[tanque, bomba])`: el área envuelve a esos equipos e instrumentos, y la
disposición automática los acomoda juntos, en un bloque propio. Para un tipo
nuevo que el esquema todavía no conoce, `dg.tipo("nombre", ...)` arma el bloque sin avisos.

Los campos salen del esquema de dibu (`docs/manual/agentes/esquema.json`), copiado en el
paquete; `scripts/actualizar_esquema.py` lo actualiza y una prueba avisa cuando hace falta.

### Markdown con bloques de dibu

````python
dibu.markdown('''
Un *heap* binario guarda el árbol en un arreglo:

```dibu
type: tree
variant: heap
values: [90, 70, 80, 30]
showArray: true
```
''')
````

Reconoce ```` ```dibu ````, ```` ```estructura ```` y ```` ```statics ````, como `dibu sync-md`
y el plugin de MyST. Las celdas Markdown de Jupyter no ejecutan código: para un libro o un sitio
hecho con MyST o Jupyter Book, usar [dibu-myst](https://github.com/INGCOM-UNRN/dibu-myst), que
dibuja esos bloques al construir.

### Modo ejercicio y láminas

Todo lo de dibu funciona igual: `!blank X` (o `blank: true`) para los ejercicios con renglones
para completar, y `page:` para las láminas de página completa (A0 a A6, con cajetín). Una lámina
se muestra con 960 píxeles de ancho (`dibu_jupyter.diagrama.ANCHO_LAMINA`) y se guarda con el
tamaño real de la hoja: `lamina.save("pid.pdf")` da un PDF A3 si la lámina es A3. El modo de
página completa está sólo en la CLI de dibu, que es la que usa esta integración.

## Desarrollo

Con dibu clonado al lado (`../dibu`) y compilado (`cargo build -p dibu-cli`):

```sh
uv sync
uv run pytest                      # usa ../dibu/target/debug/dibu si no hay DIBU_BIN
uv run python ejemplos/generar.py  # regenera y ejecuta el notebook de ejemplo
python3 scripts/actualizar_esquema.py  # copia el esquema de ../dibu (tipos y campos de dg)
```

Las pruebas ejecutan el notebook de ejemplo en un kernel de verdad. El CI compila dibu `main` y
corre las pruebas en cada push y todos los lunes.

## Licencia

GPL-3.0-or-later, como dibu.
