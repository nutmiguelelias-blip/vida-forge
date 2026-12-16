# ¿Se sostiene el 9,55 % en fotos nuevas?

[Explorar las 144 fotos en cifras](https://nutmiguelelias-blip.github.io/vida-forge/web/fotos39.html) · [Repetir el cálculo](REPETIR-FOTOS.md) · [Tabla por escena](../results/fresh39/photos.csv) · [English](#english)

**La prueba da evidencia en contra de sostener el 9,55 % en esta muestra.** La regla prudente T llevó el error cuadrático medio (MSE) de 199,5765 a 191,8607 en 144 fotografías nuevas para el experimento. La reducción frente al filtro anterior G fue del **3,87 %**, con un intervalo emparejado del 95 % entre 3,42 y 4,39 %. El piloto en 16 fotos conocidas había dado 9,5543 %.

**Ganó en 144 de 144 fotos y no alcanzó la meta agregada.** Solo 34 superaron o igualaron el 9,55 % por separado. La prueba evalúa una corrección posterior a la generación. El resultado cambia con el rival. T ahorró un 0,1425 % frente a proyectar directamente a enteros. Frente a interpolar con el método cúbico y aplicar la misma prudencia, la rama generativa tuvo un 11,78 % más de error y perdió en 139 fotos.

**Si importa proteger cada grupo que el filtro anterior ya había corregido**, el suplemento en dos pasos retuvo el 97,62 % del ahorro de T. En la muestra no empeoró ningún grupo de cuatro valores frente a G. A cambio, su MSE medio quedó ligeramente por encima del de T. No se midió cuál imagen preferiría una persona.

![Estimaciones emparejadas en las dos fuentes y con dos comparaciones adicionales](figures/fresh39/contraste-es.svg)

## Por qué el porcentaje cayó tanto

Este análisis se añadió **después de conocer los resultados**. El ahorro absoluto medio fue 7,4887 unidades de MSE en el piloto y 7,7159 en las fotos nuevas. En cambio, el error medio del filtro de partida pasó de 78,3808 a 199,5765, unas 2,55 veces el anterior. Ahorrar unas ocho unidades pesa menos al dividir por un error inicial mayor. Esto explica la aritmética, pero no qué propiedad de las fotos produjo la diferencia.

El contraste exploratorio del ahorro absoluto nuevo menos el anterior fue de +0,2271 unidades, con intervalo de −1,0630 a +1,3971. No se fijó un margen para declarar equivalencia. Como sensibilidad a posibles semejanzas, al omitir las escenas a 12 bits de distancia perceptual o menos del archivo o de otra escena, conservaríamos 130 fotos y obtendríamos 3,7493 %. No cambiamos la selección original. [Datos de sensibilidad](../results/fresh39/scale.json) · [Código](../scripts/fresh39/escala_y_distancias.py) · [Ver el cierre anterior a la apertura](https://github.com/nutmiguelelias-blip/vida-forge/commit/390013a35fff04292219d239550f5ed7790db1da)

## Predicciones que fallaron

El plan anticipaba al menos una foto peor frente a la proyección directa y una diferencia absoluta de más de dos puntos entre fuentes. T mejoró a la proyección en las 144 y la diferencia entre fuentes fue de 0,2271 puntos. Fallaron esas dos de las doce predicciones externas. Las siete predicciones adicionales de R40 cumplieron su criterio. Esos recuentos no añaden observaciones a la prueba principal.

## Qué pusimos a prueba

Imagina que el sensor suma cuatro casillas de un mismo color. Si marca 400, la suma real puede ser 399, 400 o 401. El programa obtiene una primera imagen que propone cómo repartir esos valores. Queremos corregirla sin echar a perder un bloque que ya estaba cerca de la verdad.

El estudio R39 usa una entrada común. Cada bloque RGB de 2 × 2 aporta tres sumas. A cada suma se le añadió de forma independiente un entero uniforme de −1 a 1, sin saturar. Cada valor desplazado se guardó en diez bits. La lectura de una imagen de 256 × 256 ocupa 61.440 bytes. Los métodos reciben las mismas mediciones. Las comparaciones que usan FLUX comparten exactamente las mismas dos propuestas por foto.

- **G, filtro anterior.** Proyecta al conjunto de valores compatibles con la medida y redondea a enteros. Solo acepta el resultado si puede garantizar que el error del grupo no subirá frente a la propuesta inicial.
- **T, regla prudente.** Busca el arreglo compatible con el menor aumento posible de error en el peor caso. Si aun así hay riesgo, conserva una salida segura que puede quedar fuera de la banda. La [prueba matemática](REPARACION.md) se refiere al error conjunto de cuatro intensidades de un color.
- **Controles.** Se incluyen la proyección directa, la corrección obligatoria, las reglas anteriores y una interpolación cúbica calculada desde las mismas sumas. Esta última prescinde de FLUX. El [manifiesto de comparaciones](../results/fresh39/summary.json) conserva los quince contrastes.

La generación condicionada usa [FLUX.2 Klein Base 4B](https://huggingface.co/black-forest-labs/FLUX.2-klein-base-4B) con el adaptador protegido de [G28](WINDOW-REPLAY.md). La revisión es `a3b4f4849157f664bdbc776fd7453c2783562f4d`. Se utilizaron precisión simple, guía 4, los últimos seis pasos de cincuenta y las semillas nominales 708093 y 527681, transformadas con el identificador de cada sesión. Ninguna foto de R39 se usó para entrenar o elegir las reglas.

## Resultados por rival

| Comparación | Reducción de MSE | Intervalo del 95 % | Gana / empata / pierde |
|---|---:|---:|---:|
| T frente a G, principal | 3,87 % | 3,42 a 4,39 % | 144 / 0 / 0 |
| T frente a G, Commons | 3,75 % | 3,25 a 4,38 % | 72 / 0 / 0 |
| T frente a G, iNaturalist | 3,98 % | 3,28 a 4,90 % | 72 / 0 / 0 |
| T frente a la proyección directa | 0,14 % | 0,13 a 0,15 % | 144 / 0 / 0 |
| T frente a FLUX sin corrección | 54,45 % | 52,76 a 56,19 % | 144 / 0 / 0 |
| T frente a la cúbica prudente | -11,78 % | -13,00 a -10,66 % | 5 / 0 / 139 |
| Cascada frente a G, suplemento | 3,77 % | 3,33 a 4,30 % | 144 / 0 / 0 |

La reducción de T frente a G alcanzó el 9,55 % en 34 fotos. La mediana individual fue 4,45 % y el promedio de porcentajes fue 7,01 %. La pregunta principal usa el cociente de medias. Una foto con mucho error de partida pesa más en ese cociente que una foto casi perfecta.

Al quitar una fotografía por turno, el resultado agregado osciló entre 3,83 y 3,97 %. Al retirar los tres mayores ahorros absolutos quedó en 3,77 %. Sin estratificar, el intervalo fue de 3,39 a 4,43 %. Son comprobaciones de sensibilidad. El dictamen usa las 144 fotos y los doce estratos previstos.

El grupo de 36 escenas con menor variación local dio 11,63 %, frente a 1,83 % en el grupo con mayor variación. Cada foto se ordenó antes de consultar el original por la suma de diferencias absolutas entre lecturas vecinas, con desempate por identificador. La diferencia entre iNaturalist y Commons fue de 0,23 puntos porcentuales. Su intervalo descriptivo fue de -0,71 a 1,27 puntos.

El [piloto](../results/fresh39/reference-check.json) tenía ocho fotos de GB82 y ocho del Smithsonian. La diferencia de R39 respecto al piloto fue de -5,69 puntos porcentuales. El remuestreo por separado de los dos grupos dio un intervalo de -10,82 a -2,51 puntos. Cambian la población y el uso previo de las imágenes de desarrollo. La diferencia por sí sola no identifica la causa.

## Qué quedó protegido

| Regla | MSE | SSIM | Fuera de banda | Grupos peores que al inicio |
|---|---:|---:|---:|---:|
| Propuesta inicial | 421,1859 | 0,69831 | 96,415 % | 0 |
| Filtro G | 199,5765 | 0,82159 | 37,919 % | 0 |
| Proyección directa | 192,1344 | 0,84126 | 0,000 % | 549.888 |
| Regla T | 191,8607 | 0,84222 | 10,688 % | 0 |
| Obligatoria | 191,7967 | 0,84244 | 0,000 % | 180.340 |
| Cascada | 192,0439 | 0,84165 | 10,688 % | 0 |
| Cúbica prudente | 171,6392 | 0,85684 | 19,992 % | otro punto de partida |

Cada grupo reúne cuatro intensidades del mismo color. En 14.155.776 grupos, T aumentó la pérdida en 0 frente a la propuesta de FLUX. En cambio, 13.180.158 intensidades individuales quedaron más lejos de la referencia. La corrección obligatoria perjudicó 180.340 grupos frente a la propuesta generada. La tabla completa incluye errores absolutos, aciertos exactos, PSNR y [SSIM](https://scikit-image.org/docs/stable/api/skimage.metrics.html), con ventana uniforme de 7 × 7, covarianza muestral y escala de 255. No se midió preferencia humana.

Como control negativo, desplazamos circularmente el mapa de sumas un bloque hacia la derecha después de generar la imagen. T aumentó el error en 43,96 % de los grupos frente a la propuesta inicial. Esa prueba incumple la hipótesis de alineación y muestra por qué la garantía depende de saber qué cuatro muestras midió el sensor.

## R40. ¿Puede protegerse también el resultado de G?

El suplemento R40 utiliza las mismas 144 fotos. Primero ejecuta G y después T. Si G aceptó un cambio, la salida ya es compatible y T la conserva. Si G se abstuvo, la regla prudente trabaja sobre la propuesta inicial. [Dos correcciones pueden ser seguras y aun así discrepar](LECTURA7.md).

Frente a G, esta composición aumentó la pérdida de 0 grupos y la aplicación directa de T la aumentó en 2.049.826. La composición ahorró 426.519.223 unidades de error cuadrático en los grupos que G había dejado como estaban. En los demás, la diferencia neta de G menos T fue 10.376.748. La diferencia entre las reducciones de la cascada y T fue de -0,0918 puntos porcentuales, con intervalo de -0,0966 a -0,0873 puntos.

En estas propuestas, la reducción mínima garantizada de la cascada frente a G, sobre todos los originales compatibles con las medidas, fue aproximadamente 0,062387 %. Para T existe al menos un conjunto de originales que respeta las mismas sumas y da un aumento del error del 0,03245 %, en dirección contraria a la meta. Es una construcción admisible y puede incluir texturas artificiales. Hay incluso un ejemplo compatible en el que T tiene un 0,17877 % más de error que G. Es un testigo de pérdida, sin pretensión de ser la peor pérdida posible.

Para comprobar una fracción n/d, cada grupo comparte un solo original desconocido entre las dos semillas. Si B es la suma de errores del rival y A la del candidato, se minimiza **(d − n) B − d A** sobre todas las verdades enteras compatibles. Un mínimo negativo aporta un contraejemplo. Para 0 ≤ n ≤ d basta estudiar los vértices de cada suma. Se emplea la idea de los cocientes sucesivos de la [programación fraccionaria](https://pubsonline.informs.org/doi/10.1287/mnsc.13.7.492) cuando el dominio lo permite. Se conservaron los [testigos](../results/fresh39/bounds.json) y la [traza de cocientes](../results/fresh39/guard.json).

Las demostraciones de [composición](../formal/SafeCascade.lean) y [cota emparejada](../formal/RelativePair.lean) usan enteros sin desbordamiento. El código comprueba por separado el orden y la precisión finita. Seis lectores aceptaron las pruebas válidas. En una copia con una demostración deliberadamente cambiada, cuatro comunicaron rechazo y dos dieron error interno. Los errores internos no se cuentan como rechazos controlados.

## Diseño, coste y límites

El criterio principal era R ≥ 9,55 %, con **R = 100 × (1 − MSE medio de T / MSE medio de G)**. Primero se promedian las dos semillas dentro de cada foto. Si el límite superior queda por debajo de la meta, hay evidencia en contra. Si el inferior la alcanza, hay evidencia a favor. El resto se declara inconcluso. Para hablar de una reducción positiva se comprueba por separado el umbral cero.

Se usaron 200.000 [remuestras](https://doi.org/10.1214/aos/1176344552) emparejadas, semilla 39161216. Cada una vuelve a tomar doce fotos con reemplazo dentro de cada estrato. El intervalo usa los percentiles 2,5 y 97,5. El contraste principal es único. Los demás intervalos son descriptivos y no cambian el criterio de éxito.

El [muestreo](../scripts/fresh39/custodian.py) buscó doce fotos por mes y fuente, de abril a septiembre de 2026. En Wikimedia Commons se exigió fecha original EXIF y cámara declarada. En iNaturalist se exigieron [observaciones de grado de investigación](https://help.inaturalist.org/en/support/solutions/articles/151000169936-what-is-the-data-quality-assessment-and-how-do-i-use-it) y foto con licencia CC0, dos por cada uno de seis grupos biológicos por mes. Los estratos estadísticos fueron seis meses de Commons y seis grupos biológicos de iNaturalist.

Se compararon las 144 imágenes con 184 referencias anteriores y entre sí. Para cada foto y recorte central se probaron cuatro rotaciones y sus reflejos. Se excluyeron distancias de nueve bits o menos en una huella perceptual de 63 bits. Las 26.496 comparaciones con el historial dieron una distancia mínima de 10 y las 10.296 internas, de 12. No se detectaron créditos de autor repetidos tras normalizarlos. Estos filtros pueden dejar pasar derivados. La fecha declarada no prueba por sí sola la captura y no se dispone de un inventario completo del entrenamiento de FLUX. El alcance es esta muestra de dos fuentes.

Las 288 propuestas se produjeron en 96 ternas sobre una NVIDIA GeForce GTX 1650. Los pasos de difusión sumaron 10,23 horas. Se excluyen la carga, la decodificación y el análisis. El máximo de memoria asignada registrado por PyTorch fue de 1.852 MiB. Las doce salidas por propuesta producen 3.456 filas de evaluación. El [registro de ejecución](../results/fresh39/native.json) incluye tiempos, semillas efectivas y huellas.

El protocolo Fé separó custodia local, generación, corrección, calificación con códigos anónimos y auditoría. Se comprometieron las [reglas](../results/fresh39/commitment.json), la [selección](../results/fresh39/sample.json), los [comparadores](../results/fresh39/decisions.json), los [lectores](../results/fresh39/readers.json) y las [salidas antes de calificar](../results/fresh39/sealed.json). El suplemento se registró cuando ya corría la generación, antes de abrir los resultados. Las huellas sirven para detectar cambios de archivos. Los procesos pertenecen al mismo laboratorio y no constituyen una réplica institucional independiente.

Probamos el cálculo con las 16 fotos de desarrollo y con entradas artificiales. Un lector estadístico preparado por separado con un esquema vacío confirmó las cifras al ejecutarse localmente. También se incluye un [recuento desde la tabla anónima](../scripts/fresh39/desde_cero.py) con enteros y fracciones, y un [cotejo de píxeles](../scripts/fresh39/repetir_pixeles.py). [Instrucciones y criterios de refutación](REPETIR-FOTOS.md).

Miguel coordinó la exploración. Los modelos de IA ayudaron a programar, preparar los controles y documentar los resultados. El código original se distribuye bajo [MIT](../LICENSE). Cada imagen conserva la licencia indicada en el [catálogo de fuentes](../results/fresh39/sources.json), según las condiciones de [Commons](https://commons.wikimedia.org/wiki/Commons:Reusing_content_outside_Wikimedia) e [iNaturalist](https://help.inaturalist.org/en/support/solutions/articles/151000169918-can-i-use-the-photos-and-sounds-that-are-posted-on-inaturalist-). El repositorio conserva cifras y referencias públicas y excluye fotografías, pesos experimentales y archivos privados. Los autores de los datos y herramientas no avalan este estudio.

---

## English

### Can a safer integer correction retain a 9.55% error reduction?

[Inspect the paired data](https://nutmiguelelias-blip.github.io/vida-forge/web/fotos39.html?lang=en) · [Check the numbers](REPETIR-FOTOS.md#english) · [Scene table](../results/fresh39/photos.csv)

**The results weigh against maintaining a 9.55% reduction in this cohort.** The cautious rule T took mean squared error (MSE) from 199.5765 to 191.8607 on 144 photographs. This is a reduction of **3.87%** relative to the previous filter G. The paired 95% interval was 3.42 to 4.39%. The original 16 development photos yielded 9.5543%. Each new scene contributes two paired generations.

**The new rule won on all 144 photos and missed the aggregate target.** Only 34 individual photos reached 9.55%. The test evaluates a correction after generation. T saved 0.1425% against plain integer projection. Against cubic interpolation with the same cautious rule, the generative branch had 11.78% more error and lost on 139 photos.

**When protecting each group previously repaired by G matters**, the two-stage supplement retained 97.62% of the savings observed with T. No four-value group had a greater loss than under G. Its mean MSE was slightly higher than T's. Human preference was not measured.

![Paired estimates for two sources and two additional comparisons](figures/fresh39/contraste-en.svg)

### Why the percentage fell

This was a **post-outcome sensitivity check**. Mean absolute MSE savings were 7.4887 in the pilot and 7.7159 in the new cohort. The starting error was 78.3808 and 199.5765, respectively. A similar absolute difference accounts for a smaller fraction of a much larger baseline. The difference between absolute savings was +0.2271 units with a descriptive 95% interval of −1.0630 to +1.3971. No equivalence margin was set. Omitting scenes at perceptual distance 12 bits or less from the archive or another scene leaves 130 photos and a 3.7493% reduction. This does not change the primary sample. [Sensitivity analysis](../results/fresh39/scale.json) · [Code](../scripts/fresh39/escala_y_distancias.py) · [Pre-opening commitment](https://github.com/nutmiguelelias-blip/vida-forge/commit/390013a35fff04292219d239550f5ed7790db1da)

Two of the twelve original predictions failed. There were no individual losses versus plain projection, and the difference between sources was 0.2271 points, below the predicted two-point gap. The seven supplementary predictions met their criteria. They refer to the same observations.

### What actually changed

The generator and its input were held fixed. We compared integer postprocessing rules under simulated measurements. Each 2 × 2 RGB block yields a sum for each channel, perturbed by independent uniform integer noise from −1 to 1 without clipping. The offset values use three ten-bit fields, totalling 61,440 bytes per 256 × 256 image. All methods have the same readings. The prior and evidence are conditional on this acquisition model.

The protected [FLUX.2 Klein Base 4B](https://huggingface.co/black-forest-labs/FLUX.2-klein-base-4B) proposals use the [G28 adapter and conditions](WINDOW-REPLAY.md). G keeps an integer projection only if certified safe. T first looks for a compatible output with a nonpositive worst-case change in four-value squared loss. It falls back to a safe result that may miss the measurement band. The [mathematical criterion](REPARACION.en.md) compares a group with the initial proposal. A single color value can still get worse.

| Comparison | MSE reduction | Paired 95% interval | Won / tied / lost |
|---|---:|---:|---:|
| T vs. G, primary | 3.87% | 3.42 to 4.39% | 144 / 0 / 0 |
| T vs. G, Commons | 3.75% | 3.25 to 4.38% | 72 / 0 / 0 |
| T vs. G, iNaturalist | 3.98% | 3.28 to 4.90% | 72 / 0 / 0 |
| T vs. plain projection | 0.14% | 0.13 to 0.15% | 144 / 0 / 0 |
| T vs. initial FLUX | 54.45% | 52.76 to 56.19% | 144 / 0 / 0 |
| T vs. corrected cubic | -11.78% | -13.00 to -10.66% | 5 / 0 / 139 |
| Cascade vs. G, supplement | 3.77% | 3.33 to 4.30% | 144 / 0 / 0 |

T reached the target on 34 individual scenes. Its median relative reduction was 4.45%. The primary statistic uses a ratio of means, which gives higher-error scenes more influence than an average of ratios. Removing one scene at a time gave 3.83 to 3.97%. Omitting the three largest absolute gains gave 3.77%. These are sensitivity checks.

The old calibration set had eight GB82 and eight Smithsonian cases. The independent resampling estimate of the change from that pilot was -5.69 percentage points, with an interval of -10.82 to -2.51 points. Different sources and prior selection of T limit any causal interpretation.

### Safety and its failure conditions

| Rule | MSE | SSIM | Unmatched groups | Groups worse than input |
|---|---:|---:|---:|---:|
| Initial proposal | 421.1859 | 0.69831 | 96.415% | 0 |
| Filter G | 199.5765 | 0.82159 | 37.919% | 0 |
| Plain projection | 192.1344 | 0.84126 | 0.000% | 549,888 |
| Rule T | 191.8607 | 0.84222 | 10.688% | 0 |
| Forced | 191.7967 | 0.84244 | 0.000% | 180,340 |
| Cascade | 192.0439 | 0.84165 | 10.688% | 0 |
| Corrected cubic | 171.6392 | 0.85684 | 19.992% | different starting point |

There were 14,155,776 channel groups. The cautious rule raised the loss of 0 groups relative to the generator, while 13,180,158 scalar color values became less accurate. With the measurement map deliberately shifted one block sideways, 43.96% of the groups got worse against the same input. The forced variant harmed 180,340 groups. [SSIM](https://scikit-image.org/docs/stable/api/skimage.metrics.html) is a secondary check with a 7 × 7 uniform window, sample covariance and data range 255. No human preference test was performed.

### R40 supplement on the same photographs

Applying T to G preserves the edits G already accepted. The composition changed the loss for the worse in 0 groups relative to G. Direct T did so in 2,049,826. The composition saved 426,519,223 squared-error units in groups G had left untouched. This uses no new observations. [A small counterexample](LECTURA7.md#english) shows why two individually safe rules can still rank differently.

The sharp worst-case reduction of the composition against G for the measured constraints and fixed proposals was approximately 0.062387%. For T, an admissible set of originals under the same measurements increased error by 0.03245%, contrary to the target. The adversarial example may contain artificial textures. Another compatible witness has 0.17877% more error with T than with G. This example does not identify the worst possible loss.

The calculation shares one hidden original across both seeds. For a proposed threshold n/d it minimizes (d − n) times the baseline loss minus d times the candidate loss over every admissible integer scene. For 0 ≤ n ≤ d, the minimum at fixed sum can be found at a vertex. Repeated ratios use the idea behind [fractional programming](https://pubsonline.informs.org/doi/10.1287/mnsc.13.7.492). [Computed bounds](../results/fresh39/bounds.json) and [the certificate trace](../results/fresh39/guard.json) are provided. The [Lean arguments](../formal/RelativePair.lean) and the [program checks](../tests/test_fresh39.py) cover different parts of the reasoning.

### Protocol and limitations

Two groups of 72 came from Wikimedia Commons and iNaturalist. There were twelve per source per month from April to September 2026. Commons required a camera and matching original EXIF date. iNaturalist required [research-grade observations](https://help.inaturalist.org/en/support/solutions/articles/151000169936-what-is-the-data-quality-assessment-and-how-do-i-use-it) and individually licensed CC0 photos. We used six biological groups and twelve photographs in each. The acquisition order, exclusions and allowance for noise were frozen before collection. Between 184 prior images and the new cohort there were 26,496 comparisons. The smallest distance was 10 bits. The 10,296 within-cohort comparisons had a minimum of 12. We rejected distances up to 9 on a 63-bit perceptual fingerprint across full images and center crops with rotations and reflections. The screen can miss derivatives. We do not have a complete record of the base model's pretraining.

The R39 minimum was set at 9.55%. A full interval below it counts against the claim, a lower bound at or above it supports the claim, and overlap is inconclusive. R40 was registered during generation, before any inspection of scores or references. Only the primary comparison determines the main verdict. Each of 200,000 [bootstrap](https://doi.org/10.1214/aos/1176344552) samples, seed 39161216, resampled paired scenes within the six month and six biological strata. These intervals describe variation in this designed cohort. The other comparisons are descriptive.

The 288 protected outputs were generated in 96 batches of three on a NVIDIA GeForce GTX 1650. Diffusion steps took 10.23 hours in total, excluding setup, decoding and analysis. Peak allocated memory recorded by PyTorch was 1,852 MiB. Twelve methods produced 3,456 scored rows. The [execution record](../results/fresh39/native.json) provides per-step timings and input fingerprints.

The Fé workflow separated local custody, proposal generation, decision, anonymous scoring and rechecking. The commitments are chronological evidence of the files, with limits inherent to a single operator and device. A separately prompted statistical reader received only an empty schema. It later ran locally. Its results agreed with the main computation. The [standalone reader](../scripts/fresh39/desde_cero.py) lets others verify the main ratio without relying on the main analysis library.

The project code has the repository's MIT license. Individual [photo records and licenses](../results/fresh39/sources.json) remain those of their authors. No original photograph, model weight, private PAD or personal input is included. Miguel coordinated the study. AI tools helped write and check the programs and documentation. The data providers, model authors and tool makers have not endorsed the study.
