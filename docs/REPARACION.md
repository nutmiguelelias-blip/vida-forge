# ¿Cuándo es seguro corregir?

**V.I.D.A. Forge · Estudio IV · Una lectura, cuatro píxeles y dos decisiones**

Miguel coordinó el proyecto como aficionado. Modelos de IA ayudaron con el código, las pruebas y la redacción. 16 de diciembre de 2026. Investigación experimental sin arbitraje externo.

### La pregunta

Un sensor suma cuatro intensidades. Su lectura puede fallar por una unidad. Queremos ajustar un dibujo digital con la certeza de que, para cualquier original que explique la lectura, el error cuadrático del grupo nunca aumentará. A veces pedir además que el dibujo final respete la lectura hace imposible esa garantía.

> Encontramos una regla exacta para decidir cuándo ambas exigencias son compatibles. En la situación de conflicto, el coste adicional en el peor caso es 1 + 2d.

La distancia d se mide desde la casilla de la solución libre que queda más cerca del negro o el blanco. El coste se expresa en suma de cuadrados. El resultado se aplica a cuatro valores enteros de un mismo canal y a una suma con error entero de hasta uno. Está [formalizado en Lean](../formal/RoundPlan.lean).

### ¿Ayudó en fotografías?

Volvimos a calificar 16 fotos ya estudiadas con FLUX.2 Klein Base y el adaptador protegido. La regla prudente redujo el error cuadrático medio un **9,55 %** frente al filtro protector anterior y un **0,22 %** frente a la proyección entera habitual. El 15,10 % de los grupos siguió fuera de la banda permitida. Otro método clásico logró menor error medio.

La corrección usa mediciones que ya existían. No se hizo otra generación, no se pidió otro dato y no se ajustaron los pesos. La comparación es retrospectiva. El teorema protege el grupo. Un píxel individual puede empeorar.

