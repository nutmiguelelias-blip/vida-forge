# ¿Cuánto ayuda un bit más?

**V.I.D.A. Forge · Estudio III · Medición secuencial y código digital**

Miguel coordinó esta exploración como aficionado. Modelos de IA colaboraron en el código, las verificaciones y la documentación. Informe experimental del 16 de diciembre de 2026. Sin arbitraje científico externo.

### La apuesta

El emisor conserva una imagen. El receptor conoce las sumas de cada bloque de 2 × 2 píxeles, con un error entero acotado. Dimos al emisor otros 2 048 bytes por foto, equivalentes a un bit adicional por bloque en promedio. La meta fue reducir al menos un 20 % el error medio respecto a consultar 1 638 bloques exactos elegidos por bordes.

> En las 80 fotos nuevas, el código digital redujo el error un 43,45 %. En la simulación de dos rondas la reducción fue del 23,08 %. El primer método lee el original digital. El segundo simula detecciones.

| Método | MSE medio | Reducción | Intervalo del 95 % |
| --- | ---: | ---: | ---: |
| Control por bordes | 134,31 | Referencia | — |
| Conteo directo | 103,97 | 22,59 % | 19,96 a 25,27 % |
| Dos rondas simuladas | 103,32 | 23,08 % | 20,45 a 25,75 % |
| Código digital | 75,95 | 43,45 % | 39,48 a 48,25 % |

Los intervalos registrados remuestrean fotos completas dentro de ocho categorías. Al reagrupar por crédito de autor, una revisión posterior situó el límite inferior de las dos rondas en 19,994 %. En el método digital quedó en 38,76 %.

### Cuándo usarlo

Tiene sentido evaluar una pista si la primera lectura ya viene impuesta. El paquete completo ocupa 63 488 bytes. Si todo ese espacio se puede dedicar a guardar una foto, JPEG 4:4:4 obtuvo mucho menos error. El contraste se documenta en la sección 10.

