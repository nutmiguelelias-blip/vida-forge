# ¿Cuánto ayuda una pista de un bit?

[Predicción G32](../results/windows/rates/prediction.md) · [Registro de calibración](../results/windows/rates/calibration.json) · [Diseño anterior G31](SMALL-CHANNEL.md) · [English](#english)

Queremos saber cuántos bits por bloque permiten reducir al menos un 20 % el error cuadrático medio de un rival que mide exactamente los cuatro píxeles de 1 638 bloques. Ese rival pide los bloques con más variación local, calculada con las primeras lecturas. En la prueba principal usamos la rama que empieza por repetir el promedio y lo ajusta a las sumas recibidas.

Si enviamos un número por bloque y la máquina puede equivocarse en una unidad, tenemos que separar las respuestas posibles. Con tres bits caben los enteros de 0 a 7. Los centros 1 y 4 admiten las lecturas 0–2 y 3–5. Eso transmite una elección entre dos dibujos. Con un bit físico solo hay dos niveles. Ni siquiera cabe la franja de tres valores que necesita un centro.

## Presupuesto y límites

El ensayo usa las mismas 16 imágenes abiertas y cuatro cartas reservadas de [G28](WINDOW-PROTOCOL.md). Una posición cubre 2 × 2 píxeles RGB. Cada imagen de 256 × 256 incluye 16 384 posiciones. La primera lectura son tres sumas por posición con error entero de radio uno, 491 520 bits en total. El segundo mensaje se cobra aparte. El receptor de media y el de Base protegida se ejecutan independientemente. El primero es el contraste principal. Ninguna inferencia se vuelve a entrenar o a generar aquí.

Para b bits por entero con error de radio uno, sin saturación y contando los extremos, la capacidad de un uso es $\lfloor 2^b/3\rfloor$ símbolos distinguibles con garantía. Cada centro tiene que reservar tres niveles y los conjuntos no pueden solaparse. Los centros $3j+1$ alcanzan la cota. El ruido afecta al entero transmitido. Un bit invertido en una palabra binaria sería un canal diferente.

| b | Máximo de símbolos | Usados en campo | Pistas de 9 bits a coste medio b | Consultas exactas a coste reducido |
| ---: | ---: | ---: | ---: | ---: |
| 9 | 170 | 169 | 16 384 | 1 618 |
| 8 | 85 | 85 | 14 563 | 1 415 |
| 7 | 42 | 42 | 12 743 | 1 213 |
| 6 | 21 | 21 | 10 922 | 1 011 |
| 5 | 10 | 10 | 9 102 | 809 |
| 4 | 5 | 5 | 7 281 | 606 |
| 3 | 2 | 2 | 5 461 | 404 |
| 2 | 1 | 1 | 3 640 | 202 |
| 1 | 0 | Inviable | 1 820 | 0 |

El rival fijo usa una máscara de 16 384 bits y 1 638 × 81 bits de respuesta, en total 149 062 bits adicionales. Los nueve bits de cada posición ocupan 147 456 bits. A b=9 las tres ramas con ese formato conservan la reserva de 1 606 ceros y los dos bits de alineación del paquete de G31. A los demás costes se distingue el sobrante disponible de los bits de alineación realmente transmitidos. Para la comparación secundaria, el rival reducido usa un tope estricto de 16 384 × b, sin esa reserva, y paga la máscara cuando hace una consulta o más. A un bit queda el control inicial. A cero bits nadie recibe pistas.

El [registro de costes](../results/windows/rates/calibration.json) separa los campos perturbados, las máscaras, el espacio disponible, los bytes transmitidos y el relleno. En cada campo protegido de b bits con K símbolos, la carga máxima de elección es log₂ K bits. La separación y los niveles no asignados consumen el resto del campo. Esto no estima la entropía de fotografías reales. Los números suponen protocolos públicos preinstalados, sin cobro por archivos, etiquetas de ensayo, almacenamiento, pesos, cabeceras comunes ni TCP. Las dos partes pueden reconstruir las tablas desde la especificación. Si se enviase el orden una vez, los 168 índices después del cero necesitarían 1 344 bits con enteros de 8 bits sin ruido o 1 680 con campos de 10 bits protegidos individualmente. El catálogo de sufijos y la rotación se fijan por código.

## Las cuatro formas de comunicar una pista

**Campo por bloque.** El [calibrador](../scripts/rate_calibrate.py) solo lee siete escenas de desarrollo de scikit-image. Confirma los archivos por SHA-256 y los recorta a 256 × 256. Empezando por cero, añade en cada paso la palabra de la tabla multiaxial de G31 que más reduce la suma cuadrática de detalle centrado en esas siete escenas. Para cada bloque se conserva la mejor opción disponible antes del recorte y la proyección. Se resuelven los empates por índice original. Una segunda implementación recalcula de forma exhaustiva las 168 decisiones de calibración. El filtro de seguridad de G31 se aplica en el emisor después de elegir el candidato. La tabla corta se numera según el índice original entre sus miembros. A dos bits solo cabe la palabra constante y a uno queda sin definir el campo.

**Dispersa.** Se usan $\lfloor16384b/9\rfloor$ palabras completas de 9 bits. Los lugares visitados forman prefijos anidados, independientes de la escena. Los bits pares del contador, leídos del menos al más significativo, forman x y los impares forman y. Se suman 37 y 73, respectivamente, módulo 128. Con un bit medio se transmiten 1 820 pistas de nueve bits en 16 380 bits. Cuatro bits completan el byte. El resto de la imagen conserva el control.

**Por grupos.** Se parte la misma secuencia en tantos grupos como mensajes de nueve bits, con tamaños que difieren a lo sumo en uno y los mayores primero. Para un grupo de g posiciones hay un código cero y hasta $\lfloor168/g\rfloor$ palabras no nulas por posición. El emisor elige en cada lugar con la tabla corta y selecciona entre las propuestas no nulas la de mayor mejora mínima certificada frente a la media. En empates gana la primera posición. El entero incluye tanto la posición como la corrección. Si todas se abstienen se envía cero. Cuando g=1 se trata como una posición comunicada explícitamente. A b=9 las tres ramas reproducen los bytes y la colocación de G31.

**Paquetes binarios.** La referencia ideal sin ruido elige por bloque entre la palabra cero y la primera no nula de calibración, con el filtro de G31. La misma decisión se intenta con un error de radio uno por entero de 16 bits. Para 16 384 decisiones se transmiten 1 024 campos. Se cobra un bit físico medio por posición. Esta variante modifica la frecuencia de los errores. En la rama de IA un cero de estas dos pruebas binarias deja intacta la predicción, al igual que una posición ausente. En cambio, una palabra explícita del campo o del barrido disperso sustituye el detalle de intensidad de Base incluso si es cero. Se publica el caso constante de dos bits para medir este efecto sin información.

## Qué demuestra el catálogo

El bit j del paquete q corresponde a la posición de lectura $16q+((j+q)\bmod16)$, con j=0 como bit bajo. Para cada prefijo h de 10 bits se guardan las máscaras $64h+s$ con los 21 sufijos de la [predicción](../results/windows/rates/prediction.md). Al final se añaden los 341 casos de sufijo 47 para h de 0 a 340. Si la máscara deseada está disponible, se transmite su índice. En caso contrario el emisor prueba cada borrado de un solo 1 que llegue a una máscara disponible, escoge el de menor beneficio mínimo sacrificado y desempata por bit bajo. La palabra cero conserva la media. El índice i se envía mediante $3i+1$ y se recupera por división entera entre tres.

La prueba de [Lean 4.36.0](../formal/Mask16.lean) cubre la lista de sufijos, un borrado suficiente entre los seis bits bajos, la correspondencia entre índices y máscaras y el canal de 16 bits. La [enumeración independiente](../scripts/rate_calibrate.py) cubre 65 536 máscaras × 3 errores. El catálogo conserva 21 845 máscaras y pierde un solo 1 en 43 691. Ninguna activación falsa. No hay promesa de conservar el 93,75 % de los píxeles, ni del valor de las correcciones que queden fuera. La garantía de no daño sigue limitada al error cuadrático conjunto de cada bloque frente a la media proyectada.

## Cómo se decide

Usamos $100(1-\overline{MSE}_{candidato}/\overline{MSE}_{bordes})$. Las medias se toman sobre todos los originales del conjunto. Para la rama de IA promediamos primero sus dos semillas por imagen. Hay dos controles principales por imagen y rama, 28 opciones de canal válidas y nueve controles de coste reducido. El control fijo usa la etiqueta interna `fixed,10` para distinguirlo de las nueve filas de coste reducido. Ese 10 no es el número de bits.

En cada comparación se remuestrean 20 000 veces los originales completos con semilla 321589 y los mismos índices para los dos lados. En las fotos conservamos los tres tamaños de origen 8, 4 y 4. Las cartas se analizan aparte. Cada intervalo simple utiliza los percentiles 2,5 y 97,5. Como se busca un umbral entre varios candidatos, se añade una banda simultánea aproximada. A cada réplica le corresponde la mayor desviación absoluta de las 28 reducciones respecto de sus valores observados. Se suma y resta a cada valor el percentil 95 de esos máximos. El ajuste cubre una rama y un conjunto a la vez. No cubre todos los estudios de VIDA. Con cuatro cartas los intervalos son especialmente frágiles.

Se informa el menor b que alcance el 20 % en cada familia, sin suponer que el error siempre disminuya al ampliar el presupuesto. Se separan el valor puntual, el límite inferior simple y el límite inferior simultáneo. No alcanzar un umbral no demuestra que un diseño mejor sea imposible. Para ilustrar los fallos y aciertos se muestran los dos extremos de la diferencia absoluta de MSE entre el control fijo y el grupo de un bit en la rama de media, y los dos extremos de la misma diferencia a nueve bits por campo. Se usa la diferencia con signo control menos candidato y se resuelven empates por identificador. No se exige que el signo sea favorable.

## Reproducir

El recorrido completo sigue a los cierres de [G28](WINDOW-REPLAY.md) y [G31](SMALL-CHANNEL.md). Usa un directorio de trabajo `$L` fuera de Git, el intérprete `$P` y la función `Get-FileDigest` de la guía G31. Se puede recalibrar contra las siete imágenes de desarrollo del [manifiesto](../data/manifest.json).

```powershell
& $P -m scripts.rate_calibrate --source "$L/data" --out "$L/recalibration.json"
$C = Get-FileDigest "$L/exam/commitment.json"
$G = Get-FileDigest "$L/recon/output-lock.json"
$S = Get-FileDigest "$L/small/predictions.json"
& $P -m scripts.rate_run emit --exam "$L/exam" --out "$L/rate-packets" --commitment $C
$M = Get-FileDigest "$L/rate-packets/messages.json"
& $P -m scripts.rate_run decode --inbox "$L/exam/inbox" --messages "$L/rate-packets" --recon "$L/recon" --out "$L/rate-output" --receipt $M --base-lock $G
$R = Get-FileDigest "$L/rate-output/predictions.json"
& $P -m scripts.rate_run score --exam "$L/exam" --messages "$L/rate-packets" --recon "$L/recon" --predictions "$L/rate-output" --small "$L/small" --out "$L/rate-scores" --lock $R --small-lock $S
& $P -m scripts.rate_summary --scenes "$L/rate-scores/scenes.csv" --out "$L/recount"
& $P review/ratecheck.py "$L/rate-scores/scenes.csv"
```

Los dos últimos comandos solo necesitan las filas públicas agregadas por escena. El emisor comparte el cálculo de tablas entre presupuestos. Los tiempos individuales dependen de ese orden y no representan un coste aislado. En la ejecución de referencia se publican las huellas de los mensajes y las predicciones antes de puntuar.

## English

The primary question is the lowest physical bit budget that reduces mean squared error by at least 20% against a fixed baseline of 1,638 exact edge queries. A noisy b-bit integer with error at most one and no clipping carries at most floor(2ᵇ / 3) unambiguous symbols. A two-bit field carries only a constant. A one-bit field cannot accommodate this channel. We distinguish a field per RGB quad from a mean rate across quads. Alternatives distribute complete nine-bit hints on a fixed nested spatial sequence, send a joint location and detail symbol within each group, or encode sixteen binary decisions in a single 16-bit field. An ideal noiseless binary control and budget-matched edge queries are reported separately.

The encoder knows each original quad. Calibration uses seven development images exclusively. The mean decoder and the postprocessor of the frozen protected Base proposals use only their own packet plus the common measurements. A fallback protects total squared error per block for the mean decoder. The binary catalog can discard one validated decision per packet. It never activates one that was absent. None of these properties proves fidelity of every pixel.

We keep the 16 open images separate from four procedural charts, average the two generator seeds within a scene and bootstrap paired scenes 20,000 times within sources. The approximate simultaneous band uses the 95th percentile of the largest absolute bootstrap deviation among 28 valid candidates for one branch and set. Both an independent verifier and a second aggregation script accept the scene-level CSV. The two final commands above reproduce those calculations on CPU without any model.
