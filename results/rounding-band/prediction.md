# R38 · ¿Cuándo es imposible corregir la suma sin arriesgarse?

16 de diciembre de 2026. Control exploratorio posterior a R37, sin modificar aquel método. Se conocen sus 13 tablas sobre las mismas 16 fotos, las cuatro cartas y el resultado de enumeración con máximo M de 1 a 3. Un caso buscado después de esa enumeración mostró el fallo de la híbrida de R37. Con M=5, p=(2,2,2,2) y lectura 14 hay 240 originales compatibles. La salida (4,4,4,3) satisface la lectura y tiene peor incremento de SSE igual a −1. La híbrida devuelve (3,3,3,3), fuera de la banda. Se conoce ese control.

## Criterio previo

La suma de las cuatro intensidades de un canal admite un error entero de −1 a 1. El dominio es el cubo de enteros de 0 a M. Se busca minimizar el peor incremento de pérdida de la salida respecto a la propuesta p, donde la verdad puede ser cualquier original compatible. Esta vez se calcula también el mínimo sujeto a que la propia salida sea compatible.

Se usa el redondeo común de R37 con magnitud superior en empates. Cuando cumple la lectura se mantiene. Si no, se orienta el problema como subida mediante reflexión para las bajadas. La salida orientada b de R37 queda una unidad por debajo del extremo inferior. Sea d el mínimo entre la menor entrada de b y el margen desde su mayor entrada hasta M. Se propone sumar una unidad a la casilla menor si el primer valor no supera al segundo. En otro caso, se suma una unidad a todas salvo la mayor. Los empates de índice se resuelven por el primero. Después se deshace la reflexión. Esta es la salida obligatoria. La salida prudente solo acepta la obligatoria cuando el incremento máximo es no positivo. De lo contrario conserva la salida común de R37.

## Predicciones

| Clave | Predicción |
| :--- | :--- |
| P1 | En cada discrepancia, el óptimo sujeto a la lectura será el incremento máximo de b más 1 + 2d. Si b cumple la lectura no cambiará el óptimo. En los dominios M=1 a 6 no habrá fallos por enumeración de propuestas ordenadas, todas las lecturas, todas las salidas compatibles y todos los originales compatibles. |
| P2 | La regla prudente será compatible siempre que exista alguna salida compatible con incremento máximo no positivo en los mismos dominios pequeños. La híbrida anterior perderá al menos un caso en M=5. Es un control conocido. |
| P3 | En las veinte escenas, trece métodos y dos semillas, no se observará un aumento de SSE de la salida prudente frente al inicio en ningún grupo de canal. Toda lectura satisfecha por la híbrida de R37 se satisfará también con la regla prudente. |
| P4 | En las dieciséis fotos de Base protegida, la regla prudente bajará como mínimo 0,5 puntos porcentuales la tasa de incompatibilidad respecto al 16,26759 % de la híbrida de R37. |
| P5 | La diferencia absoluta entre los dos MSE medios de la predicción P4 será menor que el 1 % del MSE de la híbrida de R37. |
| P6 | La versión obligatoria cumplirá todas las sumas de las 16 fotos de Base protegida pero aumentará la pérdida de al menos un grupo de canal frente al inicio. |

## Análisis

R37 cerró sus decisiones y se calificó antes de este suplemento. Se usará la misma unidad por escena, igual remuestreo y el mismo comparador por defecto, la híbrida de R37. Se añaden el redondeo común, la proyección habitual y la proyección anterior filtrada como controles ya conocidos. Se distinguirán grupos incompatibles, pérdidas de píxel aislado, pérdida de bloque y cotas. El programa que decide solo recibe la propuesta y las sumas. Esta investigación no solicita nuevas lecturas ni generaciones. Se informarán también los resultados negativos. La enumeración ordena p por simetría de la función objetivo y mantiene todos los órdenes de x y de la salida. Se estudiará una prueba general para cuatro coordenadas sin atribuir prioridad mundial.
