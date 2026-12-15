# Predicción sellada G33C · Redondeo compatible con las respuestas del sensor

15/12/2026. Suplemento separado, motivado por un defecto observado en los cuatro ejemplos de desarrollo de G33. La entrada del examen G33 se preparó, sin intentar reconstruirla. No cambia el candidato, la calificación ni el criterio de mejor marca de G33. No toca la generación de FLUX ni las apuestas de G28 a G32R.

## La pregunta

¿Podemos quitar contradicciones introducidas al guardar un color entero, sin pedirle al sensor un solo bit adicional? Una corrección cumple su objetivo si respeta la primera lectura y todos los cortes binarios, conserva sin cambios los bloques que ya los respetaban y se puede repetir sin usar los originales. Reducir además el error verdadero es una pregunta distinta.

## Lo que ya se sabía

En results/sequence/validation.json, el candidato adaptive acumula nueve comparaciones incumplidas después del redondeo entre 57 344, cuatro fotos de GB82 conocidas. Las primeras lecturas se cumplen. Los cortes se han aplicado sobre un catálogo finito de posibilidades admisibles de peso uniforme. Al terminar queda al menos una por bloque, pero la verdad puede faltar en dicho catálogo.

## Predicciones

| Clave | Predicción |
| :--- | :--- |
| P1 | Control en los cuatro ejemplos de práctica. Se reproducirán 9 contradicciones tras el redondeo y 0 antes de redondear la media posterior, que se verificará mediante aritmética entera exacta. |
| P2 | En veinte originales del examen G33 habrá por lo menos una contradicción de corte en la rama adaptativa emparejada sin la reparación. |
| P3 | En esas veinte escenas, cero contradicciones después de la corrección, cero errores de la primera lectura fuera del margen ±1 y cero bloques modificados que ya cumplieran todos los cortes. Ningún nuevo byte de medición. |
| P4 | Al corregir, el valor absoluto de la variación relativa del MSE medio de las veinte fotos frente a la propuesta G33 original será inferior al 0,1 %. |
| P5 | Entre los bloques modificados en las veinte fotos habrá por lo menos uno que empeore su error cuadrático real aunque cumpla las mediciones disponibles. |

## Predicción principal

Se cumplirán todas las restricciones físicas del simulador. Es posible que el cambio resulte insignificante o perjudicial para el error verdadero.

## Material

Las cuatro imágenes de práctica ya vistas y, por separado, las veinte imágenes nuevas de G33. Los mismos programas, primeras sumas, siete fuentes de desarrollo y 1 024 palabras de respuesta de 16 bits. No hay originales, claves, consultas extra, otros modelos ni puntuaciones en el receptor. No se publican las fotografías.

## Cómo se decide

Conservar el original de G33 donde ya sea válido. Para cada contradicción, enumerar las opciones de piso y techo de la media posterior de cada uno de los doce valores, además de las propuestas que sigan vivas. Entre las que respeten la caja RGB8, la banda de suma y todos los cortes, escoger la de menor distancia cuadrática a la media posterior. Resolver empates lexicográficamente en orden de canal y de posición. Comprobar la coherencia con comparaciones enteras y volver a verificar por otra vía. La reparación se deriva de los mensajes cerrados. Se publican las huellas de salidas antes de puntuar. Se compara con adaptive sin parches en las mismas veinte escenas y se usa la media de los MSE. La inferencia por foto comparte el remuestreo de G33. No representa una predicción sobre un generador de texto o una cámara real.
