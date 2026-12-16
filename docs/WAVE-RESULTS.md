# ¿Se mantuvo el 20 % en fotos nuevas?

[Probar los dos métodos](https://nutmiguelelias-blip.github.io/vida-forge/web/evidencia.html?study=digital) · [Estudio III ilustrado](PISTAS.es.pdf) · [Predicciones](FORECASTS.md) · [English](#english)

**Sí, en el contraste que fijamos antes del examen.** En 80 escenas, el método de dos rondas redujo un **23,08 %** el error cuadrático medio frente a la consulta exacta de 1 638 bloques elegidos por bordes. Con acceso a los valores RGB en el emisor, el método digital obtuvo una reducción del **43,45 %**. La solidez del primer resultado depende de cómo se agrupen las fotos.

Imagina que conoces la suma de cuatro casillas, pero ignoras qué número estaba en cada una. La pista dice algo sobre cómo repartir esa suma. El emisor tiene que saber algo más. Un archivo borroso por sí solo no entrega la pista.

## Qué se pagó

- En cada recorte RGB de 256 × 256 hay 16 384 grupos de cuatro píxeles. Las sumas iniciales de tres canales, con error entero independiente de hasta una unidad, ocupan 61 440 bytes. La escala de cada canal va de 0 a 255.
- Los dos candidatos disponen de **2 048 bytes adicionales**, un bit físico por bloque en promedio. Se protegen 14 bits por cada palabra de 16 con un error entero de −1 a 1. La lectura inicial más el mensaje ocupan 63 488 bytes. Se presupone el programa y la calibración en ambos extremos.
- El control fijo usa **18 633 bytes adicionales** para una máscara y 1 638 respuestas exactas por foto. Cuesta más y guarda mejor algunos bloques. Para comparar ideas al mismo gasto se incluyen otros métodos de 2 048 bytes.
- La simulación emplea 14 336 consultas, 10 752 de magnitud y 3 584 de signo. El supuesto principal son 4 096 detecciones esperadas por consulta, 58 720 256 por realización y visibilidad ideal. Los interlocutores deducen las preguntas del historial compartido. Si se cobra el retorno explícito solo quedan 840 respuestas. El método digital puede inspeccionar directamente la referencia para elegir un mensaje. El receptor reconstruye con lo recibido.

## Resultados emparejados

El control fijo dio MSE 134,309. Un cambio positivo indica menor error. Las dos últimas columnas cuentan fotografías de un total de 80. La [cifra del piloto](WAVE-KNOWN.md) fue 31,22 % en veinte imágenes conocidas. Ninguna se suma a estas ochenta.

| Variante | MSE | Reducción (%) | IC 95 % | Mejoran | Alcanzan el 20 % |
| --- | ---: | ---: | ---: | ---: | ---: |
| Conteo directo | 103,968 | 22,59 | 19,96 a 25,27 | 71 | 39 |
| Dos rondas | 103,316 | 23,08 | 20,45 a 25,75 | 74 | 43 |
| 512 detecciones | 109,463 | 18,50 | 15,72 a 21,41 | 62 | 27 |
| Visibilidad 0,99 | 111,543 | 16,95 | 14,07 a 19,84 | 61 | 25 |
| Visibilidad cero | 153,272 | −14,12 | −20,81 a −8,18 | 6 | 1 |
| Retorno explícito | 164,224 | −22,27 | −28,39 a −17,00 | 2 | 1 |
| Proporciones exactas | 101,988 | 24,06 | 21,44 a 26,74 | 75 | 45 |
| Código digital | 75,955 | 43,45 | 39,48 a 48,25 | 78 | 76 |

El cálculo es 100 × (1 − media del MSE del candidato / media del MSE del rival). Se promedian primero las realizaciones dentro de una misma foto. Se repiten 100 000 muestras emparejadas de fotos con reemplazo dentro de ocho grupos de diez, con semilla 34261215. Los intervalos de la tabla son individuales. Cada imagen aparece una vez en la media principal.

![Comparación con los bordes y bandas individuales](figures/wave/targets-es.svg)

### Tres formas de intentar refutarlo

1. **Cambiar la unidad de muestreo.** El intervalo registrado de las dos rondas fue de 20,45 a 25,75 %. Una [revisión por 63 créditos de autor](SENSITIVITY.md) situó su límite inferior en 19,994 % y el del código digital en 38,76 %. La primera conclusión es sensible al posible parentesco entre imágenes. Se conservaron las 80 y se [examinaron sus huellas](../results/wave/overlap.json).
2. **Exigir un rival fuerte.** Frente al conteo directo, las dos rondas redujeron un 0,63 % el MSE. Frente al mejor de quince rivales de igual gasto, la banda simultánea de −3,33 a 4,59 % incluye el empate. En el examen digital, la reducción frente al mejor método previo fue 25,53 % y la banda simultánea fue de 20,78 a 30,27 %. Al incluir variantes del propio método, usar solo brillo dio los mismos 80 paquetes y reconstrucciones. No hay victoria exclusiva del sistema completo.
3. **Contar detalles idénticos.** El código digital mejoró 78 fotos y empeoró dos. Recuperó 73 919 bloques idénticos de 1 310 720, frente a 215 184 con bordes. El porcentaje mediano de mejora individual fue 41,20 % y la media de porcentajes 37,14 %. Para las dos rondas son 20,50 % y 6,02 %. Esas operaciones responden a preguntas distintas del cociente de medias.

### Una aplicación y su límite

Si ya están fijadas las sumas, el problema es aprovechar un canal adicional pequeño. Si el objetivo es archivar una foto, es razonable dejar al codificador repartir todos los bytes a su gusto. En el [control de archivo](ARCHIVE-CONTROL.md) posterior al examen, JPEG 4:4:4 a ese mismo límite ganó en las 80 imágenes, incluso protegiendo las palabras. No hay una demostración de ventaja cuántica, de rendimiento en un sensor construido ni de mejora de un generador sin información adicional.

### Material para repetirlo

[Catálogo y licencias](../data/wave-commons.json) · [Reglas de dos rondas](WAVE-TEST.md) · [Reglas digitales](DIGITAL-TEST.md) · [Efecto de abstenerse](SEQUENCE-ALERT.md)

| Datos | Por foto | Resultados | Verificación |
| --- | --- | --- | --- |
| G34 | [Mediciones](../results/wave/photos.csv) | [Contrastes](../results/wave/summary.json) | [6 880 reconstrucciones](../results/wave/review.json) |
| G35 | [Paquetes](../results/digital/photos.csv) | [Contrastes](../results/digital/summary.json) | [640 reconstrucciones](../results/digital/review.json) |
| G33A | [Bloques aceptados](../results/sequence/alert/scenes.csv) | [Cobertura](../results/sequence/alert/summary.json) | [4 320 filas](../results/digital/review.json) |

Con los requisitos del proyecto instalados, `python -m review.check_tables --part all` repite los contrastes desde las cifras públicas. `python -m review.archive_check` contrasta la tabla de archivos. Para repetir la adquisición completa hacen falta las imágenes en las versiones y licencias del catálogo. Los identificadores y resultados son públicos desde el cierre. Una prueba ciega nueva necesita otras escenas.

## English

[Open the explorer](https://nutmiguelelias-blip.github.io/vida-forge/web/evidencia.html?lang=en&study=digital) · [Study III](PISTAS.en.pdf) · [Original predictions and failures](FORECASTS.md#english)

The original 31.22% result came from a known twenty-image pilot. The new test kept 80 different Wikimedia Commons images. Each sender and receiver shared a 61,440-byte first reading of noisy RGB sums. A 2,048-byte protected extension averages one extra physical bit per 2 × 2 block. The fixed edge baseline transmits 1,638 exact blocks and a mask, costing 18,633 additional bytes. It reached MSE 134.309. Positive values below mean lower error. The last two columns count images out of 80.

| Method | MSE | Reduction (%) | 95% interval | Wins | Reached 20% |
| --- | ---: | ---: | ---: | ---: | ---: |
| Direct counts | 103.968 | 22.59 | 19.96 to 25.27 | 71 | 39 |
| Two passes | 103.316 | 23.08 | 20.45 to 25.75 | 74 | 43 |
| 512 detections | 109.463 | 18.50 | 15.72 to 21.41 | 62 | 27 |
| Visibility 0.99 | 111.543 | 16.95 | 14.07 to 19.84 | 61 | 25 |
| Zero visibility | 153.272 | −14.12 | −20.81 to −8.18 | 6 | 1 |
| Paid return | 164.224 | −22.27 | −28.39 to −17.00 | 2 | 1 |
| Exact proportions | 101.988 | 24.06 | 21.44 to 26.74 | 75 | 45 |
| Digital code | 75.955 | 43.45 | 39.48 to 48.25 | 78 | 76 |

The primary reduction is 100 × (1 − candidate mean MSE / control mean MSE). The registered bootstrap uses 100,000 paired draws within eight groups, seed 34261215. The simulated two-pass method assumes 58,720,256 expected counts per trial. Its lower endpoint moved to 19.994% when [resampling 63 author credits](SENSITIVITY.md#english) in a later sensitivity check. Its 0.63% improvement over direct counts was small. The simultaneous interval against the strongest of 15 protected controls included zero.

The digital sender can inspect the full RGB original. The receiver uses the packet and shared calibration. Digital coding lowered MSE by 25.53% against the best earlier equal-budget rival, with a simultaneous interval of 20.78% to 30.27%. Its brightness-only ablation produced all 80 identical packets and reconstructions. Two photographs lost against the edge baseline. Digital coding recovered 141,265 fewer exact blocks despite lower mean error. Neither method extracts an unseen signal from a single degraded JPEG.

If all 63,488 bytes can be assigned to the file, [whole-file JPEG 4:4:4 won on every image](ARCHIVE-CONTROL.md#english). That post hoc test removes the mandatory sum readings. All methods here are computer experiments without physical sensor, quantum advantage or human quality validation. The tables, code, image IDs and test outcomes are now public. A new blind test requires fresh scenes.