[English](PISTAS.en.md) · [PDF](PISTAS.es.pdf) · [Visor por foto](https://nutmiguelelias-blip.github.io/vida-forge/web/evidencia.html?study=digital) · [Protocolo de las 80 fotos](WAVE-TEST.md)

---

## 1. El precio de una pista

La pregunta es si se puede reducir el error medio de una imagen al menos un 20 % con un presupuesto pequeño. Cada original se convierte a RGB de ocho bits, se orienta y se recorta a 256 × 256. La unidad de evaluación es ese recorte, sin pretender recuperar los píxeles fuera del área conservada ni el archivo original.

Cada bloque de cuatro píxeles produce tres sumas. A cada una se le añade −1, 0 o 1, con la misma probabilidad y sin recorte. Cada entero ocupa diez bits. Hay 16 384 bloques y 61 440 bytes iniciales. Ambas partes conocen esta lectura digital. El emisor conserva también el recorte de referencia.

| Componente | Bits adicionales | Bytes adicionales |
| --- | ---: | ---: |
| Control por bordes | 149 062 útiles | 18 633 |
| Un bit medio por bloque | 16 384 | 2 048 |
| De ellos, preguntas o datos útiles | 14 336 | 1 792 |
| De ellos, protección del canal | 2 048 | 256 |

El control selecciona por variación entre sumas vecinas. Envía 16 384 bits de posiciones y tres enteros de 27 bits por cada uno de 1 638 bloques que se resuelven exactamente. El último byte incluye dos bits de relleno. La versión sencilla conserva la media repetida en las demás posiciones. Otra conserva una estimación de contexto aprendida en siete imágenes de desarrollo.

### Cómo proteger catorce respuestas

La palabra j reúne catorce decisiones binarias. Se transmite 3j + 1 y el campo de dieciséis bits admite un error entero de hasta una unidad. La división entera entre tres devuelve j. Este modelo tiene un error por palabra, distinto de voltear bits por separado.

> 61 440 + 2 048 = 63 488 bytes, equivalentes a 7,75 bits por píxel RGB.

El bit adicional es un promedio por bloque. El coste de entregar a ambas partes el programa y su calibración se excluye. Cobrar además la dirección de cada pregunta altera cuánto cabe en el intercambio. Lo comprobamos de manera separada.

---

## 2. La pregunta siguiente

En el [juego de seis estados](SIX-STATES.md) se encienden dos de cuatro casillas. Cada respuesta individual se invierte con probabilidad 1/6. Se enumeraron todos los planes fijos y se resolvió el árbol adaptativo por recursión. En escena estática empataron con una, dos y tres preguntas. Con cuatro, el riesgo final pasó de 0,118051 a 0,115174, una reducción esperada del 2,437 %. Si el estado se sortea de nuevo en cada turno, la ventaja desaparece.

### Veinte objetos del Smithsonian

En la [primera prueba fotográfica](SEQUENCE-RESULTS.md), el receptor mantiene dieciséis posibles correcciones locales. En la variante registrada, ocho son opuestas a las otras ocho y dan la misma suma. Elige el siguiente lote por la reducción esperada de error. Al recibir cada palabra retira las opciones incompatibles.

![Diferencias por objeto y curva de selección de regiones](figures/pregunta-es.svg)

El plan adaptativo dio 6,60 % menos error que el mejor fijo con las mismas hipótesis. Perdió frente al método por grupos con contexto, que costaba los mismos bytes. Las comparaciones de signo opuesto por sí solas no dieron ventaja concluyente. La segunda gráfica muestra una advertencia que motivó otra prueba.

---

## 3. La respuesta que se estropea al guardar

Una estimación decimal puede concordar con todos los datos y dejar de hacerlo al convertir los píxeles en enteros. En el primer ensayo fotográfico, la media de las alternativas sobrevivientes cumplía las 286 720 respuestas. El redondeo introdujo 142 contradicciones en 141 bloques.

Para esos bloques enumeramos las combinaciones de enteros inmediatamente superiores e inferiores a cada componente. Incluimos también las opciones sobrevivientes del catálogo. Conservamos la más próxima a la media entre las que respetaban las lecturas. No se pidió ningún bit adicional.

### El coste de volver a ser compatible

Se eliminaron las 142 contradicciones. Mejoraron 95 bloques, 42 empeoraron y 4 empataron. El error medio pasó de 56,549164 a 56,548993. El intervalo emparejado de la reducción, de −0,000093 % a +0,000956 %, incluye cero. La mejora demostrable fue de consistencia.

![Límite del redondeo en un ejemplo de cuatro casillas](figures/article/rounding-es.svg)

*Figura 2. Se sabe que las cuatro casillas suman 4 ± 1 y que arriba suman menos que abajo. Se comparan cuatro originales posibles. El error de cada ejemplo es una suma de cuadrados.*

El [contraejemplo en Lean](INTEGER-CUT.md) prueba que todo dibujo entero que respete la desigualdad perjudica a uno o más de esos cuatro testigos frente a la salida inicial. Una respuesta decimal mejora los 51 originales enteros compatibles. Se construyó el ejemplo tras detectar el fallo. La [versión interactiva](https://nutmiguelelias-blip.github.io/vida-forge/web/decidir.html) permite recorrer las 51 posibilidades.

---

## 4. Dos rondas y un supuesto físico

El [programa de dos rondas](WAVE-KNOWN.md) llegó con una tabla de veinte imágenes conocidas y un ejemplo histórico separado. La repetición coincidió en las 21 filas. El error medio bajó un 31,22 % frente a bordes. En nueve fotos se llegó al 20 % y cinco empeoraron. En Earthrise, fuera de esa media, el error aumentó un 248,35 %.

### Cómo funciona la simulación

Para cada una de tres orientaciones se compara la proporción de brillo p del lado positivo con la proporción q estimada por el receptor. El emisor puede calcular p porque conoce el original. El primer lote busca 10 752 magnitudes relevantes. El segundo pregunta por el signo de 3 584 contrastes. Los dos extremos comparten el mismo historial.

En cada pregunta se sortea el número de detecciones con una distribución de Poisson de media λ. Se cuenta una fracción de éxitos binomiales. El contador directo usa la probabilidad p. Para magnitudes, la alternativa de dos modos usa la siguiente probabilidad con visibilidad V.

> P = p(1 − q) + (1 − p)q − 2V√[p(1 − p)q(1 − q)]

Con V = 1 y p = q el puerto ideal queda oscuro. Esto presupone una relación de fase elegida por el simulador. Un JPEG aporta intensidades digitalizadas. No medimos una fase óptica ni construimos un dispositivo. Los dos mecanismos de conteo pueden simularse con aritmética clásica. Expresamos su coste en detecciones esperadas, sin convertirlas en consumo eléctrico.

### La pregunta de validación

En el piloto el contador directo ya daba 30,34 % de reducción frente a bordes. El beneficio relativo de los dos modos frente a ese contador fue 1,26 %. Por eso se fijaron [controles separados](WAVE-TEST.md) para el tipo de contador, la cantidad de luz y el coste de decir dónde mirar.

---

## 5. Cuánto cuesta dar una dirección

El [control digital](DIGITAL-TEST.md) permite al emisor inspeccionar directamente el RGB y la primera lectura. El receptor calcula una predicción de contexto a partir de las sumas y de siete imágenes públicas de práctica. Lo que cambia se descompone en tres contrastes de Haar por bloque. En una dirección de brillo común se pueden transmitir signos y niveles. También se puede elegir una diferencia entre dos canales y cobrar esa elección.

Si sabemos que k posiciones de un grupo de n están activas, solo necesitamos distinguir entre las combinaciones posibles. Pagamos el recuento y un índice. El orden de los lugares depende de cálculos que ambos lados pueden repetir con la primera lectura. El emisor debe comunicar qué lugares de ese orden necesitan cambios.

> Coste del índice de posiciones = techo de log₂ de C(n, k).

Es una aplicación de la codificación enumerativa. Se reservan 32 bits de cabecera y 32 de comprobación. Quedan 14 272 bits de cuerpo antes de la protección. El emisor compara hasta tres opciones finalistas y puede quedarse con la predicción de contexto. Selecciona una sola trama. El receptor repite el cálculo sin el original.

| Original sintético | Bordes exactos | Recibida |
| --- | --- | --- |
| ![Dibujo de prueba](figures/packet/original.png) | ![Control de bordes](figures/packet/bordes.png) | ![Recorte decodificado](figures/packet/recibida.png) |

*Figura 3. En este dibujo conocido, el MSE bajó de 958,29 a 128,53, pero solo 8 362 de 16 384 bloques quedaron idénticos. El paquete y la calibración local permiten [repetirlo](PACKET.md).*

En cuatro fotos de práctica el primer intento, una tabla comprimida con DEFLATE, solo mejoró un 13,63 % frente a bordes. Elegimos otra receta con esos datos y obtuvimos 41,72 %. En las veinte escenas conocidas, incluidas las cuatro anteriores, llegó al 45,98 %. Esta selección de desarrollo exige un ensayo distinto.

---

## 6. La prueba con fotografías nuevas

El examen conservó las 80 imágenes elegidas de Wikimedia Commons. Las preguntas, paquetes y reconstrucciones se fijaron antes de comparar con la referencia. Se verificaron 3 160 parejas internas y 8 320 parejas con archivos anteriores. Las distancias mínimas fueron 14 y 12 en una huella de 63 bits. El umbral de exclusión era 9.

![Comparación de métodos y sus intervalos](figures/wave/targets-es.svg)

*Figura 4. Cambios respecto al control de bordes. Se promedian primero las tres realizaciones de cada simulación por foto. Los intervalos reagrupan imágenes con reemplazo dentro de cada categoría, 100 000 veces, con semilla 34261215.*

La simulación de dos rondas mejoró en 74 fotos. En 43 superó o igualó el 20 %. El contador directo estuvo cerca. Frente a él, la reducción relativa fue del 0,63 %, con intervalo individual de 0,51 % a 0,78 %. Frente al mejor de quince rivales protegidos, la banda simultánea fue de −3,33 % a 4,59 %.

El código digital obtuvo menos MSE que las dos rondas en las 80 fotos. La reducción entre ambos fue del 26,48 %. El coste en bytes adicionales era idéntico. Disponer del RGB completo en el emisor es una condición de medida diferente.

[Cierre de las dos rondas](../results/wave/predictions.json) · [Cierre digital](../results/digital/outputs.json) · [Cruces de fuentes](../results/wave/overlap.json)

---

## 7. Los dos fallos del método digital

La media es sensible a los casos con más error de partida. El código digital ganó en 78 de 80 fotos y alcanzó el 20 % en 76. La mediana de las reducciones individuales fue 41,20 %. El promedio de esos porcentajes fue 37,14 %. El cociente de los MSE medios dio 43,45 %.

![Reducción por grupo de motivos](figures/wave/groups-es.svg)

*Figura 5. Diez imágenes por grupo. El contraste se calcula dentro de cada grupo. Los motivos se eligieron antes del examen. Una selección de fotografías destacadas puede diferir de una colección de capturas cotidianas.*

En una [fachada de São Paulo](https://commons.wikimedia.org/w/index.php?oldid=1309770515), el MSE cayó de 813,13 a 231,01. En una [flor de cactus](https://commons.wikimedia.org/w/index.php?oldid=1303293665), subir de 2,55 a 11,66 equivale a un 357,73 % más de error. La otra pérdida fue del 2,57 % en un lirio de la paz. Cada imagen conserva su crédito y licencia en el catálogo.

La reducción digital se mantuvo entre 41,14 % y 44,34 % al retirar una foto por turno. En las dos rondas quedó entre 22,03 % y 23,93 %. Esta revisión posterior mide sensibilidad, sin añadir escenas al examen.

[Tabla escena por escena](../results/digital/photos.csv) · [Sensibilidad](SENSITIVITY.md) · [Licencias](../data/wave-commons.json)

---

## 8. Luz, visibilidad y retorno

El cálculo de dos rondas supone un promedio de 4 096 detecciones en cada una de 14 336 consultas. Son 58 720 256 detecciones simuladas por realización, con visibilidad ideal de uno. No se obtienen de un JPEG que haya perdido información.

![Sensibilidad de la simulación al número de detecciones y la visibilidad](figures/wave/light-es.svg)

*Figura 6. Cada serie cambia un solo supuesto. La línea del 20 % es la meta frente al control fijo de bordes. Las detecciones son cantidades esperadas del modelo. No son una medida de energía.*

Con visibilidad de 0,99 la reducción cayó a 16,95 %. Con visibilidad cero hubo 14,12 % más error que con bordes. Con 512 detecciones por consulta y visibilidad ideal quedó en 18,50 %. Otra terna de semillas a plena luz dio 23,09 %, cerca del valor principal.

Si además hay que enviar el lugar y eje de cada consulta, el presupuesto solo admite 840 respuestas. Obtuvimos un 22,27 % más de error que con bordes. Repartir la misma luz total entre esas 840 apenas cambió la pérdida. Los identificadores compartidos son parte del método.

[Coste de cada variante](../results/wave/costs.json) · [Protocolo](WAVE-TEST.md) · [Tabla completa](../results/wave/summary.json)

---

## 9. Cuando todas las opciones se parecen

Una lista de hipótesis puede perder su última respuesta correcta. Las demás pueden coincidir entre sí y estar equivocadas. ¿Cómo identificar entonces las zonas que conviene revisar? Conservamos la misma imagen del control adaptativo en las 80 escenas y cambiamos solo el orden de los bloques que se consideran fiables.

![Error de los bloques aceptados según el porcentaje de la imagen](figures/wave/coverage-es.svg)

*Figura 7. Cada punto usa los mismos píxeles reconstruidos. Solo cambia la selección. A cobertura completa los cinco órdenes producen el mismo MSE de 130,28.*

U mide la dispersión entre las correcciones que quedan. L es el cuadrado de la distancia entre su media y la predicción inicial. La suma M = U + L también recoge un cambio grande aunque todas las opciones hayan coincidido.

Al aceptar 1 638 de 16 384 bloques, elegir los de menor U dio un MSE de 325,64. Usar M lo bajó a 10,66. La reducción fue 96,73 %, con intervalo del 94,85 % al 98,35 %. **Quedaron fuera 14 746 bloques** por foto. Al aceptar la mitad, la reducción fue 59,40 %.

Ordenar por diferencias pequeñas entre las sumas vecinas obtuvo 9,49 y ganó a M en 71 de 80 casos al nivel más selectivo. El intervalo del contraste agregado incluye el empate. Esta regla sencilla merece conservarse como control.

[Definiciones](SEQUENCE-ALERT.md) · [Resultados por cobertura](../results/sequence/alert/summary.json) · [Auditoría](../results/digital/review.json)

---

## 10. Dónde pierde la propuesta

### Menos error puede ocultar menos aciertos exactos

De 1 310 720 bloques, el código digital recuperó 73 919 idénticos. El control de bordes logró 215 184. Son 141 265 aciertos exactos menos. Repartir muchas correcciones pequeñas puede bajar el error cuadrático a la vez que se pierde igualdad exacta. Frente a la predicción inicial de contexto, ningún bloque empeoró en estas 80 fotos.

### Qué parte hizo falta

| Variante con la lectura ya fijada | MSE medio |
| --- | ---: |
| Predicción de contexto | 171,21 |
| Residuo comprimido con JPEG | 108,43 |
| Proporciones ideales sin ruido de conteo | 101,99 |
| Residuo comprimido con WebP | 89,53 |
| Una propuesta digital | 76,22 |
| Solo contraste de brillo | 75,95 |
| Con opciones de color | 75,95 |

Al quitar las opciones de color, los 80 paquetes y sus reconstrucciones siguieron siendo idénticos. El tiempo acumulado de propuestas bajó de 111,52 a 54,56 segundos. Los tiempos excluyen las etapas comunes. Frente a las proporciones ideales, el método digital redujo el MSE un 25,53 %. La banda simultánea frente al mejor rival previo fue de 20,78 % a 30,27 %.

### Si solo hace falta archivar

En una prueba posterior dejamos utilizar los 63 488 bytes libremente. JPEG 4:4:4 obtuvo 3,00 de MSE y ganó en las 80 imágenes. Incluso protegiendo cada palabra contra el error entero, obtuvo 4,38. El formato podía dedicar más espacio al detalle porque ya no debía guardar las sumas.

La auditoría repasó 6 880 reconstrucciones de la prueba de medición y 640 digitales. Al repetir el control de archivo se regeneraron los 480 archivos seleccionados. No hubo evaluación humana.

[Otros agrupamientos](SENSITIVITY.md) · [Control de archivo](ARCHIVE-CONTROL.md) · [Estadísticas](../results/digital/summary.json)

---

## 11. Cómo poner a prueba las conclusiones

Para replicar el ensayo hacen falta la lectura inicial, un emisor que conserve el original y un receptor que vea solo lo permitido. Las decisiones ya tomadas pueden consultarse antes de repetirlo. Para una validación nueva, reserva escenas distintas y fija otra predicción antes de abrirlas.

### Datos, método y procedencia

| Material | Pregunta que se puede comprobar |
| --- | --- |
| [20 objetos](../data/sequence-sources.json) y [secuencias](SEQUENCE.md) | ¿Ayuda cambiar el plan con cada respuesta? |
| [80 archivos de Commons](../data/wave-commons.json) y [ensayo registrado](WAVE-TEST.md) | ¿Se sostiene el 20 % frente a los bordes? |
| [Prueba de alertas](SEQUENCE-ALERT.md) | ¿La incertidumbre señala regiones de mayor error? |
| [Paquete digital](PACKET.md) y [evaluación](DIGITAL-TEST.md) | ¿Qué puede enviar un emisor que conoce todos los píxeles? |
| [Auditoría de tablas](../review/check_tables.py) | ¿Se obtienen los mismos contrastes con las cifras por foto? |

### Qué mejoraría una réplica

Mide por separado el coste de orientar cada pregunta, las detecciones, el tiempo de cómputo y los bytes enviados. Agrupa escenas de la misma fuente si sabes que están relacionadas. Conserva los fallos en el promedio e informa del peor resultado individual y de la sensibilidad al retirar cada foto. La comparación con el mejor rival exige seleccionarlo de nuevo en cada remuestra.

Los cálculos se apoyan en NumPy, Pillow, SciPy, scikit-image y las herramientas citadas en el [registro de contribuciones](CONTRIBUTIONS.md). El [estudio de la máscara](PESO-DOBLE.md) y los [dos censos de GPU](CENSO.md) verifican otro problema. La prueba de errores de adquisición no valida por sí sola una cámara, una restauración histórica o una ventaja cuántica.

[Resultados interactivos](https://nutmiguelelias-blip.github.io/vida-forge/web/evidencia.html?study=digital) · [Código y licencia](https://github.com/nutmiguelelias-blip/vida-forge)