[Probar las cuatro casillas](https://nutmiguelelias-blip.github.io/vida-forge/web/redondeo.html) · [English](REPARACION.en.md) · [PDF](REPARACION.es.pdf) · [Cálculos y fuentes](REPARACION-REPLAY.md)

---

## 1. La sorpresa de los cuatro doses

La propuesta inicial tiene cuatro casillas con valor 2 en una escala de 0 a 5. Suma 8. El sensor indica 14. Hay 240 dibujos que pueden explicar esa lectura porque la suma verdadera admite 13, 14 o 15.

![Cuatro decisiones para la lectura 14](figures/round/sum14-es.svg)

*Figura 1. El máximo es el peor aumento del error respecto al inicio entre los 240 originales. Una cifra negativa garantiza menos error incluso en el caso más desfavorable.*

Sumar uno a cada casilla da cuatro treses. Ayuda a los 240 originales, pero suma 12. Para llegar a 13 podríamos subir el primer 3 a 4. Ese paso perjudica a seis originales frente al inicio. En cambio, dejar ese 3 quieto y subir los otros tres da 15 y mejora los 240 originales.

Para el original (0, 3, 5, 5) el error inicial es 23. La respuesta de suma 13 lo sube a 24. La de suma 15 lo baja a 12. Otros originales pueden tener otra ganancia. Los dos arreglos respetan la lectura.

El óptimo libre tiene máximo −6. La distancia de 3 al blanco, que aquí vale 5, es dos. El coste de exigir una suma válida es cinco.

> −6 + (1 + 2 × 2) = −1.

La [demostración](https://nutmiguelelias-blip.github.io/vida-forge/web/redondeo.html?example=14) permite probar los 240 casos. La prueba en Lean elige otra de las cuatro posiciones empatadas para conservar el 3.

---

## 2. Una lectura que conviene dejar pendiente

Ahora las cuatro casillas valen 4 en una escala de 0 a 255. La lectura es 18. El original puede sumar 17, 18 o 19. La propuesta suma 16. Aumentar en una unidad la primera casilla parece natural. ¿Cuándo perjudica?

Si la primera intensidad verdadera es a, el cambio de error es (5 − a)² − (4 − a)², que equivale a 9 − 2a. Es positivo cuando a está entre cero y cuatro.

![Número de originales por valor de la primera casilla](figures/round/sum18-es.svg)

*Figura 2. Para cada suma s y un valor a entre 0 y s, las otras tres posiciones admiten (s − a + 2)(s − a + 1)/2 repartos. Se suman los recuentos de las tres sumas. No se supone una distribución fotográfica uniforme.*

**Esa corrección perjudica a 2 315 de los 4 010 originales posibles.** El mejor máximo sin imponer la suma es cero. La fórmula da un coste de 1 + 2 × 4 = 9. Cualquier cambio entero compatible arriesga al menos nueve unidades de error en algún original.

Con una lectura cero y la misma entrada, la opción prudente devuelve cuatro ceros. Respecto a la propuesta inicial, incluso la menor mejora es de 56 unidades. El contraste entre ambos casos muestra por qué conviene distinguir abstenerse de forzar una corrección.

[Probar 18](https://nutmiguelelias-blip.github.io/vida-forge/web/redondeo.html?example=18) · [Probar cero](https://nutmiguelelias-blip.github.io/vida-forge/web/redondeo.html?example=0) · [Regla en Python](../vida_forge/safe_band.py)

---

## 3. Qué se optimiza

Sea p una propuesta entera en el cubo de cuatro posiciones con valores entre 0 y M. Un sensor independiente del generador observa la suma del original x más un error entero de −1, 0 o 1. El aparato conserva la lectura sin recortarla. Puede devolver desde −1 hasta 4M + 1.

Para una lectura y, los originales admisibles forman el conjunto X. Son los puntos enteros de ese cubo cuya suma está en el intervalo de L = máximo(0, y − 1) a U = mínimo(4M, y + 1). Usamos la pérdida E(q, x) igual a la suma de los cuadrados de las cuatro diferencias.

> R(q) = máximo sobre x en X de [E(q, x) − E(p, x)].

Un valor de R no positivo garantiza que el error del grupo no sube. No asignamos probabilidades a los originales. El original que alcanza el máximo puede cambiar cuando cambia q.

| Pregunta | Respuestas permitidas | Decisión |
| --- | --- | --- |
| R37 | El cubo entero completo | Minimizar R |
| R38 obligatoria | Solo las salidas en X | Minimizar R |
| R38 prudente | El cubo entero completo | Exigir pertenencia a X si es segura |

Si p pertenece a X, se conserva. Da cero, y cualquier otro valor tiene pérdida positiva cuando x = p. Cuando la suma de p excede U reflejamos cada valor v en M − v y la lectura en 4M − y. La reflexión conserva las pérdidas y la condición de medida. Basta estudiar el caso en que la suma de p queda por debajo de L.

### Qué protección puede ofrecer

La comparación siempre es frente a la misma propuesta inicial. No es una cota píxel por píxel, una probabilidad calibrada ni una afirmación sobre color o gusto visual. Requiere que el original pertenezca a X. Un registro desplazado o una tolerancia falsa invalidan la aplicación.

[Definiciones formales](../formal/SafeRound.lean) · [Condiciones de la medición](WINDOW-PROTOCOL.md)

---

## 4. La mejor protección sin imponer la suma

Definimos a(k) moviendo cada casilla de p en k unidades, sin superar M. Elegimos un entero k no negativo. Si la suma de a(k) es L, ya tenemos el nivel. Si no, buscamos dos niveles consecutivos cuyas sumas dejen L estrictamente entre ellas. Este paso siempre es posible porque la última suma llega a 4M.

Sean n las casillas de a(k) por debajo de M y r lo que falta para llegar a L. Si r es cero, elegimos ese nivel. En otro caso, cada casilla activa puede subir una unidad. Si 2r es menor que n, redondeamos el desplazamiento común hacia abajo. Si es mayor o igual, hacia arriba. Llamamos j al entero elegido y b a la cuádrupla a(j).

### Una cota que se alcanza

> W = −E(p, b) + 2j × (suma de b − L).

Para cualquier x admisible, el aumento del error es la suma de 2(bᵢ − pᵢ)(bᵢ − xᵢ) menos E(p, b). Podemos sustituir bᵢ − pᵢ por j para obtener una cota superior. En las casillas donde difieren, bᵢ es M y bᵢ − xᵢ es no negativo. Como la suma de x es al menos L, obtenemos W.

### Por qué nadie rebaja ese máximo

Construimos dos originales de suma L. Si b ya suma L, usamos dos copias de b. Si falta o sobra una unidad, la ajustamos en una casilla activa distinta para cada testigo. Para dos unidades usamos dos parejas disjuntas de casillas activas. Hay sitio porque redondeamos al nivel más cercano. Ambos testigos alcanzan W y su media difiere de b a lo sumo media unidad por coordenada.

Por tanto, b es uno de los enteros más cercanos a esa media en cada coordenada. Minimiza la suma de las dos pérdidas. Ningún rival entero puede mejorar ambas a la vez. Uno de los testigos le exige un aumento de al menos W. Esto prueba la igualdad. Puesto que siempre podíamos conservar p, se cumple W ≤ 0.

[Testigos en Lean](../formal/RoundPlan.lean) · [Programa](../vida_forge/safe_rounding.py)

---

## 5. El precio exacto de cumplir la lectura

Si b ya es compatible, el mismo máximo W es óptimo dentro de X. Si falla con el desempate hacia arriba, la suma de b solo puede ser L − 1. Deben quedar al menos tres casillas activas. En efecto, con cuatro casillas redondear hacia arriba añade como máximo dos unidades por encima de L. Redondear hacia abajo deja una falta positiva r con 2r menor que n, por lo que r = 1 y n es tres o cuatro.

El intervalo va entonces desde la suma de b más uno hasta la suma de b más tres. Definimos d como la menor distancia al límite entre las cuatro casillas.

> d = min { minᵢ bᵢ, M − maxᵢ bᵢ }.

El menor máximo entre las respuestas compatibles es **W + 1 + 2d**. Por tanto, hay una corrección entera que respeta la lectura sin riesgo de aumentar la pérdida del grupo exactamente cuando esta cantidad es no positiva.

### Dos posibilidades para alcanzar la cota

Si gana la distancia al negro, aumentamos en uno una casilla mínima. Queda una suma L. La pérdida adicional frente a b es 1 + 2(bᵢ − xᵢ), a lo sumo 1 + 2d porque xᵢ es no negativo.

Si gana la distancia al blanco, dejamos inmóvil una casilla máxima i y aumentamos en uno las otras tres. Estas tres tienen sitio. La suma final es L + 2. El incremento adicional queda acotado por

> 3 + 2 × (suma de b − suma de x + xᵢ − bᵢ) ≤ 1 + 2d.

Usamos que la suma de x es al menos L y xᵢ no excede M. Si hay empate entre las dos estrategias elegimos subir una casilla. Los dos argumentos son simétricos para una bajada al reflejar la escala.

Este cálculo da la cota superior. Falta descartar que exista un arreglo distinto que logre todavía menos daño posible.

[Construcciones en Lean](../formal/SafeBand.lean) · [Cálculo de las dos salidas](../vida_forge/safe_band.py)

---

## 6. Cómo refutar cualquier alternativa mejor

Considérese una salida compatible arbitraria q. Escribimos e = q − b. La suma de sus cuatro incrementos es 1, 2 o 3. Hay un índice i con eᵢ ≥ 1 y otro j con eⱼ ≤ 0. Sea N la suma de los cuadrados de e. Es un entero positivo.

### La tercera casilla

Escogemos una posición u tal que 2eᵤ + 1 ≤ N. Podemos excluir de antemano una casilla. Si ninguna de las tres restantes sirviera, en cada una tendríamos N ≤ 2eᵤ ≤ 2eᵤ² porque los incrementos son enteros. Sumando, 3N ≤ 2N, imposible.

Si d es positivo, excluimos j. Si d es cero, excluimos la única posición saturada de b, si existe. Al menos tres posiciones admiten subir.

### Construimos una verdad que pone a prueba q

Partimos de b. Quitamos d en i, añadimos d en j y por último una unidad en u. La primera transferencia cabe por definición de d. Si d es positivo, u no es j y esa unidad cabe incluso si u coincide con i. Cuando d es cero, u tampoco está saturada.

Este x suma L y deja intacta cualquier casilla ya saturada de b. En consecuencia, el cambio desde p hasta b para este original alcanza exactamente W. El incremento de b a q frente a esta misma verdad es

> N + 2d(eᵢ − eⱼ) − 2eᵤ ≥ 1 + 2d.

Se usaron eᵢ − eⱼ ≥ 1 y la elección de u. El rival q era arbitrario. Siempre hay un original admisible que le exige al menos W + 1 + 2d. Junto con la construcción anterior, esto da el precio exacto de la condición adicional.

[Prueba de necesidad](../formal/SafeBand.lean) · [Enunciado para todas las lecturas](../formal/RoundPlan.lean)

---

## 7. Del fallo a la verificación

La primera variante híbrida de R37 probó la suma más próxima con un reparto favorable y, si fallaba, un desplazamiento común hacia arriba. En las primeras escalas parecía identificar todos los casos con reparación compatible segura. La lectura de 14 del apartado 1 refutó esa generalización. Se conservaron el programa y el fallo.

### Dos controles por enumeración

En R37 recorrimos los máximos M = 1, 2 y 3. Se compararon las 4 843 entradas de propuesta y lectura contra todas las salidas del cubo y todas las verdades compatibles. En 51 938 259 ternas, ninguno de los dos desempates perdió frente al óptimo libre.

En R38 recorrimos M de 1 a 6. Ordenamos únicamente las propuestas iniciales porque permutar todas las coordenadas conserva el óptimo. Para cada propuesta y lectura mantuvimos todos los órdenes del original y de cada salida compatible.

| M | Entradas | Sin solución segura compatible | Omitidas por la híbrida |
| --- | ---: | ---: | ---: |
| 1 a 3 | 725 | 72 | 0 |
| 4 | 1 330 | 110 | 0 |
| 5 | 2 898 | 210 | 6 |
| 6 | 5 670 | 366 | 22 |
| Total | 10 623 | 758 | 28 |

Al revisar 914 989 005 ternas, R38 coincidió con el óptimo y con la decisión de existencia en las 10 623 entradas. Las dos cuentas de entradas usan dominios distintos. La enumeración es una prueba del programa en escalas pequeñas.

### Del caso pequeño al enunciado general

Lean Core 4.36.0 verificó las dos cotas y los casos de frontera, incluida la reflexión de las bajadas. Los 40 teoremas públicos usan solo axiomas estándar. El código de NumPy se comprobó por separado. La sección 11 describe el control negativo.

[Conteos R37](../results/rounding-safe/finite.json) · [Conteos R38](../results/rounding-band/finite.json) · [Registro de Lean](../formal/rounding-axioms.txt)

---

## 8. El coste en imágenes conocidas

Reutilizamos las 16 referencias abiertas de 256 × 256 del [estudio II](VENTANAS.md). La comparación principal usa las dos semillas de FLUX.2 Klein Base con el adaptador protegido. En cada imagen hay 16 384 bloques de cuatro píxeles, con tres canales por bloque. Así se obtienen 1 572 864 grupos de canal. Son muestras relacionadas.

![Compromiso entre la medición, el daño y el error medio](figures/round/risk-es.svg)

*Figura 3. Cada comparación de daño usa la propuesta inicial de esa misma foto y semilla. Se cuenta un grupo perjudicado si sube su suma de cuadrados. El MSE es el promedio por componente de píxel.*

La salida prudente de R38 respeta 18 435 lecturas más que la híbrida de R37 y conserva las que esta satisfacía. El cambio es de 1,17 puntos porcentuales. El error medio baja un 0,0196 % entre esas dos versiones.

En la salida prudente, 1 114 159 componentes de píxel tienen más error individual. Lo compensan los otros valores de su grupo de cuatro. La garantía de grupo no permite concluir que se conservó una letra o una estructura pequeña.

Obligar a cumplir la lectura consiguió menor error medio, pero perjudicó a 28 333 grupos. Una política que exija seguridad debe informar las 237 432 incompatibilidades que dejó pendientes la opción prudente.

[Resultados por imagen](../results/rounding-band/cases.csv) · [Auditoría de los límites](../review/band_scores.py)

---

## 9. ¿Contra qué método ganó?

El filtro anterior rechazaba por completo cualquier propuesta de corrección cuyo daño máximo fuera positivo. La proyección habitual forzaba la suma y redondeaba las casillas independientemente de ese riesgo. La regla prudente de R38 se compara con ambos controles.

![Cambio de error en las dieciséis fotos](figures/round/each-es.svg)

*Figura 4. Cada fila promedia dos semillas sobre la misma lectura. Se muestra la reducción de MSE en porcentaje. Los ejes de las dos columnas usan escalas distintas.*

La reducción frente al filtro fue de 9,55 % con intervalo del 95 % de 6,43 a 14,63 %. Frente a la proyección fue de 0,22 %, de 0,16 a 0,31 %. La concha si-seashell-04 empeoró un 0,033 % frente a la proyección. La escena gb-haze perdió un 0,004 % frente a la híbrida de R37.

Se hicieron 100 000 remuestreos emparejados por fotografía, con reemplazo dentro de cada fuente y motivo, 8 de GB82, 4 cuencos y 4 conchas. Semilla 370016. Los intervalos describen esta muestra conocida.

[Controles R37](../results/rounding-safe/summary.json) · [Resultado R38](../results/rounding-band/summary.json)

---

## 10. El mismo criterio en trece métodos

La política prudente funciona sobre una propuesta RGB y lecturas independientes de ella. Puede recibir la salida de un generador, una estimación clásica o una red pequeña. Cada fila usa el mismo tratamiento, sin nuevos bits ni consultas al modelo.

| Propuesta | MSE inicial | MSE prudente | Mejora (%) | Fuera (%) |
| --- | ---: | ---: | ---: | ---: |
| Base original | 161,86 | 70,87 | 9,66 | 14,85 |
| Base simple | 158,96 | 70,91 | 9,42 | 15,44 |
| Base protegida | 160,27 | 70,89 | 9,55 | 15,10 |
| Guía uniforme | 102,66 | 67,08 | 8,59 | 18,69 |
| Guía por volumen | 109,93 | 67,57 | 8,53 | 18,42 |
| Guía permutada | 103,97 | 67,21 | 8,54 | 18,64 |
| Klein rápido | 1904,08 | 189,88 | 1,51 | 2,31 |
| Tiny-SD | 253,50 | 80,16 | 7,17 | 13,67 |
| Media repetida | 86,32 | 86,32 | 0,00 | 22,65 |
| Clásico | 69,44 | 64,86 | 2,91 | 16,41 |
| Red D0 | 72,88 | 68,96 | 3,34 | 21,03 |
| Red D | 68,55 | 65,34 | 2,78 | 21,10 |
| Sorteo compatible | 2521,60 | 2521,60 | 0,00 | 0,00 |

*Resultados en las 16 fotografías. El cambio porcentual se calcula frente al filtro protector anterior de cada método. Se divide el MSE medio prudente entre el MSE medio de ese control antes de restar el cociente a uno. Un menor MSE es preferible.*

El método clásico dio 64,86 de MSE. El mejor valor de las ramas generativas fue 67,08 con guía uniforme. El sorteo que ya cumplía las sumas conserva un error de 2 521,60. Es posible obedecer el sensor y equivocarse mucho.

Las cuatro cartas quedaron fuera de la tabla. En Base protegida, la reducción de su error frente al filtro previo fue 0,15 %. En las veinte escenas y todos los métodos se comprobaron 25 559 040 grupos. En la versión prudente ninguno empeoró respecto a su inicio.

[Catálogo](../data/window-photos.json) · [Tiempos](../results/rounding-band/times.json) · [Generadores y costes](VENTANAS.md)

---

## 11. Cómo revisar o refutar el resultado

El primer paso fue registrar [siete predicciones de R37](../results/rounding-safe/prediction.md) y fijar [2 080 salidas](../results/rounding-safe/lock.json). Tras conocer el fallo de la híbrida se registraron [seis predicciones de R38](../results/rounding-band/prediction.md) y se fijaron [1 040 salidas](../results/rounding-band/lock.json). No se cambió el primer lote. Un segundo programa comprobó cada daño máximo, las sumas y las mediciones sobre los originales conocidos.

### Control de la demostración

Los seis comprobadores aceptaron la exportación de los 40 teoremas públicos de Lean. En una copia temporal sustituimos una prueba por la de otra proposición. Cuatro verificadores rechazaron la incompatibilidad. Dos, lean4lean y nanoda, terminaron con errores internos. No contamos esos errores como rechazos limpios. El [registro](../formal/rounding-axioms.txt) incluye huellas y dependencias.

### Antecedentes

La [proyección acotada de Wang y Lu](https://arxiv.org/abs/1503.01002) y el [redondeo con suma preservada de Cont y Heidari](https://arxiv.org/abs/1501.00014) estudian restricciones relacionadas. [Eldar, Ben-Tal y Nemirovski](https://webee.technion.ac.il/Sites/People/YoninaEldar/Download/EBN04c.pdf) estudian diferencias de riesgo en estimación lineal. Aquí fijamos una propuesta y comparamos pérdidas de cuatro enteros para cada verdad. No se reivindica prioridad mundial.

### Dos retos diferentes

Para atacar la fórmula basta exhibir un máximo M, una propuesta y una lectura válidos que contradigan el óptimo, o indicar por qué la definición formal no representa la pregunta. Para probar utilidad fotográfica, reserva escenas nuevas antes de elegir métricas. Conserva las pérdidas frente a cada rival y cuenta qué lecturas quedaron sin cumplir.

Sin evaluación humana, cámara construida ni validación externa. Las imágenes y los modelos conservan sus licencias. El código propio está bajo MIT.

[Pasos de reproducción](REPARACION-REPLAY.md) · [Código](https://github.com/nutmiguelelias-blip/vida-forge) · [Contribuciones](CONTRIBUTIONS.md)
