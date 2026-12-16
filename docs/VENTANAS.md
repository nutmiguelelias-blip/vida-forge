# ¿Dónde conviene volver a mirar?

**V.I.D.A. Forge · Estudio II · Generar, corregir y medir**

Miguel coordinó esta exploración como aficionado. Modelos de IA ayudaron a desarrollar el código, ensayar hipótesis, comprobar los cálculos y redactar la documentación. Informe del 16 de diciembre de 2026 sin arbitraje externo.

### Resumen

Dos dibujos pueden producir una misma lectura. Contamos cuántos originales caben en cada medición para decidir dónde guiar un generador, cuándo intervenir sobre sus píxeles y qué preguntar a un segundo sensor. Las tres decisiones usan información diferente. Separamos sus efectos en 16 imágenes abiertas, cuatro cartas de examen y 30 generaciones desde texto.

> La misma señal que ayudó a elegir la siguiente medición empeoró el resultado al guiar al generador frente a una regla uniforme.

| Decisión en las 16 referencias | Reducción del MSE | Intervalo del 95 % |
| --- | ---: | ---: |
| Adaptador simple frente a Base | 1,79 % | 0,66 a 3,10 % |
| Guía por volumen frente a uniforme | −7,09 % | −8,94 a −4,66 % |
| Proyectar Base protegida frente a su salida | 55,67 % | 53,29 a 58,93 % |
| Preguntar por volumen frente al azar | 16,15 % | 9,38 a 24,00 % |
| Añadir volumen a bordes frente a bordes | 1,66 % | 0,77 a 2,51 % |

Cada fila enfrenta dos opciones sobre las mismas escenas. Una reducción positiva favorece la primera. No se suman las filas. La guía no compró datos. La adquisición obtuvo una segunda lectura de 1 638 posiciones, con el mismo coste en ambos lados.

### Un resultado que limita la interpretación

Ninguna generación nativa pasó a la vez las cinco condiciones de la carta según el lector registrado. El programa de composición sí pudo imponer las formas conocidas. Cuando se suministran mediciones, un control clásico alcanzó un MSE proyectado menor que cualquiera de las ramas generativas de este ensayo.

