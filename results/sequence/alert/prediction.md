# Predicción sellada G33A · Una biblioteca que agota sus opciones

15/12/2026. Análisis complementario del mapa de dispersión de la propuesta adaptativa de G33. Se propone después de ver las veinte fotografías de G33 calificadas. Las imágenes, señales de entrada, precios, calendario, programas y decisiones de G34 no cambian. Se analizará exclusivamente la rama de control adaptativa G33 que ya está prevista en G34, sin interferir con el canal de dos rondas. No se usarán las fotografías o puntuaciones nuevas antes de cerrar los mapas. El emisor principal de G34 está trabajando. Esta es una evaluación secundaria sobre las mismas ochenta fotografías previstas, no una nueva colección de ochenta ejemplos.

## Pregunta

Si el catálogo coincide porque se quedó sin alternativas, ¿podemos dar una mejor alerta usando también cuánto se apartó del punto de partida? El objetivo es reducir el error medio de los bloques aceptados a la misma cobertura y sin pedir nuevos datos. No se cambiará ni un píxel.

## Lo conocido

En la tabla de cobertura de G33, el 10 % más bajo de dispersión de adaptive, con desempate por posición, dio MSE 205,03709, peor que usar toda la foto, 56,54916. Se comprobó de nuevo desde los RGB. En las veinte fotos, la media de ese subconjunto fue peor que la media individual. En 34 377 de 327 680 posiciones la dispersión fue cero y en 34 260 de ellas el error real fue positivo. Esos resultados motivan la pregunta. Aún no se ha probado la regla nueva.

## Predicciones

| Clave | Predicción |
| :--- | :--- |
| P1 | Control. La reconstrucción repetida del receptor adaptativo coincidirá exactamente con la rama adaptive del examen por cada imagen incluida. A cobertura completa, el MSE será el mismo para todas las ordenaciones. |
| P2 | Con los 1 638 bloques de menor dispersión posterior y desempate por posición, el MSE medio de las fotos nuevas será mayor que el de usar todas las posiciones. |
| P3 | Con 1 638 bloques por imagen, ordenar por dispersión más desplazamiento reducirá en al menos un 30 % el MSE medio frente a ordenar por dispersión sola. El límite inferior del intervalo emparejado será positivo. |
| P4 | A la misma cobertura, la nueva regla tendrá un MSE medio menor que elegir los primeros 1 638 de una permutación aleatoria independiente. |
| P5 | En al menos una escena la regla de dispersión más desplazamiento dará más error en los 1 638 bloques aceptados que la selección por baja variación de las sumas vecinas. |
| P6 | A cobertura del 50 %, la nueva regla reducirá en al menos un 10 % el MSE medio frente a ordenar por dispersión sola. |

## Decisión y cálculo

Sea p la propuesta entera de contexto disponible al receptor antes de preguntar. Sea D una discrepancia en el catálogo de un bloque entre las que sobrevivieron a las preguntas. El promedio uniforme se toma sobre las entradas, con sus multiplicidades. Se comparan U igual a E de la norma cuadrada de D menos la norma cuadrada de su media, M igual a E de la norma cuadrada de D y L igual a la norma cuadrada de su media. La identidad M = U + L evita elegir un factor de ponderación. No se usan errores reales para calcular estas magnitudes. M mide la distancia media a la propuesta inicial dentro del catálogo. No es la probabilidad de acertar ni implica recuperación. Los otros controles son el orden de energía de las sumas vecinas de menor a mayor y una permutación con semilla named_seed("alert",id). Se calcula también la versión con desempate aleatorio compartido entre U, M, L y la energía como comprobación de sensibilidad.

La clasificación ordena ascendentemente con desempate principal por posición. Se aceptan por foto 1 638, 4 096, 8 192, 12 288, 14 745 o 16 384 posiciones. Se informan las seis coberturas, los errores entre lo aceptado y el coste de abstenerse. No se iguala dejar una región sin respuesta a resolverla. Se publican las huellas de los mapas antes de abrir puntuaciones del nuevo lote. Se usará la partición válida de G34 y su remuestreo por imagen dentro de cada grupo con idénticas 100 000 réplicas y semilla 34261215. Se informa R(A,B)=100(1−media del error cuadrático de A / media del error cuadrático de B) con percentiles 2,5 y 97,5. Si un denominador fuese cero, el cociente se declara sin definir. El contraste primario es P3. El resto es diagnóstico. No se ajustarán reglas con el ensayo nuevo.
