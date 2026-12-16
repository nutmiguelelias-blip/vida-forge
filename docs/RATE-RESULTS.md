# ¿Cuántos bits hicieron falta para reducir el error un 20 %?

[Tabla y curvas completas](figures/rates/TABLE-es.md) · [Predicción a nueve bits](../results/windows/small/prediction.md) · [Barrido](../results/windows/rates/prediction.md) · [Réplica](../results/windows/transfer/prediction.md) · [English](#english)

**Dos bits adicionales por bloque RGB en promedio dieron el primer cruce con la estrategia por grupos. Hicieron falta tres para que la banda simultánea quedara también por encima del 20 %.** El patrón se repitió en dos colecciones distintas, de 16 y 20 imágenes. En los dos casos el receptor de esta comparación empezó por la media compatible con la medición. El presupuesto se añade a una primera lectura de 61 440 bytes por imagen de 256 × 256.

La pregunta principal es qué sucede frente a las 1 638 consultas exactas del control de bordes, cuyo gasto permanece fijo al bajar el presupuesto de VIDA. Se compara el MSE medio en RGB de ocho bits. Una reducción positiva es favorable. Una cifra negativa indica que el método dejó más error.

![Reducción del error en las 16 fotografías](figures/rates/photos-mean-es.svg)

## Resultados con la media como punto de partida

| Serie | Mensaje | MSE | Reducción | Intervalo individual del 95 % | Límite inferior simultáneo | Gana |
|---|---|---:|---:|---:|---:|---:|
| 16 imágenes | Bordes | 48,986 | Referencia | — | — | — |
| 16 imágenes | Grupos 1 | 47,178 | 3,69 % | −7,96 a 9,89 % | −24,04 % | 8/16 |
| 16 imágenes | Grupos 2 | 31,521 | 35,65 % | 26,50 a 40,09 % | 7,93 % | 13/16 |
| 16 imágenes | Grupos 3 | 24,537 | 49,91 % | 41,44 a 54,08 % | 22,19 % | 13/16 |
| 16 imágenes | Campo 9 | 11,687 | 76,14 % | 69,03 a 79,96 % | 48,42 % | 13/16 |
| 20 objetos | Bordes | 123,322 | Referencia | — | — | — |
| 20 objetos | Grupos 1 | 120,877 | 1,98 % | −6,97 a 7,01 % | −21,83 % | 8/20 |
| 20 objetos | Grupos 2 | 79,486 | 35,55 % | 30,57 a 39,65 % | 11,73 % | 15/20 |
| 20 objetos | Grupos 3 | 60,677 | 50,80 % | 47,34 a 53,78 % | 26,98 % | 15/20 |
| 20 objetos | Campo 9 | 24,164 | 80,41 % | 77,43 a 82,48 % | 56,59 % | 18/20 |

Cada original aporta un MSE. Para Base se promedian primero sus dos semillas. La reducción se calcula como $100(1-\bar M/\bar C)$. G32 y G32R usan 20 000 remuestreos por escenas, emparejados y estratificados, semilla 321589. El intervalo individual responde a una comparación concreta. El margen simultáneo aproxima el precio de considerar 28 alternativas válidas en una misma rama y conjunto. No corrige por todas las exploraciones del proyecto. Las bandas simétricas se dejan sin recortar aunque un extremo supere el 100 %. No son garantías para otras fotografías.

La [prueba original G31](SMALL-CHANNEL.md) tiene el mismo punto de nueve bits y usa 10 000 remuestreos con otra semilla. Su intervalo individual es 69,21 a 79,94 %. La [segunda implementación](../results/windows/small/review.json) comprobó 195 intervalos. No tratamos G31 y G32 como dos muestras independientes.

### Primer presupuesto que alcanzó el 20 %

Cada celda da el primer cruce observado y, detrás de la barra, el primero cuyo límite inferior simultáneo lo alcanza. Se recorrieron todos los presupuestos sin suponer que la curva fuera creciente.

| Muestra y receptor | Campo por posición | Dispersa | Por grupos |
|---|---:|---:|---:|
| 16 imágenes, media | 5 / 6 | 6 / 8 | 2 / 3 |
| 16 imágenes, Base protegida | 5 / 7 | 6 / 8 | 2 / 4 |
| 4 cartas, media | 4 / 4 | 4 / 4 | 2 / 2 |
| 4 cartas, Base protegida | 6 / 6 | 3 / 3 | 2 / 2 |
| 20 objetos de réplica, media | 4 / 6 | 6 / 7 | 2 / 3 |

Quedó refutada la previsión de que el campo individual cruzaría por primera vez entre seis y ocho bits. Ocurrió con cinco. Las cuatro cartas son un control pequeño y de una misma familia. Sus intervalos no deben extrapolarse a fotos naturales.

Las curvas de MSE agregado de estas tres familias descendieron al aumentar el presupuesto. Una foto individual puede ir en dirección contraria. Con grupos, pasar de tres a cuatro bits aumentó el MSE en dos de las 16 fotografías y dos de los 20 objetos. Para `si-bowl-00` subió de 9,4796 a 9,8213. Para `rep-quilt-02` pasó de 54,9159 a 57,5590. El cambio de presupuesto vuelve a formar los grupos y no obliga a conservar la corrección anterior.

## Qué pasó con un bit

Un entero individual de un bit no admite las tres perturbaciones de −1, 0 y +1. La celda correspondiente queda vacía. Con dos bits solo se protege un símbolo. Con tres se protegen dos y se reproduce la decisión binaria sin ruido en la rama de media.

| Canal de un bit medio adicional | 16 imágenes | 20 objetos |
|---|---:|---:|
| Dispersa, 1 820 posiciones fijas | −59,17 % | −47,51 % |
| Palabra de nueve bits compartida por un grupo | +3,69 % | +1,98 % |
| Paquete protegido de dieciséis decisiones | −59,17 % | −43,28 % |
| Decisión binaria sin ruido | −55,75 % | −39,49 % |

La decisión binaria ideal de esta tabla solo puede escoger entre dos detalles fijos. Su fracaso deja abiertas otras preguntas binarias. El paquete de 16 aplica el ruido a la palabra completa. El [catálogo asimétrico](../results/windows/rates/calibration.json) dio 21 845 máscaras exactas y 43 691 con una única retirada, sin falsas activaciones en las 196 608 pruebas de canal. La seguridad de las decisiones no implica conservar todos los píxeles.

La pista por grupos conservó la ventaja frente a las posiciones dispersas en las 16 imágenes y en los 20 objetos, con 39,49 % y 33,55 % menos error medio, respectivamente. Frente a bordes su mediana por foto fue −0,70 % y −3,67 %. Solo una imagen de cada conjunto alcanzó individualmente el 20 % con ese bit. Se separan estos resultados de los ensayos posteriores de [dos rondas](WAVE-TEST.md) y [codificación digital](DIGITAL-TEST.md).

### La referencia también cuesta

El [presupuesto exacto](../results/windows/rates/budget.csv) incluye la máscara de posiciones, protección, reserva y alineación a bytes. El control por bordes añade 16 384 bits de máscara y 132 678 de datos. Con dos bits de alineación suma 18 633 bytes extra. A nueve bits, el mensaje principal lleva 147 456 bits de campos, 1 606 de reserva transmitida y dos de alineación. Ambos ocupan 80 073 bytes contando las sumas iniciales. La referencia RGB sin ruido ni compresión ocuparía 196 608 bytes.

| Grupos | Campos de 9 bits | Datos en bits | Espacio sin datos | Alineación | Bytes extra | Control reducido, bytes extra |
|---|---:|---:|---:|---:|---:|---:|
| 1 bit medio | 1 820 | 16 380 | 4 | 4 | 2 048 | 0 |
| 2 bits medios | 3 640 | 32 760 | 8 | 0 | 4 095 | 4 094 |
| 3 bits medios | 5 461 | 49 149 | 3 | 3 | 6 144 | 6 139 |

La alineación utiliza huecos disponibles. No se suma dos veces. A un bit medio, si se exige que bordes se ajuste al mismo tope, solo su mapa de posiciones ya lo agotaría. El control reducido conserva la media sin pistas. Respecto de ese rival, el grupo baja el error un 45,34 % en las 16 imágenes y un 40,02 % en la réplica. Cambiar el control cambia la pregunta.

## Daño y exactitud

El canal filtrado de nueve bits reconstruyó íntegro el 10,79 % de los bloques RGB en las 16 imágenes. Bordes alcanzó el 20,00 %. Acertar todos los valores de unos pocos bloques y aproximar bien una imagen completa son dos objetivos distintos. El filtro de la rama de media evitó los 423 aumentos de error observados sin él en la variante multiaxial. La mejora global del filtro frente a la propuesta sin filtro no es un requisito del criterio de protección.

Sobre Base protegida, sustituir el detalle de intensidad por el mensaje de nueve bits dio MSE 11,126 frente a 43,647 con consultas por bordes. La reducción fue 74,51 %. También empeoraron 37 508 de 524 288 bloques frente a la propia propuesta proyectada sin mensaje. Esta es una corrección posterior con información enviada desde la referencia. No se actualizó el generador.

En la foto de la ciudad, los grupos de un bit dieron 13,26 % menos error que el control fijo. En la fachada con el letrero luminoso dieron 200,38 % más. Eran los extremos de la **diferencia con signo en unidades de MSE**. El peor cambio relativo fue mucho mayor en el cuenco `si-bowl-19`. Su error creció un 373,22 %. Incluso con nueve bits el cuenco siguió un 146,73 % por encima de bordes.

## Datos para la réplica

[Preguntas de adquisición](../results/windows/requests.json) · [Cierre de las imágenes](../results/windows/outputs.json) · [Mensajes y predicciones G31 y G32](https://github.com/nutmiguelelias-blip/vida-forge/commit/0e5f4d46ce1e8b28b4c55363e2dccb47db7eb378) · [Cierre de la réplica](../results/windows/transfer/predictions.json)

[16 imágenes y 4 cartas](../results/windows/rates/scenes.csv) · [20 objetos](../results/windows/transfer/scenes.csv) · [Intervalos y controles](../results/windows/rates/contrasts.csv) · [Intervalos de réplica](../results/windows/transfer/contrasts.csv) · [Tiempos G32](../results/windows/rates/costs.json) · [Tiempos G32R](../results/windows/transfer/costs.json)

El [generador de láminas por escena](../scripts/rate_atlas.py) utiliza las referencias locales autorizadas y los resultados verificados. Produce comparaciones, recortes de 128 × 128 y tablas por imagen. Se distribuyen las instrucciones y los datos numéricos. La galería fotográfica se conserva fuera del repositorio.

El cotejo de 320 pares entre las dos muestras fotográficas dio distancia mínima 18 frente al corte de 9. No descarta todo parecido visual. El [auditor de G32](../results/windows/rates/review.json) reprodujo los 390 contrastes y las tablas byte por byte. Otro cálculo cotejó 560 números y [la revisión de G32R](../results/windows/transfer/review.json) contrastó 140. Las diferencias absolutas máximas fueron menores de $1,3\cdot10^{-13}$ y $6,4\cdot10^{-14}$, respectivamente. Son controles internos de reproducción.

## English

[Full table and curves](figures/rates/TABLE-en.md) · [Original nine-bit protocol](SMALL-CHANNEL.md) · [Sweep](RATES.md) · [Replication](RATE-TRANSFER.md)

The fixed comparison obtains exactly 1,638 blocks by edges. Both methods start from a 61,440-byte observation. With the mean-based receiver, grouped hints first reduced the ratio-of-means MSE by at least 20% at **two additional bits per RGB block on average**. Reductions were 35.65% on the 16-image sample and 35.55% on 20 different Smithsonian objects. The individual 95% intervals were 26.50–40.09% and 30.57–39.65%. Scanning 28 alternatives calls for separate uncertainty accounting. Both simultaneous lower limits crossed at **three** bits, with 49.91% and 50.80% point reductions.

At one bit, the grouped method improved the mean by 3.69% and 1.98% against the fixed control, with eight wins in each sample. The median result was negative in each sample. Under a reduced edge-query budget, transmitting even the mask would exhaust one bit per block. The control receives zero new measurements, and grouped hints improve by 45.34% and 40.02% relative to that weaker reference. This is a different question.

The original filtered nine-bit field reached 76.14% on 16 images and 80.41% on the separate 20 objects. On the 16 images, only 10.79% of four-pixel RGB blocks matched exactly, versus 20.00% for the edge control. A filtered field applied after FLUX Base generation improved mean MSE by 74.51% against Base with edge queries but worsened 37,508 of 524,288 blocks compared with Base before the extra message. This postprocessing uses information from the sender. It is not a change to the generative weights.

Mean error decreased along each main sweep. Grouping was not monotone per image. Raising the budget from three to four bits increased MSE in two of the 16 photos and two of the 20 replication objects.

The first individual-field crossing was five bits on the 16 images, outside the predicted range of six through eight. Generated charts, photos and the FLUX branch are reported separately. Bounds describe the experimental samples and specified noise model. The full distributions, per-image results and CPU checks are linked above.
