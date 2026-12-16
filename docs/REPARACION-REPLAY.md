# Comprobar el estudio IV

[Casillas interactivas](https://nutmiguelelias-blip.github.io/vida-forge/web/redondeo.html) · [Artículo](REPARACION.md) · [PDF](REPARACION.es.pdf) · [English](#english)

**Empieza por la lectura 14.** La primera propuesta suma 8. Una corrección que llega a 13 puede aumentar el error. La de suma 15 mejora las 240 posibilidades. Pulsa después **18**. Hay 4 010 originales posibles y ningún arreglo entero que cumpla la lectura y proteja a todos. Mover el selector inferior solo elige la verdad con la que se califica. No cambia la respuesta.

Esta es una ampliación posterior a la [versión 0.3.0](https://github.com/nutmiguelelias-blip/vida-forge/releases/tag/v0.3.0). Usa la rama principal con los archivos de este estudio. El paquete de esa versión conserva su contenido original.

## Una prueba en Python

Con Python 3.11 y los requisitos del proyecto instalados, desde su raíz puedes ejecutar lo siguiente.

```python
from vida_forge.windows import WindowSensor
from vida_forge.safe_band import inside_band

seis = WindowSensor(5, 1, 1)
a = inside_band([2, 2, 2, 2], 14, sensor=seis)
assert a.prudent.values.tolist() == [3, 4, 4, 4]
assert a.forced.worst_change == -1 and a.feasible

b = inside_band([4, 4, 4, 4], 18)
assert b.forced.worst_change == 9
assert not b.feasible
assert b.prudent.values.tolist() == [4, 4, 4, 4]
```

- **forced** busca el menor aumento máximo entre las salidas que respetan la suma. A veces el incremento máximo es positivo.
- **feasible** indica que existe al menos una salida compatible que protege a todas las verdades admisibles.
- **prudent** usa esa corrección cuando existe. Cuando es imposible conserva el óptimo de R37 y marca la inconsistencia. Abstenerse de forzar la medición no siempre significa dejar los cuatro valores originales de la propuesta sin tocar.
- **worst_change** usa unidades de suma de cuadrados en cuatro intensidades. Una cifra de −1 garantiza al menos una unidad menos de pérdida. Una cifra de +9 significa que algún original puede sufrir nueve unidades más. No es una probabilidad.

Para una matriz RGB de ocho bits de lados pares, `protect_rgb(rgb, reading)` devuelve el RGB prudente y los diagnósticos. La forma de la lectura es `(alto//2, ancho//2, 3)`. Cada entrada es una suma independiente de la imagen propuesta y corresponde a esas mismas cuatro posiciones en un canal. El rango de la lectura admite −1 y 1 021. No asumas esta garantía si hay recorte del sensor, promedios JPEG, desalineación, compresión adicional o incertidumbre superior a una unidad. Mantén separado el archivo original.

## Qué se cerró antes de medir

| Serie | Reglas | Huellas de salidas | Cifras | Contrastes |
| --- | --- | --- | --- | --- |
| R37 | [7 predicciones](../results/rounding-safe/prediction.md) | [2 080](../results/rounding-safe/lock.json) | [4 160 filas](../results/rounding-safe/cases.csv) | [Resumen](../results/rounding-safe/summary.json) |
| R38 | [6 predicciones](../results/rounding-band/prediction.md) | [1 040](../results/rounding-band/lock.json) | [1 040 filas](../results/rounding-band/cases.csv) | [Resumen](../results/rounding-band/summary.json) |

Estas son comparaciones retrospectivas sobre las dieciséis fotos y cuatro cartas conocidas de G28. Cada registro identifica la salida con una huella de la matriz RGB en orden de fila, con cada canal en un byte. Las decisiones no leen el original al calcular los cuatro números. Los archivos de referencia se volvieron a usar en otro proceso después de fijar las salidas. Los códigos originales de G28 a G35 y el registro de las [86 predicciones anteriores](FORECASTS.md) se conservan aparte.

| Predicción R37 | Resultado observado |
| --- | --- |
| P1 | Los dos desempates dieron el mínimo en 4 843 casos, con 51 938 259 ternas comprobadas. |
| P2 | Cero grupos perjudicados en cada una de las tres opciones protegidas. Cada una cubrió 25 559 040 grupos. |
| P3 | La reducción frente al filtro anterior en Base protegida fue 9,4996 %, por encima del 5 % previsto. |
| P4 | La diferencia relativa absoluta frente a la proyección habitual fue 0,1587 %, por debajo del 1 %. |
| P5 | El redondeo común dejó 23,9019 % de grupos fuera del intervalo. |
| P6 | Quedaron fuera 255 867 con la híbrida, 375 944 con la común y 799 343 con el filtro. |
| P7 | La regla común aumentó 1 110 690 errores de componentes individuales. |

La extrapolación de la cobertura de la híbrida a escalas mayores **falló** y motivó R38. Ese pronóstico informal no se añadió después a R37. La comparación entre lecturas, las cotas y las pérdidas se hace por separado.

| Predicción R38 | Resultado observado |
| --- | --- |
| P1 | Los máximos y la selección prudente coincidieron con los óptimos en 10 623 entradas, con 914 989 005 ternas. |
| P2 | Hubo 9 865 casos factibles. La híbrida anterior omitió seis casos con M = 5 y veintidós con M = 6. El caso con M = 5 era un control conocido. |
| P3 | Ningún grupo perjudicado ni lectura antes compatible perdida. La opción prudente añadió 160 549 coincidencias contando todas las escenas, métodos y semillas. |
| P4 | En las fotos de Base protegida, 18 435 coincidencias adicionales, equivalentes a 1,1721 puntos porcentuales. |
| P5 | El cambio relativo frente a la híbrida fue 0,0196 %. |
| P6 | Cumplir todas las lecturas sin abstenerse aumentó la pérdida de 28 333 grupos frente al inicio. |

Cada fila se contrasta con su redacción previa. Que las trece se cumplieran no constituye una tasa de éxito en imágenes futuras. Las predicciones incluyen controles conocidos y pruebas de propiedades matemáticas. Se comparten los mismos casos entre condiciones. Los 100 000 remuestreos respetan los grupos de referencia y emparejan las mismas fotos. Sus intervalos son descriptivos e individuales.

## Recalcular sin modelos ni fotos

```powershell
python -m review.round_recheck
python -m pytest -q tests/test_safe_rounding.py tests/test_round_demo.py
node --test tests/round.test.js
python -m scripts.round_demo --check
```

El primer comando comprueba los identificadores, las huellas del código y de los pronósticos, todas las filas de los controles anteriores y los conteos de las muestras pequeñas. Recalcula los dos resúmenes desde los CSV y obtiene de nuevo los contrastes principales con otra ruta de sumas. Los enteros coinciden exactamente y para cifras en coma flotante hay una tolerancia absoluta o relativa de una milmillonésima. El registro de huellas se contrasta por estructura. Sin las imágenes no se pueden volver a calcular sus bytes. Ejecutar `python -m scripts.round_figures` reproduce las figuras en una copia del proyecto.

### Demostración matemática

Se usó Lean Core 4.36.0, sin Mathlib. El primer comando exige una instalación de esa versión accesible en la terminal. Como primer argumento se puede pasar la ruta del ejecutable. El segundo comando requiere además los lectores instalados de esa distribución.

```powershell
python formal/verify_rounding.py
python formal/verify_rounding.py --kernels --negative
```

[SafeRound](../formal/SafeRound.lean) contiene el argumento con dos testigos, la simetría y el criterio de existencia. [SafeBand](../formal/SafeBand.lean) da la cota para cada competidor y las dos construcciones. [RoundPlan](../formal/RoundPlan.lean) construye el nivel a partir del tope, trata las mitades y reúne todo en `Vida.SafeRound.allReadings`. El término `best` requiere una cota lograda y, para cada rival, una verdad admisible que no le permita mejorarla. La implementación de Python y las cifras fotográficas se contrastan con pruebas informáticas. No son parte del término de Lean.

[El registro de verificación](../formal/rounding-axioms.txt) contiene los 40 teoremas públicos y sus dependencias. Solo aparecen `propext`, `Classical.choice` y `Quot.sound`. Ninguna salida contiene `sorryAx`. Se comprobaron también los tres módulos compilados por separado con `leanchecker` y el último con `--fresh`.

El lector lean4lean de esta instalación no aceptó de forma directa la cabecera del archivo compilado. Se utilizó la exportación de declaraciones con `leanexport` y la entrada `--import` del lector. Los seis programas aceptaron la exportación válida. En una segunda copia temporal se sustituyó la prueba de `case14` por la de `case18` sin cambiar el enunciado. leanchecker, leanchecker-paranoid, con-leche y con-ron emitieron rechazos identificables. lean4lean y nanoda terminaron con errores internos en ese control. Ninguno aceptó la copia cambiada. Esta prueba no evalúa la solidez general de esos programas.

## Repetir desde propuestas ya conservadas

Se necesitan las salidas nativas y las referencias del [ensayo de ventanas](WINDOW-REPLAY.md) con sus mismas huellas. La secuencia de ejemplo usa una carpeta de trabajo hermana del repositorio, un solo hilo numérico y salidas nuevas. Solo quienes disponen de ese material pueden reproducir la revisión de los bytes originales. Para un lote nuevo hay que registrar sus propios compromisos sin reemplazar los del ensayo publicado.

```powershell
$env:OPENBLAS_NUM_THREADS = "1"
$env:OMP_NUM_THREADS = "1"
$env:MKL_NUM_THREADS = "1"
$env:NUMEXPR_NUM_THREADS = "1"
$lab = "../vida-forge-lab"
python -m scripts.rounding_decisions --inbox "$lab/windows-G28/inbox" --recon "$lab/window-recon" --out "$lab/r37-nuevo"
python -m review.safe_scores --exam "$lab/windows-G28" --recon "$lab/window-recon" --outputs "$lab/r37-nuevo" --out "$lab/r37-notas"
python -m scripts.band_decisions --inbox "$lab/windows-G28/inbox" --recon "$lab/window-recon" --out "$lab/r38-nuevo"
python -m review.band_scores --exam "$lab/windows-G28" --recon "$lab/window-recon" --prior "$lab/r37-nuevo" --outputs "$lab/r38-nuevo" --out "$lab/r38-notas"
```

En el equipo utilizado, las medianas por matriz RGB de 256 × 256 fueron 25,86 ms para [R37 común](../results/rounding-safe/times.json) y 40,65 ms para calcular [las dos salidas de R38](../results/rounding-band/times.json). Se registraron 520 llamadas por medición de tiempo. Las propuestas se leyeron antes de iniciar cada cronómetro. No se incluyeron la escritura de archivos, el coste del sensor, el tiempo de generación original ni la calificación.

## English

[Study IV](REPARACION.en.md) · [English PDF](REPARACION.en.pdf) · [Interactive demonstration](https://nutmiguelelias-blip.github.io/vida-forge/web/redondeo.html?lang=en)

These are retrospective extensions using known images and previously frozen proposals. The first Python example tests both a guaranteed improvement and an impossibility. `inside_band` reports the minimum worst change under agreement, an existence flag and the cautious output. It requires four integers per sum. `protect_rgb` handles an even-sized RGB8 array with independent, spatially aligned sums shaped `(height//2,width//2,3)`. Readings can extend one unit beyond either endpoint. Exposure clipping, different error bounds or inaccurate registration can invalidate the guarantee. Individual components and visual appearance are outside the guarantee.

The first command block under “Recalcular” recomputes the published contrasts without model weights or reference images. It checks the original controls, reproduces small-domain searches and uses a separate arithmetic route for the main contrasts. Checking the actual saved RGB bytes requires the original inputs. The final command block above expects those private evaluation directories to be available with their recorded hashes. For a new experiment, commit new inputs and predictions separately.

The Lean verifier compiles three files in a fresh temporary directory and audits all 40 public theorems. With `--kernels --negative` it also exports the declarations for the six bundled proof checkers. The official compiler and all six readers accepted the genuine proofs. Four readers explicitly rejected a mismatched proof. Two readers reported internal errors on that negative control. See the [complete log](../formal/rounding-axioms.txt). No external scientific peer review is implied.

R37 recorded 7 predictions and 2,080 outputs. R38 recorded 6 predictions and 1,040 outputs after an unregistered extrapolation about R37 failed. Both sets contain known controls. All original predictions and the observed values are retained above. Median CPU postprocessing time per 256 × 256 RGB proposal was 25.86 ms for the R37 common shift and 40.65 ms for both R38 outputs together, across 520 calls per timing series. These figures exclude sensor acquisition, original inference, file output and scoring.
