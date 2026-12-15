# Pruebas de conteo y medición en Lean

[Teorema base](../MeasuredBlock.lean) · [Descripción del modelo](../../docs/MEDICIONES.md) · [Auditoría](axioms.txt) · [Huellas SHA-256](verified.json)

Esta colección conecta el conteo de bloques posibles con las lecturas que los distinguen. Se verificó con Lean 4.36.0 y su biblioteca estándar. El archivo [Audit.lean](Audit.lean) consulta los axiomas de cada resultado adicional. El informe de la prueba base se conserva [por separado](../audit.txt).

[Guía con ejemplos](GUIA.md) · [Índice de 161 declaraciones](INDICE.md) · [Ejemplos en Lean](Ejemplos.lean) · [Resultados](ejemplos.txt)

## Dos mediciones con ruido

En [Ley](Ley.lean), cada valor de la primera lectura puede representar varios originales. Agrupa todas las lecturas que un mismo error puede confundir y cuenta esos originales. El grupo más grande, multiplicado por el número de errores posibles en la segunda lectura, determina cuántos niveles necesita esta última si se permite una función cualquiera. [Sintesis](Sintesis.lean) y [Ficha](Ficha.lean) llevan el resultado a bloques e inversiones concretas.

Para cuatro intensidades de ocho bits y un error de hasta una unidad en ambas lecturas, hacen falta y bastan **100 662 528 niveles** en el segundo campo cuando la segunda función se elige libremente. La construcción lineal verificada usa más niveles y cabe en los mismos 27 bits.

Los archivos de esta edición se verificaron después de normalizar los espacios finales y sustituir un módulo de enlace externo por la dependencia pública directa en la síntesis. Las pruebas del formato de archivo cubren las identidades algebraicas indicadas. La implementación completa en Python y en JavaScript se comprueba por separado.

## Qué demuestra

* [Indice](Indice.lean), [Sumas](Sumas.lean), [Costes](Costes.lean), [Picos](Picos.lean) y [Canales](Canales.lean) cuentan bloques compatibles. Por ejemplo, si conocemos la suma 2 para cada uno de 64 bloques binarios, un índice conjunto de longitud fija necesita 166 bits, frente a los 192 al redondear por separado. La medición inicial ya está disponible.
* [Pesos](Pesos.lean), [Banda](Banda.lean), [Limite](Limite.lean) y [Optimo](Optimo.lean) tratan dos lecturas de cuatro intensidades enteras. Si cada intensidad va de 0 a 255, la suma es exacta y la segunda lectura tiene error entero de magnitud máxima e, el mínimo peso máximo es 49 280 × (2e + 1). La conclusión requiere pesos enteros no negativos y ausencia de saturación.
* [Rectangulo](Rectangulo.lean), [Det](Det.lean) y [Excepcion](Excepcion.lean) estudian la familia de máximos 4n + 1 para n ≥ 1 sin ruido. [Rescate](Rescate.lean) incluye una colisión, un control de coste y una construcción suficiente para dos lecturas con error. Esa construcción carece de garantía de optimalidad.
* [Consultas](Consultas.lean) estudia el caso binario con una suma ya conocida. Dentro del modelo de consultas de subconjuntos, bastan tres lecturas adicionales en el peor caso. El mínimo promedio uniforme es 28/16 = 1,75.

* [Anchura](Anchura.lean) y [Niveles](Niveles.lean) miden el espacio de cada lectura cuando se guarda por separado en campos de longitud fija. Para cuatro píxeles de ocho bits, el formato óptimo entre estos formatos usa 34 bits sin ruido, 36 con error entero de hasta una unidad solo en la segunda lectura y 37 con ese error en ambas. El coste es del formato definido en el código, sin cabeceras.
* [Inversor](Inversor.lean) construye y verifica un decodificador para la familia aritmética indicada. Incluye la recuperación con perturbaciones enteras de hasta una unidad en ambas lecturas.

Estos son resultados de modelos discretos. La representación directa de las dos lecturas de ocho bits por píxel, en la construcción sin ruido, ocupa 10 + 24 = 34 bits frente a los 32 de entrada. Distinguir los originales y ahorrar espacio son objetivos distintos. La prueba no caracteriza la óptica de una cámara física.

## Cómo repetir la comprobación

Desde la raíz del repositorio ejecuta `python formal/conexiones/verify.py` con Lean 4.36.0 en el PATH. También puedes pasar la ruta del ejecutable de Lean como primer argumento. El programa revisa las huellas de las fuentes, compila los módulos uno por uno en una carpeta temporal y coteja el informe de axiomas. Los archivos compilados no se distribuyen.

## English

The [window criterion](Ley.lean) gives the exact number of second-reading levels required for an unrestricted integer encoding. The 8-bit example with one unit of error in both readings needs 100,662,528 levels. An explicit linear construction uses more levels within the same 27-bit field. See the [declaration index](INDICE.md) and [examples](Ejemplos.lean).

This directory contains finite counting, coding and measurement proofs using Lean 4.36.0 and its standard library. With four 8-bit samples, a known exact sum, integer noise bounded by e on the second measurement, nonnegative integer weights and no clipping, the minimum largest weight is 49,280 × (2e + 1). The direct two-reading representation without noise takes 34 bits for a 32-bit input. These are mathematical results for the stated model. Physical validation is separate.

For separate fixed-width readings, the optimal format in this model requires 34 bits without noise, 36 with a one-unit integer error bound on the second reading, or 37 with that bound on both. The decoder in [Inversor](Inversor.lean) also covers two noisy readings using the specified coefficients.

Run `python formal/conexiones/verify.py` from the repository root. The script checks source hashes, compiles serially in a temporary folder and compares the printed axioms against [the recorded output](axioms.txt). The companion mathematical description is [available in English](../../docs/MEASUREMENTS.md).
