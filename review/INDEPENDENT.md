# Revisión independiente del examen 1 · Independent review of exam 1

## Español

**Conclusión.** En diez fotos GB82, entrenar la pequeña red residual con la penalización de protección redujo el daño en las diez, aunque también redujo las reparaciones en nueve. La ventaja media de la corrección local sobre el método clásico sigue siendo incierta. Este ensayo de restauración no permite concluir nada sobre FLUX ni sobre generación desde texto.

Revisión por otro agente de la misma sesión, sin arbitraje humano externo. No cambié parámetros ni elegí modelos. Revisé el [protocolo](../docs/PROTOCOL.md) y el código congelado en `8795184`. La única adición en `8dad009` fue el cierre de predicciones. El historial local documenta ese orden, sin certificar por sí solo cuándo se consultó la clave.

### Resultados pareados en GB82

Diferencia del primer método menos el segundo. MAE expresa el error absoluto medio de RGB entre 0 y 1. Las tasas están en puntos porcentuales (pp). Daño cuenta la fracción de todos los píxeles cuyo error pasa de ≤ 0,025 en E a > 0,05 en el candidato. Reparación invierte esos cortes. Ambos usan E como referencia de partida, incluso al comparar las redes D y D0.

| Contraste | Diferencia | Intervalo descriptivo del 95 % | Escenas con diferencia negativa |
|---|---:|---:|---:|
| C local − E clásico, MAE (primario) | −0,000541 | [−0,001559, +0,000578] | 7/10 |
| D protegida − D0 simple, daño (primario) | −0,2381 pp | [−0,3589, −0,1271] | 10/10 |
| D − D0, MAE | −0,002382 | [−0,002877, −0,001928] | 10/10 |
| D − D0, reparaciones | −0,4659 pp | [−0,7162, −0,2300] | 9/10 |
| D − D0, riesgo con cobertura del 80 % | +0,0875 pp | [−0,0552, +0,2695] | 6/10 |
| C − B selección global, MAE | +0,000355 | [−0,000582, +0,001306] | 2/10 |

D0 → D cambia el daño de 0,3908 % a 0,1527 %, las reparaciones de 1,1047 % a 0,6388 % y el MAE de 0,018690 a 0,016308. Ambas redes modifican cerca de 79,44 % de los píxeles de E, contando cualquier cambio numérico. El cálculo incluye también los píxeles rechazados. La penalización no gana por descartar casi todo. Cuando se acepta riesgo predicho < 0,5, la cobertura baja de 99,31 % a 98,43 % y el error > 0,1 entre los aceptados baja de 1,74 % a 1,38 %. Al igualar la cobertura al 80 %, la dirección media se invierte y el intervalo incluye cero. No se ha demostrado mejor discriminación del riesgo.

En exposición, C empeora el MAE frente a E en 0,008154 de media. En desenfoque lo reduce en 0,005420. En las 24 cartas, C supera a E en MAE y pierde ante B en todas. Las cartas comparten familia con entrenamiento. Earthrise sigue siendo un solo caso. Estos desgloses son exploratorios y no sirven para volver a elegir parámetros.

### Alcance y controles

- Promedié las ocho diferencias por escena y remuestreé escenas enteras con reemplazo 10 000 veces, semilla 418293. Los cuantiles se interpolan con la biblioteca estándar. No hubo ajuste por comparaciones múltiples. Los diez originales seleccionados, un recorte por original y una única inicialización limitan la generalización. El intervalo omite variabilidad de reentrenamiento. Al quitar una escena por turno, el efecto en daño permanece entre −0,263 y −0,192 pp.
- Ocho pares de gemelos dieron observaciones idénticas. La media del error cuadrático contra ambos originales es 1/64 más el error cuadrático respecto al punto medio. A y B alcanzan el piso de 1/64, sin identificar el original. El rechazo certificado del 100 % procede de una regla física común. El rechazo empírico de D y D0 fue 0 %. En estos pares, por píxel, al menos uno de los originales excede el umbral 0,1 de error frente a cualquier propuesta fija. El modelo aprendido no avisa de esa ambigüedad al umbral usado.
- No observé rutas de respuesta en la predicción. Los datos sintéticos de entrenamiento y calibración tienen semillas disjuntas. Las fotos del manifiesto tienen huellas distintas, lo que no excluye derivados cercanos. La separación por procesos comparte disco. El lector de letras utiliza la respuesta para establecer la segmentación al calificar. No equivale a lectura libre. La semilla revelada solo sirve para repetir el ensayo.
- La calificación habitual puede reutilizar resultados intermedios sin verificar sus huellas. Esta revisión omitió esa caché. En futuras ejecuciones conviene regenerarla o vincularla criptográficamente al cierre.

