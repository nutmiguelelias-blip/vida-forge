# Una pista por bloque o unas pocas respuestas exactas

**Ensayo suplementario G31.** Existe una [predicción anterior a las mediciones](../results/windows/small/prediction.md) con huella SHA-256 `21a46250b99d96de845d627757ffa2104ce0e1bd5f24622365b0af42daca1ee3`. Se utilizan los mismos 20 originales comprometidos de [G28](WINDOW-PROTOCOL.md). La prueba está separada del entrenamiento, de la selección de modelos y de los envíos de G28.

Imagina que el sensor ya te dijo el brillo total de un cuadrado de cuatro píxeles. Con el siguiente mensaje podría darte el color de cada punto de unos pocos cuadrados. También podría decirte qué dibujo de un catálogo se parece más a **cada** cuadrado. Estamos midiendo cuánto pierde cada opción.

## Qué recibe cada lado

El emisor ve los cuatro píxeles originales con sus tres colores, antes del ruido. Conoce el formato y los límites del receptor. El receptor recibe tres sumas enteras, cada una con error de −1, 0 o 1, y un mensaje. En una rama tiene además la salida de FLUX.2 Klein Base protegida que ya cumplía esas sumas. La imagen original está prohibida al receptor. Se permite una función arbitraria en el segundo canal del [modelo matemático](../formal/conexiones/Ley.lean).

| Decisión | Sumas iniciales | Mensajes o consultas | Reserva | Total |
| --- | ---: | ---: | ---: | ---: |
| Solo medias | 491 520 | 0 | 0 | 491 520 bits |
| Exactitud en 1 638 posiciones | 491 520 | 16 384 + 1 638 × 81 | 0 | 640 582 bits |
| Una pista en 16 384 posiciones | 491 520 | 16 384 × 9 | 1 606 | 640 582 bits |

Las dos últimas filas reservan 18 633 bytes adicionales, incluidos dos bits de alineación. Cada fila es una prueba independiente. El campo de 9 bits comparte tres colores. La fila exacta necesita una máscara de retorno y 27 bits por color. Cambian el número de campos perturbados y la dirección de transmisión. Se iguala la capacidad bruta reservada, sin suponer que estas arquitecturas tengan igual energía, latencia, capacidad estadística o coste físico. El código, las tablas fijas y las cabeceras comunes se presuponen compartidos. Los tiempos del emisor y del receptor se registran por separado.

## Cómo se construye la pista

Cada una de las dos tablas tiene 169 palabras. La primera palabra es cero. Las demás son combinaciones enteras de tres patrones de media nula, compartidos entre R, G y B. En orden de lectura valen (1, −1, 1, −1), (1, 1, −1, −1) y (1, −1, −1, 1). Se comparan una tabla de ejes puros con 28 amplitudes y una de varias orientaciones con seis escalas y dos extremos axiales. El [código del canal](../vida_forge/small_channel.py) fija el orden de desempate.

Para el original $x_{ci}$ y un vector $r_i$ de cuatro componentes, el emisor maximiza

$$2\sum_{c,i} x_{ci}r_i - 3\sum_i r_i^2.$$

Como $\sum_i r_i=0$, esta expresión ordena las palabras por la reducción de error cuadrático frente a cualquier constante por color, antes de redondear, saturar o imponer la suma recibida. La entrada $j$ viaja como $3j+1$. Con error de radio uno, la división entera de la lectura entre tres recupera $j$. Caben 170 símbolos con intervalos disjuntos dentro de 512 niveles. Se deja uno sin asignar. No se requiere entrenamiento.

**Media repetida.** Se suma el patrón a la media redondeada, se recorta a 0…255 y se aplica la misma proyección entera de G28. La alternativa con filtro simula en el emisor los tres desplazamientos de la suma. Sea $D_c(e)$ el cambio de la suma de errores cuadrados del color $c$ al proponer la palabra en vez de cero, ya con proyección. Se manda la palabra elegida si

$$\sum_c \max_{e\in\{-1,0,1\}}D_c(e)\leq0.$$

Si falla la prueba se manda cero por el mismo precio. Cada canal se decodifica por separado una vez conocida la palabra. Los tres errores independientes permiten alcanzar simultáneamente sus tres máximos. Esto protege el error cuadrático **total del bloque** frente a la media proyectada. Puede empeorar un píxel, un color, otra métrica o la percepción.

**Con propuesta de IA.** Partimos del bloque proyectado $p$ de Base protegida. Se calcula la media de los tres colores en cada punto, se le resta su media espacial y se sustituye esa parte de $p$ por el patrón recibido. Después se recorta y proyecta. Se usa la misma palabra filtrada por el emisor de media repetida. La garantía anterior no se extiende a esta combinación. Es una corrección posterior, sin ajuste del generador y sin lecturas extra de G28.

