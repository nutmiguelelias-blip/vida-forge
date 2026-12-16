# G33 · Cuándo ayuda volver a preguntar

[Repetir el cálculo](SEQUENCE-REPLAY.md) · [Método](SEQUENCE.md) · [Predicciones](../results/sequence/prediction.md) · [Tabla por imagen](../results/sequence/scenes.csv) · [Resumen](../results/sequence/summary.json) · [English](#english)

**Decidir la siguiente pregunta con lo que acaba de contestar el sensor ayudó en las veinte fotos frente al mejor de los dos planes fijos con las mismas hipótesis.** El error cuadrático medio bajó de 60,548 a 56,549. Eso representa 6,60 % menos error, con intervalo emparejado de 5,15 % a 8,56 %. Un rival igual de barato, que pide una corrección por grupo y conserva contexto, obtuvo 52,654. No hubo mejor marca interna.

Las veinte fotos de [objetos del Smithsonian](../data/sequence-sources.json) provienen de cinco búsquedas distintas. Se evaluó una reconstrucción por método y foto, condicionada al registro compartido de sumas. El coste común inicial fue 61 440 bytes. El nuevo canal aporta hasta 2 048 bytes por imagen. Las preguntas se eligen en tandas de catorce, sin acceso a la verdad. El sensor digital simulado sí conserva el original para responder. Ningún modelo de texto intervino.

![Comparación de las veinte fotos y error por cobertura](figures/pregunta-es.svg)

## Cuánto depende del rival

La reducción es positiva cuando la propuesta adaptativa con parejas de detalles opuestos reduce el error. La primera fila de planes fijos repite en cada remuestreo la elección entre las dos políticas con opuestos. Los conteos de victorias usaron el rival elegido por su media sobre el conjunto, sin cambiar de rival para cada foto.

| Control | MSE del control | Reducción de la propuesta | Intervalo del 95 % | Gana en | Bytes extra |
| --- | ---: | ---: | ---: | ---: | ---: |
| Contexto sin nuevas preguntas | 78,321 | 27,80 % | 25,09 a 30,22 | 20/20 | 0 |
| Posiciones aleatorias | 63,516 | 10,97 % | 9,36 a 12,80 | 18/20 | 2 048 |
| Mejor plan fijo emparejado, dos cortes | 60,548 | 6,60 % | 5,15 a 8,56 | 20/20 | 2 048 |
| Mejor plan entre los cuatro fijos | 60,283 | 6,19 % | 4,91 a 7,91 | 19/20 | 2 048 |
| Adaptativo sin emparejar | 56,504 | −0,08 % | −0,84 a 0,88 | 11/20 | 2 048 |
| Mejor esquema histórico, grupos | 56,296 | −0,45 % | −9,04 a 5,08 | 7/20 | 2 048 |
| Grupos con contexto | 52,654 | −7,40 % | −15,69 a −2,04 | 3/20 | 2 048 |
| Bordes, 1 638 consultas exactas | 52,720 | −7,26 % | −26,63 a 1,86 | 5/20 | 18 633 |
| Adaptativo con retorno explícito | 75,053 | 24,65 % | 21,98 a 26,87 | 20/20 | 2 030 |

Cada intervalo es descriptivo. Se generaron 20 000 remuestras emparejadas dentro de los cinco grupos. La banda simultánea aproximada de la reducción mínima frente a los dieciocho rivales al mismo techo abarca de −15,26 a +0,46 %. La ventaja de cambiar la pregunta está respaldada en la comparación fijada con los planes estáticos. El emparejamiento por signos opuestos no mostró ventaja clara frente a la versión sin pareja. El programa que elige un método por todas las fotos no recibe gratis la mejor decisión particular para cada una.

Volver a leer la paridad de una suma ya recibida reprodujo exactamente la imagen de contexto. Repetir siempre el mismo corte dio 78,298. La variante de retorno explícito calcula en qué lugar y dirección preguntar y lo comunica. Eso deja solo 462 preguntas frente a 14 336 cuando ambos lados reconstruyen la elección. El coste de comunicarse puede absorber buena parte de la ganancia.

## Un fallo de confianza

Si las únicas alternativas de un catálogo son iguales, la dispersión vale cero. El original todavía puede faltar en la lista. La propuesta adaptativa tuvo 34 377 bloques con dispersión cero de un total de 327 680. Solo 117 de ellos coincidieron completamente con los píxeles verdaderos. Coincidir completamente es un criterio muy exigente. También fue grande la diferencia de magnitud del error.

- En las veinte imágenes, conservar el 10 % de menor dispersión con el desempate prefijado por posición dio más error que utilizar todos los bloques. El MSE medio fue 205,04 frente a 56,55.
- La cobertura del 50 % dio 53,25. Al 75 % dio 51,30. Rechazar más posiciones no garantizó una mejora.
- Las preguntas se concentran donde hay incertidumbre previa. Una zona difícil puede recibir más preguntas y terminar con un único candidato equivocado. Para comprobar esta explicación habrá que mirar por separado cuánto se desplazó la estimación.

Se publican la [curva completa](../results/sequence/coverage.csv) y los [recuentos por foto](../results/sequence/uncertainty.csv). El análisis posterior [G33A](../results/sequence/alert/prediction.md) probará una alerta distinta en las entradas nuevas de G34. No modifica G33, sus precios ni su clasificación.

## G33C · Reparación de los enteros

El redondeo introdujo 142 contradicciones entre 286 720 comparaciones. La media anterior a redondear satisfacía todas. Para cada bloque afectado se probaron las combinaciones de piso y techo de cada coordenada y las hipótesis que sobrevivieron. Entre las compatibles se eligió la más próxima a la media. Una segunda lectura calculó los cortes mediante bucles escalares. Se mantuvieron los demás bloques y no se pidieron datos nuevos.

| Resultado | Valor |
| --- | ---: |
| Bloques modificados | 141 |
| Mejoraron / empeoraron / empataron en error | 95 / 42 / 4 |
| Contradicciones pendientes | 0 |
| Movimiento máximo de una componente | 1 nivel |
| MSE antes y después | 56,549164 y 56,548993 |
| Reducción porcentual | 0,000303 % |
| Intervalo emparejado del 95 % | −0,000093 a +0,000956 % |

La coherencia se corrigió. La prueba no permite asegurar una mejora del MSE medio y hubo 42 bloques perjudicados. [Ejemplo exacto de cuatro casillas](INTEGER-CUT.md) · [Detalle por escena](../results/sequence/rounding/scenes.csv) · [Verificación de las preguntas y salidas](../results/sequence/rounding/summary.json).

## Predicciones y límites

G33 P1–P4 eran controles informados de reproducción de [seis estados](SIX-STATES.md), [contraste cromático](../results/sequence/chroma.json) y [conteos](PHASE-COUNTS.md). Se reprodujeron. P5, P7, P8 y P9 cumplieron sus condiciones puntuales. P6 falló al exigir 10 % de mejora frente al rival histórico. El intervalo frente a ese rival ni siquiera llega al 10 %. Las [cinco condiciones de G33C](../results/sequence/rounding/prediction.md) se cumplieron, incluidas las que anticipaban daño y un efecto agregado diminuto. Decir que una hipótesis pasó no significa que toda intervención haya sido buena.

Los cierres de [mensajes](../results/sequence/messages.json), [salidas](../results/sequence/predictions.json) y [redondeo](../results/sequence/rounding/lock.json) se registraron antes de puntuar. La [segunda implementación](../review/sequence_check.py) verificó 440 reconstrucciones, 240 mapas, 9 240 preguntas con retorno y 26 contrastes con 20 000 remuestras. [Registro](../results/sequence/review.json) · [Tiempos](../results/sequence/costs.json). Es una comprobación por otro algoritmo del mismo proyecto, sin evaluadores humanos. La emisión duró 401 s y la lectura repetida completa 488 s en una CPU local. Tras una interrupción de la aplicación se conservó la copia parcial. Las 510 salidas ya escritas coincidieron al repetir y no se contó la copia como otra muestra. El registro de tiempos no incluye el trabajo interrumpido.

Estas cifras usan el lote declarado de veinte objetos. Al cerrar las pruebas se [compararon 720 pares](../results/sequence/overlap.json) con los lotes previos. La distancia mínima entre huellas fue 14 y ninguna pareja activó la regla de exclusión. Ninguna de estas veinte fotos forma parte del contraste original de dieciséis de G31.

## English

The registered adaptive policy reduced mean RGB squared error by 6.60% against the better of the two paired fixed policies, with a paired 95% interval of 5.15% to 8.56%. It won on all twenty Smithsonian images against that comparator. It performed 7.40% worse than the group method with context at the same byte limit. Pairing positive and negative residuals showed no clear advantage against unpaired adaptation. Explicit query traffic left 462 binary comparisons instead of 14,336.

![Paired image-level results and coverage](figures/pregunta-en.svg)

The 10% lowest-dispersion subset had higher error than the whole image in every case. Finite support can collapse to an incorrect answer. G33C restored consistency for all 142 failed comparisons at zero extra measurement cost. Of the 141 modified blocks, 95 improved, 42 worsened and 4 tied. The mean error change was inconclusive. These are simulated measurements on existing files and internal reproductions, without human or physical-camera validation.

The [late overlap check](../results/sequence/overlap.json) compared 720 pairs with previous sets. The closest fingerprint distance was 14 and no pair met the exclusion rule.
