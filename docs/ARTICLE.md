# ¿Qué se pierde al proteger un píxel?

**V.I.D.A. Forge · Estudio I · Restauración y generación controlada**

Miguel coordinó esta exploración como aficionado. Los modelos de IA ayudaron a escribir código, preparar y revisar las pruebas y documentar los resultados. Informe experimental del 15 de diciembre de 2026, sin arbitraje científico externo.

![Estrella de Siemens esquemática de 72 pares con una cruz central](figures/article/motivation-es.svg)

*Figura 1. Esta estrella ilustra la pregunta. Las cartas del primer ensayo tenían entre 12 y 24 pares y se generaron con otras semillas.*

### Resumen

Entrenamos dos redes idénticas para restaurar imágenes. Una recibió un coste adicional por empeorar los píxeles que un método clásico ya había reconstruido bien. Las comparamos en diez fotografías externas con ocho degradaciones por escena. Repetimos el contraste en veinte objetos de museo y cinco pares de entrenamientos.

**El error absoluto medio bajó un 12,74 % en las diez escenas y un 4,34 % en la réplica.** También disminuyeron las reparaciones. En el primer grupo aumentó la distancia perceptual LPIPS. Por tanto, la respuesta depende de qué pérdida se quiera evitar.

Estudiamos por separado una adaptación de la última capa de FLUX.2 Klein Base. La ventaja media en doce cartas con información parcial fue incierta. Una corrección geométrica sí acercó tres relojes a la hora solicitada, mediante un dibujo posterior a la generación.

