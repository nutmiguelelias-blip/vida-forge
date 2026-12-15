# Predicción sellada G34 · Intento de refutación en fotografías nuevas

15/12/2026. Estudio separado de G28 a G33C. Se recibió un experimento ya ejecutado desde el hilo lateral, con programa, evidencia y resultados propuestos. Se ha reproducido el lote conocido de veinte y el caso aparte de Earthrise. Esta réplica se diseña después de conocer esos resultados. No se han visto las puntuaciones de las fotos de los exámenes en curso. No se ha simulado ninguna consulta del nuevo lote ni descargado aún sus archivos de imagen. Solo se ha probado el acceso a los metadatos.

## Pregunta y criterio

¿El método de dos rondas de la prueba del 31,22 % conserva al menos el 20 % de reducción del error cuadrático medio RGB frente al control de 1 638 bloques exactos por bordes en otras fotografías? El término de onda designa una ley de probabilidad hipotética. No se afirma una ventaja cuántica ni que un JPG contenga fases ópticas. Para todos los casos el emisor tiene el original.

La comparación principal es wave con visibilidad 1 y 4 096 detecciones esperadas por pregunta frente a edge. Sea R(A,B)=100(1 − media por foto de MSE(A) / media por foto de MSE(B)). Usaremos el promedio de tres sorteos predeterminados para cada foto. Se dirá si el valor observado de R alcanza 20. Se juzga sostenido al 95 % si el límite inferior del intervalo emparejado llega a 20, contrario a la meta si el superior queda por debajo de 20 e inconcluso si lo cruza. El criterio de incertidumbre es más fuerte que la apuesta puntual. No se cambiará la muestra tras conocer errores.

## Predicciones

| Clave | Predicción |
| :--- | :--- |
| P1 | Control de reproducción conocido. Las veinte filas y la fila ilustrativa de la tabla original coinciden y su huella es bc2c242255a07a0f5f38095a2c996920bc61593f50a05a6055f20e5d641db168. La reducción exploratoria sobre veinte vale 31,22017269 % redondeada a ocho decimales. |
| P2 | R(wave,edge) estará al menos en el 20 % en la nueva muestra. |
| P3 | El límite inferior emparejado del 95 % para R(wave,edge) estará por debajo del 20 %. |
| P4 | R(wave,classic) será menor del 3 % en valor absoluto. Se publicará el intervalo incluso si no favorece a wave. |
| P5 | R(wave,ctxedge) quedará por debajo del 20 %. R(wave,edge) será al menos cinco puntos porcentuales mayor que R(wave,ctxedge). |
| P6 | Al bajar solo la visibilidad a 0,99 o solo la luz a 512, ambos MSE medios aumentarán respecto a wave. Con visibilidad cero el MSE medio será superior al de edge. |
| P7 | El retorno explícito de direcciones, al mismo techo de bits adicionales, aumentará el MSE medio frente a wave y no alcanzará el 20 % frente a edge. |
| P8 | La mejora media frente al mejor rival protegido al mismo techo, excluidos los casos de canal ideal, no tendrá un límite inferior simultáneo superior a cero. |
| P9 | Al menos una foto empeorará incluso con la visibilidad ideal. La mediana por foto de las reducciones será menor que el cociente de medias expresado como porcentaje de reducción. |
| P10 | Todos los paquetes principales tendrán 2 048 bytes y se reconstruirán sin originales con cero diferencias de RGB y cero incumplimientos de la suma inicial. Las tres perturbaciones posibles de cada palabra conservarán los catorce bits. |

## Datos y parada

Ocho grupos de Wikimedia Commons, diez imágenes por grupo como objetivo y ochenta como máximo. Usaremos en este orden las categorías Featured pictures of mountains, forests, waterfalls, flowers, fruit, bridges, ships y buildings. En cada una se ordenan los identificadores por SHA-256 de la cadena ASCII VIDA-G34/ seguida del identificador decimal de página. Se eligen las primeras fotos JPEG aptas con licencia por archivo CC0, CC BY o CC BY-SA y autor identificable. Una imagen por autor dentro de cada grupo, máximo dos por autor en todo el lote. Desempate por número de página. Se rechazan por formato, tamaño y licencia o duplicación, sin selección por error. Si un grupo no cubre el objetivo se amplía la lista con árboles, faros y lagos en ese orden, respetando la regla de autor por grupo de prueba y guardando la categoría real. Si falta material se informa la cobertura conseguida. Se conservará la muestra tal cual en pruebas adversas.

