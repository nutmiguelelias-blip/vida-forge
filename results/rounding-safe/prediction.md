# R37 · Elegir una corrección entera con límite de daño

16 de diciembre de 2026. Suplemento retrospectivo. Ya conozco los resultados de G28 a G35 y el diagnóstico T36. Se reutilizan las propuestas, lecturas y escenas de G28. No es otro examen independiente. No se alteran esas pruebas, los parámetros de los modelos ni el lanzamiento de Forge 0.3.0. La idea surgió al analizar una entrada constante en cuatro casillas, sumas observadas 18 y 0.

## Decisión fijada

Para una cuádrupla p de un canal RGB de ocho bits y suma observada y con error entero a lo sumo uno, se minimiza entre todas las salidas enteras q del cubo el máximo de SSE(q,x) − SSE(p,x) sobre originales x admisibles. Una salida q puede no satisfacer la lectura. Se cuentan esas incompatibilidades. Si p ya está dentro de la banda se conserva. En otro caso se proyecta al extremo más cercano de la banda, con traslación común y saturación. Se redondea la magnitud común de la traslación al entero más próximo. En mitades se sube el módulo en todas las coordenadas activas a la vez. Si hace falta bajar se aplica la misma regla tras reflejar los valores.

Se compara con conservar p, proyección entera anterior, proyección anterior filtrada por daño, proyección continua y el mismo redondeo común con mitades hacia abajo. Una variante híbrida usa la salida principal si es compatible. Si no, prueba la proyección de suma exacta distribuyendo los incrementos residuales primero en los menores valores reflejados activos, con desempate por índice. La acepta solo con daño máximo no positivo. Si no pasa, intenta el entero común superior, también únicamente si es compatible y seguro. En otro caso conserva la salida principal. La proyección repartida por valores se informa además sin filtro.

## Predicciones

| Clave | Predicción |
| :--- | :--- |
| P1 | Para todos los bloques con máximo 1, 2 y 3, para cada suma observada de −1 a 4M + 1 y para todas las propuestas, el redondeo común alcanzará el mínimo por enumeración del peor incremento entre todas las salidas del cubo. Lo harán ambos desempates. |
| P2 | En los 13 métodos, veinte escenas y dos semillas no habrá incremento positivo de la pérdida por canal y bloque ante la verdad reservada al comparar las dos variantes de redondeo común y la híbrida con la propuesta inicial. |
| P3 | En las 16 fotos, rama Base protegida y dos semillas, la regla principal reducirá al menos el 5 % el MSE medio respecto a la proyección filtrada de G29. |
| P4 | En esa rama, el valor absoluto de la diferencia de MSE medio entre el redondeo común principal y la proyección entera habitual será inferior al 1 % del MSE de esa proyección. |
| P5 | La regla principal dejará menos del 30 % de los grupos de canal fuera de la banda en la misma rama fotográfica. Habrá al menos uno incompatible. |
| P6 | En las 16 fotos de esa rama la variante híbrida dejará menos grupos incompatibles que la principal y ninguno más que la proyección filtrada anterior. |
| P7 | En al menos un bloque de canal del estudio de fotografías de Base protegida, la regla principal aumentará el error de un componente de píxel aunque no aumente la suma de errores cuadrados del bloque. |

## Criterios

La rama primaria corresponde a protected. Las cuatro cartas sintéticas y cada uno de los otros doce métodos se muestran por separado. Se promedian las dos semillas dentro de cada escena antes de comparar las medias. Las diferencias relativas son 100 por uno menos el cociente de MSE medios. Se calculan 100 000 remuestras pareadas por escena dentro de GB82, cuencos y conchas, de tamaños 8, 4 y 4, semilla 370016. Las bandas descriptivas del 95 % no son confirmación fuera de muestra. El coste en nuevos bits y llamadas al generador es cero. Solo se usan p e y al decidir. Se compara el tiempo de posprocesar por separado. Se comprobarán las huellas de las entradas, la igualdad de los controles y un segundo evaluador del daño máximo. No se retoca la regla según los resultados.