[Versión en inglés](ARTICLE.en.md) · [PDF para imprimir](ARTICLE.es.pdf) · [Datos y código](https://github.com/nutmiguelelias-blip/vida-forge) · [Prueba interactiva](https://nutmiguelelias-blip.github.io/vida-forge/)

---

## 1. Cómo se puso a prueba la idea

Cada original de 192 × 192 recibió por separado desenfoque, movimiento, compresión JPEG, reducción 2×, ruido, cambio de exposición, pérdida de una zona y distorsión radial. El restaurador conocía el tipo de degradación y sus parámetros. Usamos RGB en [0,1] sin calibración de cámara. Los [operadores y parámetros](RESTORE.md) quedaron fijados.

| Original reservado | Desenfoque | Red con protección |
| --- | --- | --- |
| ![Referencia sintética](figures/article/chart-reference.png) | ![Lectura degradada](figures/article/chart-A.png) | ![Reconstrucción de D](figures/article/chart-D.png) |

*Figura 2. Primera carta por identificador, chart-000, con 23 pares. En la matriz de 256 celdas el lector acertó 183 y dejó 73 en blanco tras el desenfoque. Tras D acertó 256. E también acertó las 256. Se muestran los datos a 8 bits.*

### Qué distingue a las redes

El control clásico E usa una técnica fija según el operador. D0 y D son redes residuales de 16 707 parámetros. Comparten inicialización, 900 pasos de AdamW y lotes de ocho parches de 40 × 40. Se entrenaron con 64 escenas sintéticas. Otras 32 calibraron un estimador de error para elegir candidatos. Ninguna de nuestras redes se ajustó con las fotos del examen.

Sean a el error absoluto y e el error cuadrático medios de los tres canales de un píxel respecto del original. D0 minimiza la media de e. D minimiza la media de la expresión siguiente.

> L = e(D) + 4 · I[a(E) ≤ 0,025] · máx(0, e(D) − e(E))

El indicador vale uno si E ya ofrecía una buena aproximación. La verdad se usa durante entrenamiento y calificación. El predictor recibe lecturas con identificadores opacos y guarda las respuestas antes de compararlas con los originales. Los programas comparten equipo. Las huellas permiten comprobar cambios accidentales.

[Plan fijado](PROTOCOL.md) · [Huellas de entrada](../results/commitment.json) · [Cierre de respuestas](../results/prediction-lock.json)

---

## 2. Menos daño y menos reparaciones

En diez fotografías GB82 promediamos las ocho degradaciones dentro de cada escena. El **daño** cuenta píxeles cuyo error absoluto medio pasa de ≤ 0,025 con E a > 0,05 con el candidato. La **reparación** invierte estos límites. Ambos se dividen entre todos los píxeles, incluidos los que el evaluador dejaría sin certificar.

![Diferencias de error, daño y reparaciones de D frente a D0 en diez fotografías](figures/article/gb82-es.svg)

*Figura 3. D menos D0. Cada trazo parte del cero de su columna. Una caída en reparaciones cuenta en contra de D. El MAE está multiplicado por mil y las dos tasas se muestran en puntos porcentuales (pp).*

| Medida | D0 | D | Diferencia e intervalo del 95 % |
| --- | ---: | ---: | ---: |
| MAE | 0,018690 | 0,016308 | −0,002382 [−0,002877, −0,001928] |
| Daño | 0,3908 % | 0,1527 % | −0,2381 [−0,3589, −0,1271] pp |
| Reparación | 1,1047 % | 0,6388 % | −0,4659 [−0,7162, −0,2300] pp |
| LPIPS | 0,060866 | 0,062370 | +0,001504 [+0,000685, +0,002199] |

La hipótesis principal sobre daño se sostuvo en las diez escenas. En nueve hubo menos reparaciones. En ambas redes cambió cerca del 79,44 % de los píxeles de E. El contraste secundario de MAE favoreció a D en las diez. La distancia [LPIPS](https://arxiv.org/abs/1801.03924) con SqueezeNet, añadida después del examen, empeoró en nueve. Esta distancia compara características de una red. No se recogieron juicios de personas.

[Filas de las escenas](../results/exam-v1/rows.csv) · [Análisis perceptual](../results/exam-v1/perceptual.json) · [Revisión independiente](../review/INDEPENDENT.md)

---

## 3. Cuánto se conserva al cambiar la muestra

Elegimos otros veinte objetos del Smithsonian con licencia CC0. Había cuatro cestas, cuatro minerales, cuatro orquídeas, cuatro colchas y cuatro teteras. La réplica se diseñó después de conocer GB82 y mantuvo fijos el código de restauración y los umbrales. Incluyó la semilla inicial del primer ensayo y cuatro nuevas.

![Diferencia de MAE medio por semilla de entrenamiento en la réplica](figures/article/seeds-es.svg)

*Figura 4. D menos D0 para cada pareja de entrenamientos. La semilla del primer ensayo, 770013, produjo la mayor caída. La semilla 845210 elevó el error.*

| Medida | D0 | D | Diferencia e intervalo del 95 % |
| --- | ---: | ---: | ---: |
| MAE | 0,019323 | 0,018484 | −0,000839 [−0,001009, −0,000674] |
| Daño | 1,2976 % | 1,0281 % | −0,2695 [−0,3701, −0,1777] pp |
| Reparación | 1,3031 % | 0,8123 % | −0,4909 [−0,5510, −0,4316] pp |

El MAE disminuyó en 19 de 20 objetos. El daño cayó en los 20 y las reparaciones también. En términos relativos hubo un 20,77 % menos de daño y un 37,67 % menos de reparaciones. La exposición fue la única degradación donde el MAE promedio empeoró al reunir las cinco semillas (+0,000306).

### Cuánta incertidumbre queda

Ambos estudios usan diferencias pareadas por original y 10 000 remuestreos de escenas. En la réplica promediamos primero las ocho degradaciones y cinco semillas dentro de cada objeto y remuestreamos dentro de cada categoría. Los intervalos percentiles son descriptivos. No corrigen comparaciones múltiples ni recogen el efecto de elegir otros temas o nuevas semillas.

[Diseño de réplica](REPLICATION.md) · [Procedencia](../data/museum.json) · [1 600 filas](../results/museum/rows.csv) · [Efectos por grupo](../results/museum/report.json)

---

## 4. Qué consigue una corrección localizada

En GB82 comparamos el control E con la selección de una imagen entera B y una selección por regiones C. B y C usaron las mismas cuatro propuestas clásicas. C admite hasta tres cambios si disminuye el error estimado y no aumenta el exceso previsto al simular otra vez la medición. La comparación principal C menos E en MAE dio −0,000541 [−0,001559, +0,000578]. El intervalo abarca ambos signos. Frente a B, C dio +0,000355 [−0,000582, +0,001306].

### Un caso con una respuesta conocida

En una batería aparte se ejecutaron 18 encargos de 384 × 384 con FLUX.2 Klein 4B de Black Forest Labs a cuatro pasos. Tres pidieron las 10:37. Desde las doce, en sentido horario, las manecillas debían estar a 318,5° y 222°. El sistema detectó el centro y redibujó las agujas dentro de una región limitada.

| Generación inicial | Corrección geométrica |
| --- | --- |
| ![Reloj original de la semilla 12583](figures/clock-12583.png) | ![Reloj tras redibujar las manecillas](figures/clock-12583-after.png) |

*Figura 5. Semilla 12583. El error de la aguja larga bajó de 162,35° a 1,14° según el segundo lector. Junto al número dos queda un trazo residual. La hora y el acabado visual son criterios diferentes.*

En los tres relojes las seis desviaciones finales fueron menores de 2,24°. En los libros, el lector identificó uno de diez códigos antes y ocho de diez después en la única escena con diez lomos detectados. Las otras dos se conservaron sin intervención. En un cartel con un patrón conocido, reponer la referencia corrigió 118 bits erróneos en una salida. Las otras dos ya tenían los 256 bits correctos.

[Registro de los 18 casos](../results/generation.json) · [Controles del reloj](../results/clock-control.json) · [Ejemplos y créditos](figures/README.md)

---

## 5. ¿Aprendió el generador a conservar?

Adaptamos la proyección final de [FLUX.2 Klein Base 4B](https://huggingface.co/black-forest-labs/FLUX.2-klein-base-4B) mediante dos matrices de rango bajo. Cada variante sumó 12 800 parámetros y recibió 240 pasos sobre 16 cartas sintéticas. El modelo original quedó intacto. El ajuste simple minimizó el error cuadrático de la velocidad que estima el modelo. El protegido añadió una penalización por empeorar el cuarto de posiciones internas mejor predichas inicialmente.

En el examen se entregó una versión con ruido de la representación interna de doce cartas adicionales. Se probaron tres niveles por carta y se promediaron dentro de cada original. Esta tarea aporta parte de la respuesta. La tabla muestra daño y reparación respecto de la salida congelada.

| Modelo | MAE RGB | SSIM | MSE de velocidad | Daño | Reparación |
| --- | ---: | ---: | ---: | ---: | ---: |
| Congelado | 0,146489 | 0,662128 | 0,389045 | — | — |
| Simple | 0,145666 | 0,664456 | 0,381704 | 0,312 % | 0,446 % |
| Protegido | 0,145642 | 0,664654 | 0,382130 | 0,191 % | 0,279 % |

La diferencia primaria de MAE entre protegido y simple fue −0,000024 [−0,000366, +0,000266]. Mejoró en cinco cartas y empeoró en siete. Tanto daño como reparaciones disminuyeron en las doce. El MSE de velocidad subió 0,000426. La ventaja media en fidelidad RGB sigue sin resolverse.

| Base congelada | Ajuste simple | Ajuste protegido |
| --- | --- | --- |
| ![Base con ruido inicial común](figures/base-frozen.png) | ![Ajuste simple con el mismo ruido](figures/base-plain.png) | ![Ajuste protegido con el mismo ruido](figures/base-protected.png) |

*Figura 6. Una descripción desde ruido, 50 pasos y semilla 412906. Se pidieron celdas aleatorias. Las tres respuestas muestran un tablero regular. No se distingue el código de seis caracteres. Es un caso exploratorio y no había una matriz secreta que adivinar.*

[Ensayo fijado](BASE-PROTOCOL.md) · [Resultados parciales](../results/head/report.json) · [Diagnóstico del tablero](BASE-RESULTS.md)

---

## 6. El momento de decir «no sé»

Para una cámara que promedia cuadros de 2 × 2, cambiar una diagonal por la otra puede dejar la misma medida. Construimos ocho parejas con esa propiedad. Dadas la media repetida z y una diferencia d de media cero en cada cuadro, los originales son z + d y z − d. Cada componente de d vale +1/8 o −1/8. Para cualquier respuesta fija g se cumple la identidad siguiente.

> [MSE(g, z + d) + MSE(g, z − d)] / 2 = MSE(g, z) + 1/64

![Dos diagonales distintas producen la misma media](figures/article/twins-es.svg)

*Figura 7. Ejemplo de un canal. Ambos bloques promedian 4/8. El menor error cuadrático medio entre los dos casos es 1/64. Una respuesta puede acertar uno por casualidad.*

En las parejas, el control de media repetida alcanzó 0,015625. D obtuvo 0,026406 y D0 obtuvo 0,025805. El indicador empírico de riesgo de ambas redes se abstuvo en el 0 % de los píxeles. Un criterio separado, basado en todos los valores compatibles y una tolerancia de 0,1, rechazó certificar el detalle en el 100 %. La confianza del estimador falló precisamente cuando faltaba información.

### ¿Cambiaría la conclusión en una foto histórica?

En una prueba individual con Earthrise, la distancia LPIPS bajó de 0,0830 a 0,0430 al restaurar con Klein rápido. El MAE subió de 0,00577 a 0,00866. Un enfoque clásico obtuvo 0,00553. Una sola imagen no permite generalizar. Para archivo, conviene conservar el original, identificar cada intervención y exigir pruebas adicionales antes de atribuir un detalle a la escena histórica.

[Parejas ambiguas](../results/exam-v1/twins.csv) · [Mediciones del caso histórico](../results/generation.json) · [Límites del evaluador](EVALUATOR.md)

---

## 7. Cómo comprobar o refutar el resultado

El primer examen contiene 288 observaciones. Veinticuatro cartas, diez fotos y un original de la NASA recibieron ocho degradaciones. Se añadieron ocho lecturas compartidas por parejas distintas. Las 1 680 filas ordinarias y los controles ambiguos se publican por separado. Las cartas se parecen a los patrones de entrenamiento. Ningún recorte adicional cuenta como fotografía independiente.

**Propuesta de refutación.** Congela dos redes con la misma inicialización y cambia únicamente la pérdida. Usa nuevas escenas, separa por original y registra antes qué umbrales definen daño y reparación. Publica ambos junto con MAE y cobertura, incluso si empeoran. Si D aumenta el daño o pierde su ventaja de MAE, quedará delimitado el alcance del resultado. Añade pruebas perceptuales a ciegas si la pregunta es qué resultado prefiere una persona.

### Material y revisión

El [revisor de esta sesión](../review/INDEPENDENT.md), otro agente de IA, recalculó los contrastes del primer examen a partir de las filas. Esto aporta una comprobación de cálculo dentro del proyecto. No hubo revisión humana externa. Una semilla revelada sirve para repetir la prueba y debe cambiarse para un examen nuevo.

Los [registros de ejecución](RUNS.md) separan cálculo compartido, evaluación y entrenamiento. Las 18 inferencias rápidas sumaron 1 370,73 s sin el texto compartido. La generación Base de tres variantes ocupó 3 189,75 s en conjunto. Ambas usaron una GTX 1650. Difieren resolución y pasos. No medimos consumo eléctrico. La [ficha técnica](MODEL_CARD.md) delimita componentes, licencias y usos. MIT cubre el código propio. Las referencias externas y los modelos conservan sus condiciones.

### Trabajos que permiten situar la prueba

El compromiso entre apariencia y distorsión está estudiado por [Blau y Michaeli](https://arxiv.org/abs/1711.06077). [Zhang y colaboradores](https://arxiv.org/abs/1801.03924) desarrollaron LPIPS. [Geifman y El-Yaniv](https://arxiv.org/abs/1705.08500) estudian el riesgo cuando se permite abstenerse. [Wang, Yu y Zhang](https://arxiv.org/abs/2212.00490) separan componentes determinados y ambiguos en restauración. La adaptación se inspira en [Hu y colaboradores](https://arxiv.org/abs/2106.09685). Este estudio compara una penalización concreta y sus fallos. No se atribuye prioridad sobre esas líneas de investigación.

[Código de las figuras](../scripts/article_figures.py) · [Recalcular el examen](../review/recalculate.py) · [Origen de las imágenes](DATA.md) · [Continuación del protocolo](WINDOW-PROTOCOL.md)
