# Predicción sellada G31 · ¿Una pista breve en todas partes o exactitud en unas pocas?

15/12/2026. Suplemento independiente del protocolo de ventanas. Siguen en curso las inferencias nativas de G28. Desconozco sus imágenes, las referencias reservadas y las puntuaciones. Conozco el teorema discreto y los ejemplos del navegador y del cuaderno. No se cambia ni se entrena ningún modelo.

## Pregunta

Si el segundo canal puede ser una función del original y se tolera ambigüedad, ¿conviene repartir un mensaje breve en todos los bloques en lugar de identificar por completo 1 638 de ellos? ¿Ayuda a una imagen producida por un generador? El emisor conoce la escena original antes del ruido. El receptor solo ve las sumas, el paquete y, en la variante generativa, una propuesta ya cerrada. No es una prueba de que se pueda recuperar lo que nunca se midió.

## Predicciones

| Clave | Predicción |
| :--- | :--- |
| P1 | Los 169 índices de un campo entero de 9 bits se leerán bien con cada uno de los tres errores de radio uno. Dos originales cromáticos diferentes compartirán las primeras lecturas y la etiqueta cero para ambos diccionarios. |
| P2 | Para ambos diccionarios, el filtro robusto que permite abstenerse nunca elevará la suma de errores cuadrados de un bloque RGB frente a la media repetida proyectada, en las 20 escenas con ruido, y ante todas las perturbaciones del primer canal en las pruebas pequeñas. |
| P3 | En la media de 16 imágenes abiertas, el diccionario multiaxial con filtro reducirá el MSE de la media repetida en al menos el 20 % frente a consultar por bordes 1 638 bloques exactos en esa misma rama de G28. |
| P4 | En esas mismas 16 imágenes, el MSE medio del diccionario multiaxial con filtro será inferior al del diccionario axial con filtro. Ambas alternativas gastan lo mismo y contienen 169 palabras. |
| P5 | La proporción media de bloques RGB reconstruidos de forma exacta por la opción multiaxial filtrada sobre media repetida será menor que el 95 % en las 16 imágenes. |
| P6 | Al sustituir el detalle de intensidad de la propuesta de Base protegida proyectada por el del mensaje multiaxial filtrado en el emisor, el MSE medio de las 16 imágenes y dos semillas será menor que el de la misma propuesta proyectada sin mensaje, pero al menos un bloque empeorará. |
| P7 | Sin el filtro del emisor habrá por lo menos un bloque RGB cuyo error cuadrático aumente frente a la media proyectada en las 20 escenas. El filtro no se atribuye a los generadores. |

## Material y decisión

Se usa exactamente el examen comprometido de G28 sin entrenar ni elegir parámetros a partir de resultados. Veinte escenas de 256×256, 16 recursos abiertos en estratos 8, 4 y 4 y cuatro cartas aparte. Un bloque consta de cuatro píxeles RGB. La primera lectura de cada color tiene error entero de radio 1. El nuevo canal tiene un solo campo de 9 bits por posición RGB, separado de la suma, con error de radio 1. La etiqueta j se manda como 3j+1. Se cobran 147 456 bits extra y se reservan otros 1 606 de relleno hasta igualar los 149 062 de G28. Las reglas son públicas y fijas. No se necesita transmitir tablas aprendidas. Se declaran las diferencias entre arquitecturas de sensor y el coste del emisor.

Las palabras son patrones acromáticos de media nula. Usamos las tres filas no constantes de la base de signos de Haar de un cuadro 2×2. El diccionario multiaxial contiene cero, 26 orientaciones con coordenadas en {−1,0,1} distintas del origen por 6 escalas de 2, 5, 11, 23, 47 y 95, y seis palabras axiales en cada una de las dos escalas 1 y 128. El axial usa cero y las seis direcciones axiales en las amplitudes 1 a 16 y 18, 20, 23, 26, 29, 33, 39, 47, 57, 72, 95 y 128. Se elige la palabra por error cuadrático antes de saturación respecto al original centrado por canal. En empates gana el índice menor con cero primero.

La primera salida añade esa palabra a la media repetida, recorta y usa la proyección entera de G28. En la versión protegida el emisor simula las tres sumas recibidas por canal y solo conserva la palabra si la suma por colores de los máximos de incremento de SSE es no positiva. En otro caso emite cero. La segunda salida toma el resultado protegido de Base ya proyectado, conserva el color residual de cada píxel y la media, sustituye la parte acromática centrada por la palabra recibida, recorta y proyecta. Se compara contra sus controles de G28 sin mezclar paquetes de respuestas. Ambos receptores se ejecutarán con las respuestas cerradas sin acceso al original. Calificación separada con la referencia íntegra.

Se fijarán los programas y los diccionarios por huella antes de usar el emisor en el examen y se cerrarán salidas antes de puntuar. Las diferencias serán pareadas por escena, promediando las semillas cuando corresponda, con 10 000 remuestreos por estratos y semilla 311582. Se informarán MSE, MAE, exactitud por bloque, coste y daños incluso si los efectos son contrarios a la apuesta. La evaluación de las fotografías depende del cierre del protocolo principal. No se publicarán fotos personales ni pesos.
