# Las predicciones que fallaron

[86 predicciones y observaciones](../results/forecasts.csv) · [Comprobar que se conserva el texto](../review/forecasts.py) · [English](#english)

Antes de cada análisis vinculamos un texto a su huella SHA-256. Una huella sirve para reconocer el mismo archivo byte por byte. En esta tabla, cada clave abre la predicción y el número de la última columna abre una tabla principal. El [CSV](../results/forecasts.csv) conserva las frases originales, las observaciones y las huellas completas. Las respuestas se añadieron después.

| Serie | Pregunta / Question | Sí / Yes | Parcial / Partial | No | Total |
| --- | --- | ---: | ---: | ---: | ---: |
| [G28](../results/windows/prediction.md) | Generación y consulta / Generation and queries | 5 | 1 | 1 | [7](../results/windows/tables/summary.json) |
| [G29](../results/windows/prediction-G29.md) | Riesgo máximo / Worst-case risk | 6 | 0 | 0 | [6](../results/windows/finite-checks.json) |
| [G30](../results/windows/prediction-G30.md) | Redondeo de guías / Guidance rounding | 5 | 0 | 0 | [5](../results/windows/map-probe.json) |
| [G31](../results/windows/small/prediction.md) | Nueve bits / Nine bits | 7 | 0 | 0 | [7](../results/windows/small/summary.json) |
| [G32](../results/windows/rates/prediction.md) | De nueve a uno / Nine bits down to one | 6 | 0 | 1 | [7](../results/windows/rates/summary.json) |
| [G32R](../results/windows/transfer/prediction.md) | Otros veinte objetos / Twenty other objects | 5 | 0 | 0 | [5](../results/windows/transfer/summary.json) |
| [G33](../results/sequence/prediction.md) | Preguntas sucesivas / Sequential queries | 8 | 0 | 1 | [9](../results/sequence/summary.json) |
| [G33C](../results/sequence/rounding/prediction.md) | Guardar enteros / Saving integers | 5 | 0 | 0 | [5](../results/sequence/rounding/summary.json) |
| [G34](../results/wave/prediction.md) | Dos rondas / Two passes | 9 | 0 | 1 | [10](../results/wave/summary.json) |
| [G33A](../results/sequence/alert/prediction.md) | Mapa de alerta / Warning map | 6 | 0 | 0 | [6](../results/sequence/alert/summary.json) |
| [P35](../results/digital/pilot/prediction.md) | Receta inicial / Initial recipe | 3 | 0 | 1 | [4](../results/digital/pilot/pilot.json) |
| [G35](../results/digital/prediction.md) | Código digital / Digital coding | 9 | 0 | 0 | [9](../results/digital/summary.json) |
| [T36](../results/windows/text/diagnostic-prediction.md) | Revisión del lector / Reader recheck | 6 | 0 | 0 | [6](../results/windows/text/diagnostic.json) |

**Las filas no son réplicas independientes.** Algunas eran controles cuyo resultado ya conocíamos. Varias usan las mismas fotos y otras son pronósticos sobre un intervalo o una propiedad del programa. G33 y G32R emplean objetos diferentes. P35 es un piloto de desarrollo. T36 estudia retrospectivamente los mismos dibujos de la lectura original. Las 80 fotos se comparten entre G34, G33A y G35. Por ello sumar aciertos no estima la probabilidad de que V.I.D.A. funcione en otra escena.

## Cinco pronósticos refutados

- **G28, P5.** El pronóstico ponía un techo de menos del 10 % a elegir por número de posibilidades frente al azar. En 16 fotos con Base protegida observamos un 16,15 %. El intervalo de 9,38 a 24,00 % incluye el 10 %. La predicción era sobre el valor observado. [Comparación por pares](../results/windows/tables/paired.csv).
- **G32, P2.** Para el campo independiente por bloque esperábamos el primer cruce puntual del 20 % entre seis y ocho bits. Llegó a cinco. El límite simultáneo lo cruzó con seis. Los paquetes por grupos siguen otra curva. [Barrido](RATE-RESULTS.md).
- **G33, P6.** En veinte imágenes esperábamos ganar un 10 % al mejor de tres métodos anteriores de igual gasto. Las preguntas adaptativas con pares opuestos tuvieron un 0,45 % más de error. Sí mejoraron al interrogar de forma adaptativa frente a su propio plan fijo. [Controles](SEQUENCE-RESULTS.md).
- **G34, P3.** Pensamos que el extremo inferior del intervalo del 95 % caería por debajo del 20 %. En el cálculo registrado quedó en 20,45 %. La [agrupación posterior por autor](SENSITIVITY.md) dio 19,994 %. Ese cálculo no cambia el pronóstico ya resuelto.
- **P35, P3.** En cuatro fotos conocidas el primer código digital prometía al menos un 20 % frente al control de bordes. Solo obtuvo 13,63 %. La alternativa se eligió en desarrollo. La [nueva prueba](DIGITAL-TEST.md) conservó también aquella receta.

## Una frase ambigua

G28, P4 esperaba que imponer las sumas mejorara al menos el 90 % de los casos fotográficos. No fijó si contaban todos los controles. La proyección mejoró los 256 casos de las ocho ramas generativas. Al incluir los cinco controles adicionales mejoró 368 de 416, un 88,46 %. Hubo 32 empates y 16 aumentos del error. Mostramos ambos denominadores. Las dos semillas de una escena comparten referencia.

## Cómo auditar

En la raíz del repositorio ejecuta `python -m review.forecasts`. Esta comprobación usa la biblioteca estándar. Lee los trece archivos de predicciones, calcula su huella, coteja palabra por palabra las 86 entradas y comprueba que cada clave aparece una vez. Para G28, G29 y G30 las huellas figuran también en los documentos de [generación](WINDOW-PROTOCOL.md), [peor caso](ROBUST.md) y [redondeo](ROUNDING.md) anteriores al cierre. Las copias íntegras de esos tres textos se incorporaron al índice después del examen.

La integridad de un archivo y la verdad de una conclusión se comprueban por caminos distintos. Para recalcular los contrastes desde las filas utiliza `python -m review.check_tables --part all` en el entorno del proyecto y [revisa el uso del emisor](PISTAS.md). El código de integridad no fecha por sí solo un trabajo, ni sustituye la réplica de un equipo independiente.

## English

Each study identifier links to the fixed Spanish wording. The last column links to a main result table. The [CSV](../results/forecasts.csv) records 86 forecasts across 13 series, including exact wording, file hashes, observations and verdicts. There are 80 matches, one underdefined case and five misses. **These counts cannot measure generalisation.** Some entries were known checks. Several series share images. P35 used four development examples and T36 is a retrospective reader investigation. G34, G33A and G35 share 80 photographs.

The misses were the magnitude of volume-based querying against random choice, the first successful field width, the hoped-for gain of sequential opposite candidates against groups, the registered lower uncertainty endpoint for two passes, and the initial pilot recipe. For the ambiguous projection prediction, all 256 generative cases improved. Including five additional controls gives 368 improvements out of 416, below the stated 90% threshold.

Run `python -m review.forecasts` to check completeness, hashes and wording. For the first three series the full prediction files were released after grading, matching the hashes in the earlier protocol documents. Integrity checks alone do not establish chronology or validate scientific conclusions. Run `python -m review.check_tables --part all` to recompute the supported numerical contrasts separately.
