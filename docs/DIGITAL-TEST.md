# G35 · El coste de decir dónde cambia una foto

[Pronóstico para las fotos nuevas](../results/digital/prediction.md) · [Primer intento](../results/digital/pilot/pilot.json) · [Pruebas conocidas](../results/digital/known.json) · [Código](../vida_forge/digital.py) · [English](#english)

**¿Y si quien envía una foto puede decirnos dónde nos equivocamos?** Este control digital mide el valor de un mensaje pequeño cuando el emisor conoce la foto completa. El receptor tiene las sumas de cuatro píxeles, una misma regla de contexto y 2 048 bytes adicionales. Puede preguntar cómo organizar mejor esos bytes. No puede deducir de una imagen degradada una respuesta que el emisor nunca envió.

## De la idea al paquete

Si exactamente dos de cuatro posiciones necesitan una corrección, hay seis parejas posibles. Basta enviar cuál es la pareja, siempre que los dos extremos conozcan el orden de las seis. Si el receptor desconoce cuántas posiciones hay que marcar, también se paga ese recuento.

Para $k$ posiciones elegidas entre $n$, con índices ordenados $p_1<\cdots<p_k$ desde cero, la representación transmite

$$r=\sum_{j=1}^k {p_j\choose j},\qquad 0\le r<{n\choose k}.$$

El coste de la selección, una vez conocido $k$, es $\lceil\log_2 {n\choose k}\rceil$ bits. Esta es una forma de [codificación enumerativa](https://doi.org/10.1109/TIT.1973.1054929). También son conocidos los contrastes de Haar y el uso de [umbrales y cuantificación al comprimir imágenes](https://pubmed.ncbi.nlm.nih.gov/18282923/). Se investiga la combinación concreta con el canal de Forge. No se reclama la invención de esos fundamentos.

1. Ambas partes conocen las mismas primeras lecturas digitales con error ±1 sobre los 16 384 bloques RGB de 2 × 2 y la calibración calculada con las siete fotos públicas de desarrollo. Cada suma de canal cuesta diez bits. El receptor calcula una primera imagen $p$ sin conocer $x$, la foto original.
2. El emisor calcula tres discrepancias de orientación por bloque. Para un vector de color $c$ y un vector de Haar $h$ de cuatro entradas, la amplitud de mínimos cuadrados es $r=\langle x-p,c\otimes h\rangle/(4\lVert c\rVert^2)$. Usamos el vector común (1,1,1) o una de las tres diferencias entre canales. El eje global elegido viaja en la cabecera.
3. Se ordenan las posiciones por la amplitud esperada $a$ que el receptor puede calcular con el mismo registro digital. La ordenación ayuda cuando los cambios importantes se concentran en las primeras posiciones. No se envía la lista de prioridades, porque es deducible en ambos lados.
4. Si $\delta$ es el paso, $s$ el desplazamiento y $K$ el tope, se transmite el valor absoluto entero

$$v=\min(K,\max(0,\lfloor |r|/\delta-s\delta/\max(a,0{,}001)+1/2\rfloor)).$$

El emisor ensaya los desplazamientos y topes del protocolo. Busca por bisección un paso que quepa, en cuartos de unidad. Siempre guarda un extremo admisible. No se presume optimalidad del paso ni que todos los tamaños sean monótonos. Las posiciones con $v>0$ se agrupan en conjuntos sucesivos de 1 024. Cada conjunto gasta un bit para indicar si está vacío. Si contiene $k>0$ pulsos se codifica $k-1$, con el ancho fijo del rango, y el índice de su selección. Las marcas de segundo nivel y superiores se codifican sobre las supervivientes del nivel anterior. Cada entrada no nula requiere un signo.

5. Una variante alternativa guarda signos de un patrón de esquina (3,−1,−1,−1) con una única amplitud común. Se usan las primeras 14 272 posiciones en orden de filas. El emisor paga el eje y el paso dentro de la misma cabecera. No conoce una dirección secreta en el receptor.
6. Se estiman ganancias de error cuadrático antes de recortar y redondear. Para una propuesta de tamaño $z$ en el contraste anterior, la ganancia es $4\lVert c\rVert^2(2rz-z^2)$. Se ordenan hasta 116 propuestas. Se decodifican hasta tres candidatas distintas de ganancia prevista positiva. Se elige por error real de todos los píxeles después de la proyección, con la posibilidad de conservar $p$. Esta selección es legítima para un emisor que ve $x$. No sirve para elegir una generación sin referencia y no protege cada bloque por separado.

## Presupuesto cerrado

| Parte de la trama de una foto | Bits |
| --- | ---: |
| Sumas iniciales de RGB | 491 520 |
| Cabecera con versión, modo, eje y paso | 32 |
| Cuerpo con posiciones, signos, niveles y relleno | 14 272 |
| Comprobación CRC32 del mensaje auxiliar | 32 |
| Redundancia para el error en cada palabra | 2 048 |
| **Total** | **507 904** |

En cada una de 1 024 palabras se representan catorce bits con un índice $j$ y se transmite $3j+1$ antes de un error entero de hasta una unidad en ambos sentidos. La división entera entre tres recupera el índice. Esto no protege frente a cambios arbitrarios de bits. CRC32 ayuda a detectar corrupción accidental del cuerpo, sin garantizar autenticidad. Los 63 488 bytes totales equivalen a **7,75 bits por píxel RGB**, de los cuales 0,25 son la parte adicional. Un original de este tamaño sin comprimir ocupa 196 608 bytes. La salida es con pérdida. Los ficheros de calibración y la distribución inicial del programa común no se cuentan. Se parte de una suma conocida por ambos extremos, no de un canal de retorno medido.

## Lo que ocurrió antes del nuevo examen

En cuatro fotos conocidas, el intento inicial [P35](../results/digital/pilot/prediction.md) guardó niveles en orden de posición mediante DEFLATE. Probó los pasos enteros en orden creciente hasta encontrar el primero admisible. Falló la meta del 20 % y perdió frente a bordes en la foto del foco. El paso siguiente se diseñó sabiendo ese resultado.

| Método en cuatro fotos conocidas | MSE | Reducción frente a bordes |
| --- | ---: | ---: |
| Sin pistas, contexto compartido | 107,3249 | −17,30 % |
| Bordes exactos, 18 633 B extra | 91,4970 | 0,00 % |
| Primer intento P35 | 79,0298 | 13,63 % |
| Enumeración en orden de posición | 65,1151 | 28,83 % |
| Orden por amplitud, sin desplazamiento | 61,7474 | 32,51 % |
| Orden por amplitud y desplazamiento 0,06 | 53,3918 | 41,65 % |
| Búsqueda completa G35 | 53,3201 | 41,72 % |

En las **veinte imágenes ya conocidas** del ejercicio de [G34](WAVE-KNOWN.md), incluidas las cuatro anteriores, el control completo produjo MSE 37,8183 frente a 70,0070 de bordes, una reducción de 45,98 %. Ganó en 17. Perdió en el atardecer, la casa y la retina pública. Earthrise se mantuvo fuera de la media y obtuvo 20,58 % menos error que bordes. Frente al método de dos rondas el MSE medio bajó un 21,46 %. El emisor digital aprovecha los valores completos del original para elegir el mensaje. El otro modelo simula observaciones de conteo. **Solo el precio del canal adicional es común.** No se atribuye ese porcentaje a la calidad de un sensor, de FLUX ni de una IA.

La [rotación del contraste](../results/digital/colors.json) en el ejemplo artificial dio 21,15 % en rojo y verde, rojo y azul, y verde y azul. Cada elección conservó su propio coste. La otra cara de la prueba es que se construyó un modo específico de esquina a partir de un ejemplo conocido.

## Cómo se decide fuera de la práctica

Se usa la misma colección de ochenta imágenes candidatas, los recibos de suma, las exclusiones, la separación por escena y las 100 000 remuestras dentro de grupo de [G34](WAVE-TEST.md). Se reutiliza una prueba sin ajustar sobre sus resultados. No se incorporan ochenta fotos adicionales al recuento. Se registran por adelantado los mensajes y las imágenes reconstruidas. El receptor trabaja sin referencias y se usa además un [segundo lector de combinaciones](../review/digital_decode.py) que busca cada coeficiente binomial por bisección. Los dos comparten la proyección final. Los cierres originales de G34 y su elección de rivales permanecen intactos.

Los [controles de archivo](../vida_forge/codec_baselines.py) aplican JPEG y WebP a la diferencia media de brillo respecto de la misma predicción inicial. Se prueban los cuatro factores de contraste fijados y todas las calidades enteras declaradas. Cada archivo que cabe se evalúa tras decodificar. Se admite el contexto sin alteración si nada mejora. Los dos formatos reciben su propia trama de idéntico tamaño. Esto compara un uso específico de los códecs sobre un residuo y no pretende competir con todas las configuraciones posibles de compresión fotográfica.

La decisión principal se refiere a bordes. Se reportan también el mejor método al mismo coste, el criterio simultáneo, los rivales individuales y el número de bloques exactos. Los rivales de archivo son comparaciones secundarias. La mediana, los errores por foto y las pérdidas individuales permanecen visibles.

## Reproducir

Con el entorno y las carpetas de G34, desde la raíz, en PowerShell. La primera parte usa las fuentes conocidas y el entorno de [WAVE-KNOWN](WAVE-KNOWN.md). La última orden necesita los resultados publicados de G34 y los RGB de su réplica local.

```powershell
$env:OPENBLAS_NUM_THREADS="1"
$env:MKL_NUM_THREADS="1"
$env:OMP_NUM_THREADS="1"
$env:NUMEXPR_NUM_THREADS="1"
python -m scripts.digital_pilot --training ../vida-forge-lab/data --out ../pilot.json
python -m scripts.digital_validation --training ../vida-forge-lab/data --out ../known.json
python -m scripts.digital_colors --training ../vida-forge-lab/data --out ../colors.json
$h = (Get-FileHash ../lab/wave-exam/commitment.json).Hash.ToLowerInvariant()
python -m scripts.digital_run emit --exam ../lab/wave-exam --training ../lab/data --messages ../lab/digital-messages --lock $h
$h = (Get-FileHash ../lab/digital-messages/messages.json).Hash.ToLowerInvariant()
python -m scripts.digital_run decode --inbox ../lab/wave-exam/inbox --training ../lab/data --messages ../lab/digital-messages --out ../lab/digital-predictions --lock $h
$h = (Get-FileHash ../lab/digital-predictions/outputs.json).Hash.ToLowerInvariant()
python -m scripts.digital_score --exam ../lab/wave-exam --messages ../lab/digital-messages --predictions ../lab/digital-predictions --results ../lab/wave-scores --wave ../lab/wave-output --out ../lab/digital-scores --lock $h
```

## English

G35 is a digital coding control. A sender with full RGB access selects a message for a receiver that only knows the initial noisy sums, a public calibration recipe and 2,048 additional bytes. Enumerative coding charges for every transmitted position. The digital implementation also pays for amplitudes, direction, signs, framing, checksum and protection against bounded integer noise. At 256 × 256 the two fields together require 63,488 bytes or 7.75 bits per RGB pixel. This is a lossy representation.

On four known tuning examples the initial DEFLATE baseline reduced mean error by 13.63% against edge queries. The new implementation reached 41.72% on those four. On the known twenty including them it reached 45.98%, with three failures. These numbers are exploratory. The separate test reuses the eighty G34 inputs with a frozen procedure and measures communication under different acquisition assumptions. It makes no claim of physical or generative superiority.
