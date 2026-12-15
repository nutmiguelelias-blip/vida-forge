# Láminas y controles de ambigüedad / Charts and ambiguity controls

## Español

Una semilla es como la receta de una lámina. La misma receta reproduce la imagen
en el mismo entorno. Las semillas siguientes son públicas y solo sirven para practicar.

```python
from vida_forge.patterns import make_chart, ambiguous_pair

rgb, key = make_chart(7, 256)
a, b, y = ambiguous_pair(23, 128)
```

Ambas funciones aceptan un entero no negativo como semilla y un lado múltiplo de 32
entre 128 y 1024. Devuelven imágenes RGB de forma (alto, ancho, 3), float32
en [0, 1]. El lado predeterminado es 256 para la carta y 128 para el par.

### Clave privada, versión 1

Las cajas [x0, y0, x1, y1] parten de la esquina superior izquierda y excluyen
los extremos derecho e inferior. El recorte es `rgb[y0:y1, x0:x1]`.

| Región | Contenido y clave JSON |
| --- | --- |
| Cuadrante superior izquierdo | `binary.box`, `binary.n` = 16 y `binary.bits`, 16 filas de izquierda a derecha, 1 negro y 0 blanco. Sin líneas divisorias. |
| Cuadrante superior derecho | Estrella radial con `star_pairs` pares de sectores negros y blancos. |
| Tercera franja horizontal de un cuarto de altura | Espiral, borde inclinado con pendiente horizontal `edge_slope` por fila, microtextura y cuatro figuras `shapes` con tipo, RGB de 8 bits y caja. |
| Franja inferior | Código de seis caracteres en `text.value` con `text.box`, seguido de dos rejillas con `cycles_per_tile` ciclos horizontales por cuadro. |

Esta versión usa PCG64 de NumPy y la fuente integrada de Pillow. Para repetir
una comparación, fijar entorno y versiones, guardar además la huella de los píxeles
y la referencia privada. El centro de la estrella supera la resolución de la
cuadrícula. Para evaluar reproducción literal se compara con el ráster original,
sin atribuir al restaurador los defectos del muestreo inicial.

### Procedimiento de examen

1. Congelar el modelo, los criterios y la degradación antes de crear el examen.
   Reservar semillas nuevas fuera del repositorio. PCG64 es reproducible y no es
   un generador criptográfico. No hay garantía de imposibilidad de memorización.
2. Un proceso privado crea y degrada la referencia. Entregar al reconstructor
   solo la observación con identificador opaco, sin clave, semilla, archivo
   original ni ruta reveladora. La función por sí sola no aísla procesos.
3. Fijar la salida y su mapa de incertidumbre antes de abrir la clave al
   calificador. Contar aciertos y errores junto con abstenciones y cobertura.
   No usar resultados finales para elegir candidatos ni ajustar el modelo.

### Control negativo exacto

Sea M el promedio por canales en bloques disjuntos de 2 × 2, U la repetición
de cada píxel en un bloque y y una observación con componentes en {1,…,7}/8.
Por bloque y canal, d contiene dos valores +1/8 y dos −1/8 en posiciones aleatorias.
Así a = Uy + d, b = Uy − d, Md = 0 y Ma = Mb = y. Los octavos y sus sumas
se representan exactamente en float32. Evitar JPEG, cuantización de 8 bits o
interpolación antes de la medición.

Con la misma observación y alternativas equiprobables, para cualquier predicción z
basada solo en y, el riesgo cuadrático medio por componente satisface

```text
(MSE(z,a) + MSE(z,b)) / 2 = MSE(z,Uy) + 1/64 ≥ 1/64.
```

La igualdad se obtiene al devolver Uy. Una moneda justa oculta que elige entre a y b
no puede predecirse con más del 50 % de acierto esperado a partir de y. Calificar
la misma predicción contra ambos originales. Informar por separado consistencia
con la medición, error medio e incertidumbre. Una coincidencia por suerte no
prueba recuperación. El límite solo se aplica a este control.

## English

Use the public development examples above. Both functions take a nonnegative integer
seed and a side divisible by 32 from 128 through 1024. RGB arrays are HWC float32
in [0, 1]. Default sides are 256 for charts and 128 for pairs. Pin the environment
including NumPy (PCG64) and Pillow (built-in font). Store reference hashes privately.

Version 1 JSON boxes use top-left coordinates and exclude right and bottom edges.
The upper left contains a 16 × 16 grid without separators. Read `binary.bits`
as rows from top to bottom, left to right, 1 black and 0 white. `binary.box` and
`binary.n` define the area and grid size. The upper right star has `star_pairs`
black and white sector pairs. Its center is undersampled, so compare with the
original raster. The third quarter-height band contains a spiral, a slanted edge
(`edge_slope` horizontal pixels per row), microtexture and four `shapes` with type,
8-bit RGB and box. The last band contains `text.value` in `text.box` and two
gratings with `cycles_per_tile` horizontal cycles.

Freeze the model, degradation and scoring rules before creating fresh private exam
seeds outside the repository. PCG64 provides reproducibility without cryptographic
secrecy or a memorization guarantee. Use a separate process to supply only degraded
pixels and opaque identifiers to the reconstructor. This module provides no process
isolation. Freeze predictions and confidence maps before the grader sees the private
key. Report errors, correct answers, abstentions and coverage. Keep final scores
out of tuning and candidate selection.

For the negative control, repeat each observation pixel into a 2 × 2 block (U).
Each channel of y is an integer from 1 through 7 divided by 8. Add or subtract
a perturbation with two +1/8 and two −1/8 entries per block per channel. Both
originals average exactly to y in float32. Avoid quantization, resampling and JPEG.
Score the same prediction against both equally likely originals. The identity
above follows by canceling cross terms and gives minimum expected per-component
MSE 1/64 at Uy. An independent fair choice between the two is unpredictable from
y beyond 50% expected accuracy. Report measurement consistency, uncertainty and
error separately. A lucky guess does not demonstrate recovery. This bound applies
only to this control.

## Pruebas / Tests

```powershell
python -B -m unittest discover -s tests -p test_patterns.py -v
```
