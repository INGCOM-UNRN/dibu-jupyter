# dibu-jupyter

Integración de [dibu](https://github.com/INGCOM-UNRN/dibu) con Jupyter: los diagramas educativos
de dibu (estructuras de datos, control de procesos, química, sistemas digitales, señales,
láminas de proceso industrial…) se dibujan en el notebook a partir del mismo YAML de los apuntes
y de los bancos de alucarD.

- La magia `%%dibu`: la celda es un bloque YAML y la salida, el diagrama.
- Una API de Python (`dibujar`) para armar diagramas con datos calculados.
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
```

Las pruebas ejecutan el notebook de ejemplo en un kernel de verdad. El CI compila dibu `main` y
corre las pruebas en cada push y todos los lunes.

## Licencia

GPL-3.0-or-later, como dibu.