## Una colisión que se puede dibujar

Construye una diagonal con el color (200, 40, 120) y usa (40, 200, 120) en la otra. Intercambia los dos colores. Cada canal sigue sumando 480 y los cuatro puntos siguen dando la misma intensidad media. Las dos tablas devuelven el índice cero. Ante las mismas perturbaciones el receptor recibe exactamente los mismos datos. Recuperar sin error el índice deja sin decidir cuál de los dos originales se envió.

Los [teoremas en Lean](../formal/SmallChannel.lean) prueban el límite de símbolos, la lectura del índice y la garantía del filtro abstracto bajo aditividad y errores independientes. Su [registro de axiomas](../formal/decisions-axioms.txt) se genera en Lean Core 4.36.0. La traducción entre las funciones de Lean y NumPy se examina con [pruebas específicas](../tests/test_small_channel.py), entre ellas los 27 triples de ruido por bloque para ambos alfabetos. No se formalizó el intérprete de Python.

## Secuencia reproducible

Tras cerrar las predicciones de [G28](WINDOW-REPLAY.md), conserva las carpetas de examen y reconstrucción. Usa la misma ruta al intérprete y una carpeta `$L` fuera del repositorio. Si se trata de una repetición, compara las huellas de cada paso contra las de tu copia de los datos y los programas. En el ensayo principal hay que publicar las huellas antes de calificar. Los comandos usan las huellas locales para reproducir el proceso con un examen nuevo.

```powershell
function Get-FileDigest([string] $File) {
  return (Get-FileHash -LiteralPath $File -Algorithm SHA256).Hash.ToLowerInvariant()
}
$C = Get-FileDigest "$L/exam/commitment.json"
$G = Get-FileDigest "$L/recon/output-lock.json"
& $P -m scripts.small_channel emit --exam "$L/exam" --out "$L/messages" --commitment $C
$R = Get-FileDigest "$L/messages/messages.json"
& $P -m scripts.small_channel decode --inbox "$L/exam/inbox" --messages "$L/messages" --recon "$L/recon" --out "$L/small" --receipt $R --base-lock $G
$S = Get-FileDigest "$L/small/predictions.json"
& $P -m scripts.small_channel grade --exam "$L/exam" --messages "$L/messages" --recon "$L/recon" --predictions "$L/small" --out "$L/small-scores" --lock $S
```

El [informe](../scripts/small_report.py) da 360 filas. Por escena hay cuatro controles de media, cuatro versiones de la pista y cinco variantes por cada una de las dos semillas de Base. La semilla 0 en el CSV significa procedimiento determinista sin generador. La columna `exact` cuenta bloques RGB completos que coinciden. Coincidir puede ser casual. `worse` y `better` comparan la suma cuadrática del bloque con el control proyectado de su propia rama. `violations` mide la fracción de sumas de canal incompatibles. El MSE se da por valor RGB de 8 bits. La unidad estadística es la escena. Se promedian primero las dos semillas si existen y se remuestrean escenas 10 000 veces dentro de cada origen con semilla 311582. Las 16 imágenes abiertas y las cuatro cartas se informan por separado.

## English

G31 asks whether an approximate label for every RGB quad is more useful than an exact reading for 1,638 out of 16,384 quads under the same reserved bit budget. An encoder with access to each original quad selects one of 169 fixed zero-mean Haar detail vectors. It transmits the index through a single bounded-error 9-bit field. The competing full sensor uses a request mask and three 27-bit fields per queried position. The two architectures differ in noise dimensions and feedback. Both reserve 149,062 extra bits, including 1,606 unused bits for the short-message design, before byte alignment.

The sender checks the worst total squared error increase against projected block means by summing three independent channel maxima. Fallback to label zero guarantees non-increase of that block loss. The alternative postprocessor replaces the achromatic detail of an already projected FLUX estimate. Its quality must be measured independently. Neither branch recovers arbitrary chromatic detail. Swap the two colors in the diagonal example above to obtain an exact collision. Both codebooks, the five control contrasts per seed, the paired scene bootstrap and the precommitted hypotheses can be reviewed or rerun with the commands above.

## Antecedentes / Related work

La base de [Haar en dos dimensiones](https://graphics.stanford.edu/courses/cs148-10-summer/docs/1995--stollnitz_derose_salesin--wavelets_for_graphics_1.pdf), la [cuantización vectorial](https://people.videolan.org/~tmatth/papers/LBG.pdf) y el [problema de comunicación sin error](https://doi.org/10.1109/TIT.1956.1056798) tienen una historia previa. Aquí se ensaya una asignación concreta de mediciones y un filtro de daño. No se reivindica un récord de compresión ni se ha construido un sensor físico.