Se cotejan identificadores, SHA-256 y miniaturas de 63 bits incluyendo reflejos, con alerta a distancia 9 o menos, además de una comprobación de recorte central. Se excluyen por regla fija las coincidencias antes de ver los errores de esta prueba. Frente a exámenes aún cerrados se usan sus registros públicos y se difiere el contraste perceptual hasta la apertura legítima de esos estudios. G34 no consulta sus originales ni usa sus resultados para ajustar nada. Si se detecta entonces un solapamiento, la regla principal excluye esa escena sin reemplazo y se presenta además la sensibilidad con la muestra completa. El manifiesto y el programa quedan fijados antes de ejecutar el examen de esta rama. Se conservan los datos fuera del repositorio y se publican solo código, cifras, licencias, atribuciones y huellas.

## Procedimiento

Exactamente los siete ejemplos de ajuste, los coeficientes congelados, el ajuste de escalas y el preprocesamiento 256 × 256 RGB del programa recibido. IDs independientes de las puntuaciones. Primera lectura y semillas con las etiquetas originales seq-validation, 2passes0, 2passes1, 2passes2 y protected. Se usan los enteros comunicados tras el ruido acotado ±1. Cada foto comparte la misma primera lectura para todos los métodos. Se conservan también las semillas adicionales 5171–5173 en un análisis separado. No se escoge el mejor de los sorteos.

Los dos extremos conocen el contexto digital para el método principal. Cada bloque adicional cuesta un bit físico en promedio. Son 14 336 preguntas en 1 024 palabras de 16 bits. Las primeras 10 752 buscan magnitud y las últimas 3 584 signo. El coste físico del simulador es de 58 720 256 detecciones en esperanza por ejecución a 4 096. No son medidas reales de fotones. La comparación de retorno explícito mantiene 3 a 1 con 60 palabras de 14 preguntas. Cada consulta devuelve al emisor una dirección de 16 bits protegida en un entero de 18 bits. El calendario público fija tipo, q y umbral a partir de y, dirección y parámetros. Se cuentan las dos direcciones, alineación y sobrantes. Mantener 4 096 detecciones por consulta disminuye el total cuando se consulta menos. Se medirá también a igual expectativa total de detecciones.

Se mantienen edge, ctxedge, prior, mean, group, ctxgroup, sign, pair, classic y el oráculo digital junto a controles adicionales a igual límite de bits. El control fuerte incluye las otras rutas protegidas de G32, los planes fijos y adaptativos de G33 con y sin signos opuestos, y los rivales sign, pair y classic. Se excluyen del récord los dos controles caros de bordes, controles sin ruido, barridos de visibilidad o intensidad y variantes deliberadamente limitadas por retorno. Se informa el mínimo de los MSE medios de rivales y se repite la elección en cada remuestra. Se compara además contra rivales que tengan idéntica ley de conteo. Los distintos supuestos físicos pueden invalidar un orden de preferencia basado únicamente en bytes.

Remuestreo de 100 000 réplicas por escena emparejada dentro del grupo, generador NumPy PCG64 con semilla 34261215, percentiles 2,5 y 97,5. Para todos los rivales al mismo techo se usa también el percentil 95 de la máxima desviación absoluta de las reducciones respecto de las originales para una banda simultánea aproximada. Se publicarán cociente de medias, media y mediana por foto, resultados por fuente, intervalos, casos adversos, concentración en las tres mayores ganancias, análisis al retirar un grupo y sensibilidad. Se separan adquisición, lectura y calificación. Se publicarán huellas de mensajes y predicciones antes de puntuar. Las referencias y las puntuaciones de las otras pruebas no intervienen en la planificación. No se incorpora este lote a G31.