## English

**Conclusion.** On ten GB82 photos the protected residual network reduced damage in all ten, with fewer repairs in nine. The local correction advantage over the classical baseline remains uncertain. This restoration study gives no evidence about FLUX or text-to-image generation. Another agent in the same session conducted the review without retuning or selecting models. There was no external human peer review.

The table above lists paired differences, first method minus second, with descriptive 95% intervals and counts of negative differences. Rates use percentage points. The two primary effects were local C minus classical E in normalized RGB MAE (−0.000541, interval spanning zero) and protected D minus plain D0 in damage (−0.2381 percentage points). Damage counts all pixels moving from error ≤ 0.025 under E to > 0.05 under a candidate, divided by all pixels. Repairs reverse the cutoffs.

D0 → D reduced MAE from 0.018690 to 0.016308 and repairs from 1.1047% to 0.6388%. Both changed about 79.44% of E pixels by any numerical amount. Scores include rejected pixels. Coverage at predicted risk below 0.5 fell from 99.31% to 98.43% while pooled risk fell from 1.74% to 1.38%. At matched 80% coverage the mean risk difference reversed and its interval crossed zero. Local C increased MAE over E by 0.008154 for exposure and reduced it by 0.005420 for blur. On all 24 charts C beat E but lost to global B. Charts share the training family. Earthrise is a single case.

I averaged eight operator differences within each original, then sampled whole scenes with replacement 10,000 times using seed 418293 and standard-library percentile interpolation. Dropping one scene at a time left damage differences between −0.263 and −0.192 percentage points. Intervals omit multiple-testing adjustment and retraining variation. One crop per selected scene and a single initialization limit inference.

All eight twin pairs produced identical observations. Average squared error against both originals equals 1/64 plus squared error against their midpoint. A and B reached that floor without identifying the original. At every pixel at least one original must incur error above 0.1. The shared physical rule abstained everywhere. D and D0 empirical abstention was zero, exposing a limit of learned uncertainty.

I found no answer path in inference. Synthetic training and calibration use disjoint seeds. Unique file hashes cannot rule out near duplicates. Processes share a disk. Scoring uses true text to infer segmentation, limiting claims about OCR. The disclosed seed is for replay only. The only change from freeze `8795184` to `8dad009` was the prediction lock. Local history cannot independently establish when the key was accessed. Ordinary scoring can reuse unchecked cached scores. This review bypassed them. Future runs should regenerate or hash-bind that cache.

## Reproducción · Reproduction

Desde la raíz con Python 3.11 y NumPy 2.3.5. El primer comando lee los CSV, coteja los archivos comprometidos y recalcula contrastes sin leer el resumen. El segundo requiere el entorno completo y el archivo local original con `exam-1`, `data` y `runs-v2`. Los pesos y las entregas completas no se distribuyen aquí.

From the root with Python 3.11 and NumPy 2.3.5. The first command checks committed files and recalculates contrasts from CSV without reading the summary. The second requires the complete environment and original local archive with the three directories listed above. Full submissions and weights are not bundled.

```sh
python -B review/recalculate.py
python -B review/recalculate.py --lab ../vida-forge-lab
```

| Verificación ejecutada · Executed check | Resultado · Result |
|---|---|
| Huellas de código y manifiesto, clave, índice, modelos y envíos · Code and manifest, key, index, model and submission hashes | 11 + 1 + 1 + 3 + 288 OK |
| Observaciones regeneradas con generador congelado · Observations regenerated using frozen generator | 288/288 exactas · exact |
| Recálculo desde matrices de MAE, daño, reparaciones, cambios, cobertura y aceptados erróneos · Array checks of MAE, damage, repairs, changes, coverage and accepted errors | 1680/1680, tolerancia · tolerance 6 × 10⁻¹¹ |
| Errores de ambos gemelos y tasas de rechazo · Both twin errors and abstention rates | 48/48 OK |
| Inferencia CPU, un hilo · Single-thread CPU inference, `chart-000`, `gb82-bulb`, `twins-000` | 17 × 6, diferencia máxima en imagen y riesgo · maximum image and risk difference 0 |

Huellas SHA-256 observadas de los CSV · Observed CSV SHA-256 digests

```text
b7961c129a16fb86f229a8cee7f15f4885eec466feebf70748f378df71a9e9ee  rows.csv
5bc1ad071aff79c2947c7be42c1ab0afd5d688668bbbd2ae855729e03f672672  twins.csv
5886daa6daaa5b6172b1b4da1c3859e7a810046b34de03171ed14e6b224d552e  costs.csv
```
