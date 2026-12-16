# Predicción sellada G29 · ¿Cuánto podría equivocarme y dónde conviene volver a medir?

15/12/2026. Ensayo suplementario de G28, antes de examinar cualquier salida de generación o referencia oculta. Los resultados de G28 se conservarán con su definición original. El suplemento usa los mismos sensores y escenas, sin modificar el presupuesto por política ni sumar respuestas de dos políticas distintas.

## Pregunta

Para una posición de tres cuádruplas y dos propuestas ya proyectadas, calcularemos el peor error cuadrático total que podrían sufrir ambas frente a un único original compatible con la primera lectura. Si se eligen las posiciones de mayor daño posible para una segunda lectura, ¿qué cambia? En paralelo se probará una regla que acepta la corrección de una cuádrupla completa solo si no incrementa su suma de errores cuadrados ante ningún original compatible.

## Lo que ya se sabía

El modelo discreto, el corrector y el protocolo de G28. En controles artificiales el lector de formato fijo confundió 32 de 32 copias giradas con matrices aceptables y no confirmó la estrella al desplazar 2 píxeles. Ningún resultado generativo de G28 ni referencia reservada se vio para fijar este ensayo. En G28 están predichas las ramas y los costes originales.

## Predicciones

| Clave | Predicción |
| :--- | :--- |
| P1 | En dominios pequeños con M=1,2,3 y ruido en la suma de radio 1, el máximo exacto de la pérdida media de dos candidatos será igual al máximo por enumeración en el 100 % de las pruebas, incluidas las sumas extremas. |
| P2 | Elegir los k mayores máximos locales minimiza el peor error conjunto restante con preguntas por posición, independencia entre posiciones, respuestas exactas y coste fijo por posición. En al menos 100 escenas pequeñas, ninguna selección de k por fuerza bruta tendrá peor caso estrictamente inferior. |
| P3 | En las 16 fotografías y dos semillas de Base protegida, esta selección reducirá el peor error compatible o lo mantendrá frente a las seis políticas primarias, pero tendrá mayor MSE observado en promedio por escena que la variación local. |
| P4 | Para la misma rama, la regla que acepta la proyección entera por cuádrupla solo si el daño máximo certificado es no positivo no empeorará el error cuadrático de ninguna cuádrupla. En cambio habrá al menos una cuádrupla que sí empeore por el redondeo de la proyección habitual. |
| P5 | En una calibración adicional con 40 plantillas nuevas, el lector con búsqueda espacial local detectará la estrella de 72 pares y la cruz en al menos 36 de 40 desplazamientos enteros de hasta 5 píxeles, y confirmará a lo sumo una de 40 estrellas con 71 o 73 pares. |
| P6 | Un detector de simetría rechazará al menos 38 de 40 matrices de media vuelta y aceptará al menos 38 de 40 matrices independientes centradas. El filtro no podrá certificar azar frente a toda dependencia posible. |

## Material y reglas de decisión

Errores SSE de bloques con unidades de 0 a 255. Lecturas de 10 bits y respuestas de 27 bits por canal de posición, con ruido independiente acotado, canal circular de G28. La rama primaria usa Base protegida. La política suplementaria sustituye 1 638 posiciones en las mismas dos proyecciones, con una máscara común y 149 062 bits extra. Se comparan MSE medio por escena y cota de peor caso, por separado. Para las pruebas pequeñas se usa la semilla 602917. Para lectores se usarán plantillas con semillas 387102 a 387141 nunca ensayadas. Si un lector no cumple sus controles se explicará el fallo. No se modificará la lectura inicial de formato fijo que también se informará.

## Alcance

Se trata de una comprobación de incertidumbre discreta, sin atribuir probabilidades fotográficas al espacio compatible y sin alegar novedad. Las conclusiones se registrarán fuera de este archivo.
