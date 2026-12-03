# Changelog

Todos los cambios notables de este proyecto se documentan en este archivo.
Formato basado en [Keep a Changelog](https://keepachangelog.com/es-ES/1.1.0/);
versiones según la política uniforme `<año-release.minor>` (`AAAA-L.M`).

## [Sin publicar]

### Agregado

- `autolayout()` en `molecule`: escribe el `from`/`angle` (o `at`) de los átomos sin posición y el `center`/`start` de los anillos sin centro (necesita la disposición de moléculas de dibu)
- `autolayout()` también en `instrumentation` (es de `Bloque`); `Proceso.area(label, miembros=[...])` para las áreas por miembros de dibu
- disposición automática de los `process`: `at` opcional en `equipo` e `instrumento`, `Proceso.autolayout(reset=False)` escribe las posiciones en el bloque, `disponer(texto)` las escribe en un YAML sin tocar el formato y `%%dibu --layout` reescribe la celda; usan `dibu layout`
- compatibilidad con Google Colab: acepta IPython 7.34 (el que trae Colab fijo) en lugar de
  exigir IPython 8, que al actualizarse rompía el entorno de ejecución
- magia de celda `%%dibu` y de línea `%dibu` (archivo o variable), con `--color`, `--theme`,
  `--width`, `--save`, `--name` y `--quiet`; `%dibu_tipos`
- API de Python: `dibujar` (`render`), `Diagrama` y `Diagramas` con `save` a SVG, PNG o PDF,
  `tipos`, `temas` y `usar_binario`
- `markdown`: texto Markdown con los bloques ```` ```dibu ```` / ```` ```estructura ```` dibujados
- láminas de página completa (`page`) achicadas para la pantalla y guardadas en tamaño real
- API declarativa: `dg.<tipo>(...)` con los campos en snake_case, firmas y documentación desde
  el esquema de dibu, avisos (`AvisoDibu`) de campos y valores que dibu ignora, `Bloque` (`con`,
  `+`, `dibujar`, `yaml`), `blanco`, `item`, `pagina` y el constructor de diagramas de proceso
  (`equipo`, `instrumento`, `linea`, `area`, `corrientes`) con referencias a los puertos
- el YAML se lee como en dibu (YAML 1.2): `yes`, `no`, `on`, `off` y las fechas quedan como texto
- notebook de ejemplo `ejemplos/introduccion.ipynb`, que las pruebas ejecutan en un kernel
