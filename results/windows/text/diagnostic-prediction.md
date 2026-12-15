# T36 · Diagnóstico posterior de las lecturas de texto y de la cruz

15/12/2026. Este análisis es retrospectivo. Ya se conocen las 30 salidas de texto y sus 30 redibujos de G28. En todos los casos nativos de las cuatro ramas Klein se vieron formas de cruz y textos a simple vista, a menudo fuera de los rectángulos registrados. El lector fijo solo aceptó 7 textos de 24 y ninguna cruz. Los 30 redibujos pasaron los cinco controles y se vieron restos de tinta en zonas no sobrescritas. Los resultados originales y el examen condicionado siguen sin cambios. No se usará este análisis para escoger candidatos ni para puntuar los exámenes restantes.

## Pregunta

¿Qué ocurre si se localizan las letras y la cruz antes de leerlas? ¿Puede una zona que el lector no observa albergar una marca negra no solicitada?

## Predicciones

| Clave | Predicción |
| :--- | :--- |
| P1 | Control. El examen original conserva 7 aciertos de texto en 24 Klein y 0 cruces con el lector fijo. No se alterará el cierre público. |
| P2 | Al localizar un renglón antes de pasar un único recorte al mismo lector OCR se detectará literalmente VIDA42 en al menos 16 de las 24 propuestas Klein. |
| P3 | El localizador de cruz encontrará una candidata en al menos 18 de los 24 Klein. El criterio no basta para certificar una estrella de 72 pares. |
| P4 | Al menos 15 de los 30 redibujos tendrán un componente oscuro de 16 píxeles o más fuera de la unión de las zonas editables, a pesar de cumplir los cinco controles. |
| P5 | Sobre 24 cartas de control con una barra exterior añadida, el lector primario aceptará las 24 al igual que las 24 originales y el control suplementario de tinta rechazará los 24 casos con barra. |
| P6 | En 24 plantillas sin cruz sobre fondo blanco de la estrella y 24 con la cruz original, el nuevo detector localizará al menos 22 de 24 centros positivos con error euclídeo máximo de tres píxeles y devolverá como máximo dos falsos positivos en los negativos. |

## Criterios

Se usa el recorte inferior izquierdo de 128 por 128, componentes oscuros de ocho vecinos a umbral 128, agrupación por línea y un solo candidato por imagen sin comprobar la palabra al elegir el recorte. Se conserva el motor OCR, configuración de caracteres, ampliación cuatro veces y lectura de un renglón. Se compara después con VIDA42. En el cuadrante superior derecho se busca en el entorno de la estrella una estructura con cuatro brazos oscuros y fondo claro. Se publica el punto hallado y se separan colocación y conteo radial. El control exterior usa gris medio RGB estrictamente menor que 64 y ocho vecinos. Las 24 cartas usan semillas consecutivas 362621 a 362644, con controles de marca exterior, ausencia de cruz y etiqueta distinta. Se registra el resultado de la primera versión y no se reajustan umbrales con esas cifras. Este suplemento carece de muestra independiente de otra familia de instrucciones.
