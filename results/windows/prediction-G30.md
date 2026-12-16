# Predicción sellada G30 · Cuánto importa el redondeo de la señal

15/12/2026. Suplemento de la revisión metodológica de G28 y G29. No se han visto las fuentes reservadas de las veinte lecturas ni las salidas generativas de G28. Las entradas de prueba ya están fijadas. Los resultados del ejemplo público del navegador y del cuaderno son conocidos y no entran aquí.

## Pregunta

El codificador visual recibe una imagen bicúbica hecha a partir del promedio entero redondeado. En G28 la guía de volumen se calcula con las sumas completas, incluidos los residuos que el redondeo descarta. ¿Cuánto cambia la guía al igualar explícitamente el detalle accesible a esa imagen antes de interpolar? ¿Se distingue la guía de controles simples bien alineados?

## Predicciones

| Clave | Predicción |
| :--- | :--- |
| P1 | En el promedio de las veinte escenas, la diferencia absoluta media de las ganancias de volumen originales y las de volumen con sumas redondeadas será menor que 0,01 en escala 0 a 1. |
| P2 | Al menos el 80 % en promedio de las 1 638 posiciones de volumen de G28 seguirá seleccionado al recalcular las prioridades con sumas redondeadas, en esas veinte escenas. |
| P3 | Sobre 16 fotos, Base protegida, dos semillas y el mismo coste de nuevas mediciones, la diferencia absoluta entre el MSE medio al pedir por volumen original y por volumen redondeado será inferior al 1 % del MSE medio proyectado sin respuesta. |
| P4 | En 16 fotos con la primera semilla de Base protegida, el cambio absoluto del MSE nativo medio de guiar con volumen completo a guiar con volumen redondeado será menor que el 1 % del MSE medio relativo a la guía completa. |
| P5 | En las mismas fotos y semilla, guiar con H completo no reducirá el MSE nativo medio en un 5 % o más frente a una guía de rango según cercanía cuadrática al gris medio. |

## Condiciones y límites

El volumen redondeado usa y prima igual a cuatro veces la media recibida redondeada al entero par en empates y recortada al intervalo de 0 a 255. La señal de cercanía a gris es la media del negativo de las distancias cuadráticas de y/4 a 127,5 entre canales. El tercer control explora la energía de variación ya definida. Se agregan los campos a la malla de dieciséis por dieciséis mediante promedios y se usan los mismos rangos medios en empates y la misma ganancia media de 0,25 que en G28. Las ganancias son menores en posiciones de rango alto. Se informan siempre los tres contrastes, la cobertura, los costes y resultados negativos.

Se prepara una máscara suplementaria por volumen redondeado antes del cierre de peticiones con el ruido del original de G28. Las tres trayectorias adicionales son un ensayo independiente con la primera semilla nominal 708093 para cada una de las veinte escenas, los mismos seis pasos, anclas y pesos protegidos del grupo original. Los contrastes P4 y P5 son diferencias entre medias por escena, divididas por el MSE de H completo y del control gris, respectivamente. Si el tiempo de cómputo impide completar el bloque se informa como no medido. El protocolo principal tiene prioridad. No se cambia la selección de ninguna prueba anterior.
