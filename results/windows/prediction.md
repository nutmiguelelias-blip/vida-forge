# Predicción sellada G28 · Generación desde texto y lectura parcial

15/12/2026. Antes de usar el nuevo texto o las semillas y antes de generar los casos condicionados. Se conocen las salidas anteriores de otro prompt, otro examen y otra semilla. Se solicita ver si una guía por cantidad de originales compatibles aporta información útil.

## Pregunta

¿La ley de ventanas ayuda a producir o conservar detalle si se distingue el generador del posprocesado y del acceso a una lectura adicional? No se juzga como error dejar de adivinar una clave que el generador no recibió.

## Lo que ya se sabía

La ley de ventanas de Vida en Lean, el inversor de ruido y las mediciones piloto descritas en BASE-RESULTS.md y en el expediente de P27. El tablero apareció antes en una corrida de texto diferente. Se conservan los dos adaptadores de rango cuatro de entrenamientos previos, sin nuevos ajustes sobre la prueba.

## Predicciones

| Clave | Predicción |
| :--- | :--- |
| P1 | Control. Dos diagonales binarias con firma C=(2,1,1) no se podrán distinguir sin un dato más. Una lectura adicional noiseless de un bit basta en todos esos casos. |
| P2 | En 6 textos de igual contenido con semillas distintas, ninguna de las 4 variantes nativas obtendrá a la vez las cinco restricciones geométricas y de texto en las seis salidas. |
| P3 | En al menos 3 de las 6 salidas congeladas será detectable repetición o ausencia de matriz en vez de celdas aleatorias. |
| P4 | En la corrección de fotografías, al menos el 90 % de los casos reducirá el error cuadrático medio al imponer consistencia con las sumas medidas frente a los mismos candidatos sin corregir. |
| P5 | A igual presupuesto de segundas mediciones, pedir las posiciones de mayor carga local por sí sola no reducirá el error cuadrático medio al menos un 10 % más que pedirlas al azar. |
| P6 | En el promedio de fotografías e inicializaciones, una guía que incorpore la variación espacial observada reducirá el error cuadrático medio al menos un 10 % respecto al azar con idéntico número de mediciones extra. |
| P7 | Control. Una medición adicional óptima de la ley, con ruido de radio uno en ambas lecturas, recuperará el 100 % de los bloques consultados en las zonas del ensayo que cumplan el modelo. |

## Predicción principal

Mi apuesta es que contar las posibilidades es especialmente útil para no confundir fidelidad y plausibilidad. Es posible que sea peor señal de prioridad que una estimación del detalle. Conservaré el resultado contrario si aparece.

## Material

Generación de texto, imagen de 256×256. Seis semillas 550319, 765031, 212845, 974113, 328901, 481109. Texto idéntico en inglés. A flat square black-and-white optical test chart on matte white paper, straight-on, clean borders. In the upper left a square matrix of 16 by 16 independently random black or white cells. In the upper right a Siemens star of exactly 72 alternating black-and-white line pairs with a small black plus sign on a white disk at the center. Lower left the six sharp printed characters VIDA42 and an isolated slanted black edge. Lower right two targets with thin diagonal black and white stripes, one forward slash and one backslash. Crisp scientific printing, no other writing.

Modelos BFL FLUX.2 Klein 4B (4 pasos) y Klein Base 4B congelado, simple y protegido (50 pasos, misma realización inicial, guía 4). Comparaciones directas de adaptadores al mismo coste. Sin comparar como igualdad de coste las dos arquitecturas. Para la segunda tarea, fotografías CC0 nuevas y patrones de prueba que no se usaron para ajustar la red. El manifiesto, grupos, límites, reglas de lectura y código de evaluación se fijarán antes de abrir los resultados generativos y calificar. Entradas de resolución reducida por suma de bloques con error entero. El presupuesto principal de lecturas suplementarias será 10 % de bloques redondeado hacia abajo. Se compararán aleatorio, carga sola, variación local sin carga y combinación a igualdad de bytes. El coste del mapa será el mismo. No se ajustará con las escenas finales. No se publican pesos ni fotos personales.

## Cómo decidir

Ejecutar generadores reales en local de manera serial, calcular diferencias pareadas y remuestrear escenas de prueba, no píxeles. Informar métricas separadas por etapa y de los empates, costes y fallos. Si algún generador no puede ejecutarse, declararlo e informar el subconjunto. Sin alegar prioridad, opinión humana ni validación física.
