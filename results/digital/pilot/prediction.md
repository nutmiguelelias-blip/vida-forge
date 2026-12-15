# Predicción sellada P35 · Presupuesto digital de un bit por bloque

15/12/2026. Exploración adicional, sin modificar G31 a G34. Una vía clásica de contraste para explicar qué aporta la codificación frente a disponer de un detector físico. En esta etapa se utilizan exclusivamente las fotos conocidas del piloto de G34 y las siete fuentes de desarrollo. El material de los exámenes nuevos no se consulta. El contraste se planea sabiendo que el contador de G34 con ruido de conteo mejoró 31,22 % respecto de bordes en veinte escenas conocidas y que su oráculo digital logró 33,32 %. Esas cifras ya se publicaron. Se conocen también los resultados del ensayo G33.

## Pregunta

¿Transmitir localizaciones y amplitudes cuantificadas de discrepancias de Haar seleccionadas en el emisor ofrece una línea de base digital competitiva? El emisor de este control tiene el RGB completo sin ruido de detección y la misma primera lectura digital que el receptor. El detalle debe viajar en los datos. La prueba no estima el rendimiento de una red generativa ni sustituye el examen de captura.

## Predicciones

| Clave | Predicción |
| :--- | :--- |
| P1 | En el control de transporte, los índices de catorce bits se recuperarán sin error ante las tres perturbaciones de radio uno de la palabra de 16 bits. El envío completo con cabecera, relleno y retornos explícitos cuando existan no superará 2 048 bytes por cada foto de 256 × 256. Se supone compartido el primer registro y la receta. |
| P2 | En el primer piloto con cuatro GB82 conocidas, el método de discrepancias con índice explícito tendrá un MSE medio inferior al de la predicción de contexto sin pistas. |
| P3 | La primera receta de discrepancias cuantificadas, sin adaptación de pesos al examen, reducirá al menos 20 % el MSE medio respecto al control fijo de bordes, en las cuatro imágenes de práctica. |
| P4 | En al menos una de las cuatro imágenes el control de bordes dará un error menor que la nueva receta. |

## Plan y límites

Se intenta primero un umbral de amplitud uniforme sobre los tres contrastes de la media de los canales. Se redondea el residuo a múltiplos enteros de un paso y se elige el primer paso entero que cabe con una tabla única de posiciones y niveles comprimida sin pérdida. Se registra el resultado de esta receta incluso si una versión posterior la supera. Se puede experimentar después con otros órdenes, amplitudes y reglas de conservación en estas cuatro y otras dieciséis escenas ya conocidas. Se cobra explícitamente indicar al decodificador qué se eligió, salvo planes deducibles de lo recibido. La salida se comprueba desde los bytes y las primeras lecturas. Las comparaciones usan la reducción del cociente de medias de MSE. Si una variante resulta útil, se tratará como una predicción distinta antes de medirla en fotografías nuevas. El registro anterior de G34 queda intacto.