[English](VENTANAS.en.md) · [PDF](VENTANAS.es.pdf) · [Protocolo](WINDOW-PROTOCOL.md) · [Galería de texto](https://nutmiguelelias-blip.github.io/vida-forge/web/nativas.html)

---

## 1. Dos dibujos, una observación

La cámara de este ejemplo ve cuatro casillas binarias. Devuelve tres números, la suma de las cuatro, la de la fila superior y la de la columna izquierda. La firma (2, 1, 1) tiene dos originales. Si un algoritmo recibe la misma entrada en ambos casos, devolver siempre la respuesta correcta es imposible. En este par, leer una esquina sin error resuelve el empate con un bit.

![Dos diagonales y una pregunta que las distingue](figures/article/ambiguity-es.svg)

*Figura 1. El bit de la esquina es una medición adicional. Un generador podría dibujar cualquiera de las dos diagonales antes de recibirlo.*

### Una regla para el peor caso

Sea c(s) el número de originales admisibles que producen la primera lectura exacta s. Con error entero de radio r, un único valor recibido puede corresponder a 2r + 1 sumas consecutivas. Llamamos W a la mayor cantidad de originales de una de esas ventanas. Con otro error entero de radio e en la segunda lectura, cada alternativa requiere 2e + 1 niveles disjuntos en esa ventana.

> Niveles crudos mínimos de la segunda lectura = W × (2e + 1).

La [ley de ventanas](../formal/conexiones/Ley.lean) admite cualquier segunda función del original y exige identificarlo ante todos los errores permitidos, sin saturación. Con cuatro valores de 8 bits de un canal y r = e = 1, la ventana de sumas 509 a 511 contiene 33 554 176 originales. La segunda lectura exige 100 662 528 niveles. Dos campos fijos de 10 y 27 bits ocupan 37 bits frente a los 32 iniciales.

Después del registro de G28, un [estudio aparte](PESO-DOBLE.md) estableció los mínimos de peso máximo y suma de los pesos enteros no negativos, 443 523 y 446 979. Una vez recibidos los dos campos, se pueden [archivar juntos en 36 bits](CENSO.md). Esta operación posterior no cambia los presupuestos del examen.

### Qué queda abierto

El [inversor](../formal/conexiones/Inversor.lean) comprueba una lectura lineal concreta. La cantidad local de alternativas determina la ambigüedad combinatoria. No indica cuáles son frecuentes en la naturaleza ni dónde errará más un modelo. Esas son preguntas experimentales.

---

## 2. ¿Pueden dibujar la carta?

Se fijó [una instrucción en inglés](../data/window-generation.json), seis semillas y una salida de 256 × 256 píxeles. Se pidió una retícula aleatoria 16 × 16, una estrella de 72 pares con cruz, la palabra VIDA42, un borde inclinado y dos grupos opuestos de franjas diagonales. El encargo no incluía una secuencia secreta de bits. La retícula debía satisfacer el formato y evitar repetición detectable.

| Base sin adaptar | Ajuste protegido | Klein rápido |
| --- | --- | --- |
| ![Base sin adaptar](figures/windows/550319-frozen.png) | ![Adaptador protegido](figures/windows/550319-protected.png) | ![Klein rápido](figures/windows/550319-fast.png) |

*Figura 2. Primera semilla registrada, 550319. Los puntos de la izquierda forman patrones regulares. Las cruces son visibles a pesar de la puntuación del detector fijo.*

| Modelo | Matriz | Estrella | Texto | Borde | Franjas | Todo |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Base | 0 | 0 | 2 | 0 | 0 | 0 |
| Simple | 0 | 0 | 2 | 0 | 0 | 0 |
| Protegida | 0 | 0 | 2 | 0 | 0 | 0 |
| Rápida | 0 | 0 | 1 | 0 | 0 | 0 |
| Tiny-SD | 0 | 0 | 0 | 0 | 0 | 0 |

El [lector inicial](WINDOW-READERS.md) detectó periodicidad en las seis matrices de cada rama Klein y tres de Tiny-SD. Las otras tres quedaron sin resolver. La regla de estrella exige que se detecten los 72 pares y la cruz. Ninguna salida pasó esa condición. Tampoco la confirmó el método suplementario de búsqueda local.

Las tres versiones de Base compartieron ruido y 50 pasos. Los adaptadores solo cambian la proyección final. La variante rápida emplea cuatro pasos. Tiny-SD se añadió como comparación exploratoria con otro espacio latente. Los pasos de las tres versiones de Base sumaron 19 391,51 s de cálculo compartido. [Las treinta imágenes](figures/windows/contacto.pdf) permiten comprobar los aciertos que el lector pasó por alto.

---

## 3. El lector también se equivoca

El selector separó cada serie de seis en dos ternas. La decisión se tomó por correlación con regiones conocidas, excluida toda la matriz. En las dos imágenes iniciales de cada rama Klein se cumplían cero de diez requisitos. Tras elegir una de cada terna, se cumplió uno de diez por rama, el texto. En Tiny-SD continuó en cero. Dos elecciones por modelo tienen poco poder para juzgar un selector.

### Un aprobado con un dígito de más

![Lectura original, redibujo y mapa de cambios de la salida 212845](figures/windows/lector.png)

*Figura 3. Klein rápido, semilla 212845. Azul señala los recortes fijos y verde el segundo localizador. En el centro, el rojo marca tinta exterior. Se ve un 2 junto al borde negro. A la derecha se muestra el cambio absoluto.*

El programa volvió a pintar cinco regiones conocidas, con una retícula nueva. Pasaron las treinta imágenes. Se modificó en promedio el 64,52 % de sus píxeles. El resto se conservó. Eso dejó componentes oscuros fuera de la máscara en las treinta salidas. Añadir deliberadamente una barra exterior a 24 plantillas de control tampoco hizo fallar los cinco controles.

### Un rechazo con la palabra correcta

Tras ver este fallo diseñamos el [diagnóstico retrospectivo T36](TEXT-RESULTS.md). El primer lector buscaba letras en una zona predefinida. Elegir un renglón por geometría y volver a leerlo con el mismo motor llevó la lectura exacta de VIDA42 de 7 a 24 casos sobre 24 Klein. Las imágenes permanecieron idénticas. La segunda regla detectó posibles cruces en los 24 casos y una intersección dudosa en Tiny-SD.

La puntuación principal no se corrigió después del examen. El nuevo método debe probarse con nuevas instrucciones. Esta distinción afecta a la interpretación de un verificador como señal de entrenamiento.

[Comparador con marcas](https://nutmiguelelias-blip.github.io/vida-forge/web/nativas.html?model=fast&seed=212845&show=1) · [Criterios registrados](WINDOW-READERS.md)

---

## 4. Reconstruir a partir de sumas

Resolvimos otro problema con una respuesta conocida. Por cada cuadrado de 2 × 2 píxeles se conservan las tres sumas RGB, cada una con error entero uniforme de −1 a 1. Es como esperar que alguien arme un mosaico tras conocer solo la cantidad total de cada color en cuatro casillas. Nadie puede ver la distribución original al reconstruirla.

Ocho [escenas de GB82 y ocho objetos del Smithsonian](../data/window-photos.json) aportan las 16 referencias del contraste. Las cuatro cartas sintéticas tienen su propia tabla. Se recorta a 256 × 256. La primera observación ocupa 61 440 bytes. Los identificadores son opacos y se fija una sola observación por escena. Las dos semillas reciben esa misma entrada.

### Los controles que recibe cada método

FLUX.2 Klein Base parte de una interpolación de las sumas, usa la misma perturbación interna entre variantes y recorre los últimos seis pasos de un plan de cincuenta. Se compara la proyección final original con los dos adaptadores registrados. El control Klein rápido, Tiny-SD y los métodos clásicos tienen otros costes. No se les atribuye el mismo número de operaciones.

| Método | MSE inicial | MSE proyectado | SSIM inicial | LPIPS inicial |
| --- | ---: | ---: | ---: | ---: |
| Base original | 161,86 | 71,02 | 0,810 | 0,145 |
| Base simple | 158,96 | 71,06 | 0,813 | 0,138 |
| Base protegida | 160,27 | 71,05 | 0,812 | 0,139 |
| Guía uniforme | 102,66 | 67,19 | 0,857 | 0,132 |
| Guía por volumen | 109,93 | 67,68 | 0,853 | 0,132 |
| Guía permutada | 103,97 | 67,33 | 0,856 | 0,132 |
| Klein rápido | 1904,08 | 190,82 | 0,667 | 0,158 |
| Tiny-SD | 253,50 | 80,37 | 0,706 | 0,200 |
| Media repetida | 86,32 | 86,31 | 0,886 | 0,104 |
| Clásico | 69,44 | 64,93 | 0,897 | 0,112 |
| Red D0 | 72,88 | 69,06 | 0,893 | 0,097 |
| Red D | 68,55 | 65,46 | 0,899 | 0,103 |
| Sorteo compatible | 2521,60 | 2521,60 | 0,170 | 0,590 |

*En la columna inicial se evalúa la propuesta antes de imponer compatibilidad. La proyección usa las sumas recibidas. MSE es el promedio del cuadrado de las diferencias en valores RGB de 0 a 255. Cuanto menor, mejor. Las dos semillas se promedian dentro de cada escena.*

[Protocolo](WINDOW-PROTOCOL.md) · [Configuración](../data/window-reconstruction.json) · [Origen de los adaptadores](BASE-PROTOCOL.md)

---

## 5. Guiar los pasos de generación

El volumen local H suma los logaritmos en base dos de las cantidades de cuádruplas compatibles en cada canal. Usamos su rango en una malla de 16 × 16. Una región de menor volumen recibe más atracción hacia la entrada medida. La guía uniforme aplica 0,25 en todas partes. La permutada conserva los mismos pesos locales que H y los cambia de lugar.

![Reducción del error nativo respecto al control de cada fila](figures/contrasts/guide-es.svg)

*Figura 4. Un valor menor de cero indica que el MSE empeoró. Todas las guías parten de Base protegida, con las mismas observaciones y los mismos pasos. La posición importa. La guía por volumen perdió frente a la uniforme en 13 de 16 imágenes.*

Frente a Base protegida sin guía, la regla uniforme redujo el error un 35,95 % y el volumen un 31,41 %. La diferencia media absoluta entre las dos generaciones por escena bajó de 6,40 a 3,40 y 3,67 niveles, respectivamente. Ese descenso mide semejanza entre dos semillas. No establece por sí solo colapso ni calidad percibida.

El control de [precisión G30](ROUNDING.md) cambió la forma de calcular el mapa. Al redondear las sumas, el MSE medio de la guía por volumen cambió un 0,0047 % en la primera semilla. Frente a usar solo la distancia al gris medio, el mapa completo mejoró un 0,41 %.

---

## 6. Elegir los siguientes bloques

Se eligieron 1 638 de 16 384 posiciones sin conocer sus respuestas. El control de bordes usa la variación cuadrática entre vecinos. La combinación multiplica esa variación por el volumen normalizado. Cada máscara ocupa 16 384 bits, los datos adicionales 132 678 y la alineación dos. El mensaje total con la primera lectura ocupó 80 073 bytes.

![Efectos de elegir los lugares según el tipo de imagen](figures/contrasts/ask-es.svg)

*Figura 5. El control aleatorio de las fotos dio MSE 63,96. En las cartas dio 693,34. Las dos series se normalizan por separado. La pregunta por volumen ganó al azar en 13 fotos y en las cuatro cartas.*

En fotos, combinar bordes y volumen dio 42,92 frente a 43,65 para bordes solos. Ganó en 14 de 16 escenas. El [peor caso compatible](ROBUST.md) favoreció a minimax en todas las comparaciones por pares de semillas, pero su MSE observado fue un 15,20 % mayor que el de bordes. En las cartas, ordenar solo por volumen redujo un 65,94 % frente al azar.

La reducción por volumen en fotos superó el techo del 10 % que anticipábamos. El intervalo de 9,38 % a 24,00 % aún incluye ese 10 %. La lectura adicional recuperó el contenido de las posiciones pedidas. Fuera de ellas se mantuvo la propuesta anterior.

---

## 7. Qué garantiza cada corrección

La proyección euclídea sobre la banda de sumas compatibles no aumenta la distancia al original si pertenece a esa banda. Al redondear puede fallar. Para la verdad (4, 5, 4, 4), pasar de (4, 4, 4, 4) a (5, 4, 4, 4) corrige la suma pero aumenta la pérdida cuadrática de 1 a 2.

El [certificado](../formal/CertifiedChange.lean) examina una propuesta p y su cambio q. Al restar las pérdidas para la verdad x, la expresión queda lineal en x más una constante.

> Variación = ‖q‖² − ‖p‖² + 2 (p − q) · x.

Se acepta el cambio si el máximo de esa variación sobre los originales admisibles no es positivo. Se protege la pérdida del grupo de cuatro intensidades de un canal. Puede empeorar un píxel individual o la distancia perceptual.

En Base protegida se propusieron 1 466 108 cambios. Se aceptaron 666 765. El certificado evitó todos los aumentos de pérdida, con un coste medio un 10,32 % mayor en MSE que al aceptar la proyección entera sin ese filtro.

![Coste de rechazar cambios que podrían empeorar la propuesta](figures/contrasts/bound-es.svg)

*Figura 6. Los valores de los cambios rechazados se conservaron. El 50,82 % de las sumas de esta variante siguió fuera de la banda.*

[Pruebas finitas, 1 057 003 casos](../results/windows/finite-checks.json) · [Cotejo de cambios](../results/windows/cuts.json) · [Auditoría](../results/windows/audit.json)

---

## 8. Una pista aproximada para cada bloque

¿Conviene gastar las nuevas lecturas en resolver algunas posiciones exactamente o en enviar una pequeña corrección para cada una? El emisor digital de G31 conoce el original. Prueba 169 formas de detalle de intensidad y transmite el índice elegido. La posición cero ordena abstenerse.

Para proteger una palabra j contra un error entero de radio uno, se transmite 3j + 1. La división entera entre tres recupera j. Nueve bits admiten 170 centros con márgenes completos. Se usaron 169. Con la reserva registrada, la pista y el control de 1 638 consultas por bordes cuestan 18 633 bytes adicionales cada uno.

| Receptor, 16 referencias | MSE | Proporción de bloques exactos |
| --- | ---: | ---: |
| Media proyectada sola | 86,306 | 10,01 % |
| Media y bordes | 48,986 | 20,00 % |
| Media y diccionario axial filtrado | 18,383 | 10,82 % |
| Media y diccionario multiaxial filtrado | 11,687 | 10,79 % |
| Base protegida con bordes | 43,647 | 10,30 % |
| Base protegida y pista multiaxial | 11,126 | 0,33 % |

El diccionario multiaxial filtrado bajó el MSE un **76,14 %** frente a bordes en la rama de media. El intervalo emparejado del 95 % fue de 69,21 % a 79,94 % con 10 000 remuestreos. Ganó en 13 de 16 escenas. La tasa de coincidencia completa bajó. Un sensor dedicado a conservar pequeños códigos exactos podría preferir el otro diseño.

### Cuándo ayuda el filtro

Con la media, el emisor rechaza una corrección si alguna combinación admisible de errores de suma podría aumentar la pérdida cuadrática del bloque. Eliminó los 423 aumentos observados sin el filtro multiaxial. Con Base, el mismo mensaje disminuyó el error medio frente a la propuesta proyectada, pero dañó 37 508 de 524 288 bloques en esas fotos. La garantía depende del receptor.

[Geometría del canal](SMALL-CHANNEL.md) · [Tablas G31](../results/windows/small/summary.json) · [Verificación](../results/windows/small/review.json)

---

## 9. De nueve bits a uno

El campo individual recorta el diccionario. La alternativa dispersa envía palabras de nueve bits en posiciones preacordadas. La estrategia por grupos usa una palabra para indicar tanto una posición dentro del grupo como el detalle que se debe aplicar allí. El emisor puede elegirla con el original. El receptor deduce dónde actuar a partir del propio mensaje.

![Tres curvas y los controles de un bit en las 16 fotos](figures/rates/photos-mean-es.svg)

*Figura 7. Todas las reducciones se comparan con el control fijo. Los campos de dos bits solo transmiten un símbolo seguro. A un bit por campo no existe una palabra con el margen exigido. A un bit por bloque en promedio sí se pueden compartir campos de nueve bits.*

Con grupos y dos bits de presupuesto, la reducción media fue 35,65 %. Su intervalo individual del 95 % fue 26,50 % a 40,09 %. Como se exploran 28 alternativas en esta rama, se presenta también una banda simultánea aproximada. Su límite inferior fue 7,93 % con dos bits y 22,19 % con tres.

El primer cruce puntual con un campo por bloque ocurrió en cinco bits, fuera del intervalo de seis a ocho previsto. Un resultado mejor que el previsto también puede refutar una predicción.

[Tabla completa](figures/rates/TABLE-es.md) · [Intervalos por rama](../results/windows/rates/contrasts.csv) · [Coste](../results/windows/rates/budget.csv)

---

## 10. ¿Se repite en otros veinte objetos?

El segundo lote contiene cestas, minerales, orquídeas, colchas y teteras del Smithsonian. Se fijó su propio examen antes de conocer el resultado anterior. El ensayo repite el receptor de media. El cotejo con las 16 imágenes iniciales evaluó 320 parejas, con distancia mínima de huella 18 frente al límite de exclusión de 9.

![Repetición en veinte objetos](figures/rates/transfer-mean-es.svg)

*Figura 8. G32R. Con nueve bits el MSE medio pasó de 123,322 a 24,164. La reducción del 80,41 % tuvo un intervalo individual de 77,43 % a 82,48 %. Empeoraron dos de los veinte objetos.*

Por grupos, el primer cruce del 20 % volvió a darse con dos bits, y el primero con límite simultáneo suficiente, con tres. A un solo bit la mejora fue 1,98 %. Ganaron 8 de 20. La mediana del cambio fue −3,67 %. En dos objetos empeoró el resultado al pasar de tres a cuatro bits.

Al reducir también el presupuesto del rival, un bit por bloque solo cubriría su máscara de posiciones. El control conserva la media sin datos nuevos. Contra él, la mejora de los grupos con un bit fue 40,02 %. La elección del rival cambia la conclusión.

[Registro previo](../results/windows/transfer/prediction.md) · [Cifras por objeto](../results/windows/transfer/scenes.csv) · [Réplica](RATE-TRANSFER.md)

---

## 11. Cómo revisar el resultado

Se cerraron [preguntas](../results/windows/requests.json), [respuestas](../results/windows/receipts.json) y [reconstrucciones](../results/windows/outputs.json) en ese orden. Se fijaron por separado los canales G31 y G32 antes de calificar. Las huellas permiten detectar cambios de archivo. La separación de procesos fue un control de procedimiento en un equipo local.

### Reproducción numérica

Un [programa independiente del evaluador](../scripts/window_external_audit.py) volvió a medir 6 880 salidas. Verificó 2 080 máscaras y 6 814 080 bloques consultados al contar las dos semillas. En 25 559 040 grupos de cuatro intensidades no halló daños atribuibles a intervenciones aceptadas por el certificado. La [auditoría](../results/windows/audit.json) no encontró discrepancias de MSE ni modificaciones fuera de las posiciones autorizadas.

La [repetición por tablas](../review/check_tables.py) reconstruyó las 8 876 comparaciones de G28 a G30. Se usaron 10 000 remuestreos emparejados de escenas dentro de las fuentes en proporción 8, 4 y 4, con semilla 712634. Las cuatro cartas se analizaron aparte. Los intervalos de esta etapa son descriptivos. Para el barrido de bits se informa también la banda simultánea de su propia familia.

### Recursos y límites

En una GTX 1650 con 4 GB, las 40 tandas principales de Base produjeron 240 salidas en 27 351 s registrados. La extensión de redondeo produjo 60 en 7 413 s. La rama rápida empleó 3 566 s y Tiny-SD, 53 s. Los tiempos agrupan etapas compartidas. No son latencias comparables ni medidas de energía. Los [registros](../results/windows/tables/costs.csv) incluyen las llamadas y el máximo de memoria del asignador.

Solo hay dos semillas por escena y una instrucción de texto. Los controles automáticos de formato pueden fallar. No se recogieron juicios de participantes. Para refutar una conclusión, mantén la información y el coste de ambos lados, publica las semillas y conserva los casos desfavorables.

[Datos originales](../results/windows/tables/means.csv) · [Criterios](WINDOW-GRADING.md) · [Repetición](WINDOW-REPLAY.md) · [Autores](CONTRIBUTIONS.md)
