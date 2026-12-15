# G34 · Una prueba nueva para el resultado del 31,22 %

[Origen del reto](WAVE-KNOWN.md) · [Diez predicciones](../results/wave/prediction.md) · [Fuentes y crédito](../data/wave-commons.json) · [Implementación](../vida_forge/wave.py) · [English](#english)

¿Puede una segunda lectura pequeña salvar más detalle que leer perfectamente unas pocas zonas? Se contrasta un resultado comunicado previamente con una colección nueva. El objetivo es reducir al menos 20 % el error cuadrático medio frente a 1 638 bloques exactos elegidos por bordes. La comparación frente al mejor rival que gasta el mismo número de bytes responde a otra pregunta. Esta prueba de adquisición digital no adapta FLUX.

## Muestra decidida antes de reconstruir

Se eligieron 80 fotos, diez en cada grupo de montañas, bosques, cascadas, flores, fruta, puentes, barcos y edificios. Se descargaron 15 775 086 bytes de versiones de Wikimedia Commons de hasta 960 píxeles de ancho solicitados. El registro de las [imágenes destacadas](https://commons.wikimedia.org/wiki/Commons:Featured_pictures) no es un muestreo al azar de todas las fotos del mundo. Las categorías pueden incluir otros sujetos. Hay 63 créditos normalizados, con un máximo de dos aportaciones por crédito y una por grupo. Las escenas tienen autores, temas y tratamiento fotográfico diversos. Pueden quedar dependencias entre ellas.

La [selección](../scripts/wave_catalog.py) ordena los identificadores JPEG por la huella registrada. Se examina la licencia del archivo individual, se excluyen créditos ausentes o de formato ambiguo, fotos pequeñas, archivos superiores a dos millones de bytes y duplicados. Los manifiestos anteriores descartan coincidencias SHA-256. Se comparan huellas perceptuales de 63 bits de la imagen completa y del recorte, también reflejadas. Distancia de Hamming de 9 o inferior activa la exclusión. El mínimo preliminar fue 12. Las comprobaciones frente al material que todavía estaba reservado consumen solo las firmas obtenidas **después** de la evaluación de los estudios correspondientes. La [auditoría](../review/source_overlap.py) coteja 3 160 pares internos y 8 320 cruces con 104 imágenes anteriores, antes de que el calificador de G34 pueda leer los errores. Si aparece una alerta se conserva además la sensibilidad sobre los 80 casos completos, sin reemplazar archivos.

Los títulos identificaron tres motivos que se repiten en vistas distintas, el monte Shasta, Meenikunno y el HMS Belfast. Además del análisis completo se informa la sensibilidad al quitar la segunda vista de cada par. Se conservan las primeras en el orden del catálogo. Son controles de similitud. Ni los títulos ni las huellas prueban independencia absoluta.

Las licencias [CC BY](https://creativecommons.org/licenses/by/4.0/) y [CC BY-SA](https://creativecommons.org/licenses/by-sa/4.0/) se registran con su versión y enlace por archivo. Se respeta el crédito adicional al jardín Chanticleer en la imagen correspondiente. La [ficha de Commons](https://commons.wikimedia.org/wiki/Commons:Reusing_content_outside_Wikimedia) explica el alcance de los permisos. Esta distribución contiene programa, cifras y referencias. Se conservan fuera del repositorio los originales, los recortes, las predicciones, los parámetros y las transcripciones binarias. No se extiende MIT a las imágenes.

## Dos rondas con un bit extra por bloque en promedio

1. El recorte de cada JPEG usa la orientación registrada, conversión a RGB8 y el centro a 256 × 256 con Lanczos. El emisor conserva estos píxeles. Por bloque de 2 × 2 y cada canal se registra la suma con error uniforme en {−1, 0, 1} y sin saturación. Cada entero se guarda en diez bits con desplazamiento 1.
2. Se estima el detalle en función de ocho sumas vecinas con la regresión de [G33](SEQUENCE.md). Para los tres contrastes de Haar, horizontal, vertical y diagonal, se estima la magnitud usando 37 características locales y una regresión con penalización cuadrática unitaria. Los 40 intervalos por eje del lote de desarrollo dan dos amplitudes de corrección, la media absoluta del residuo y la media del extremo por encima de 1,2 veces la primera. Solo se usan los siete ejemplos previos de desarrollo. El plan y las escalas se calculan antes de interrogar la foto.
3. Cada índice señala una de 49 152 combinaciones de lugar y eje. Si $p$ es la proporción de brillo real en el lado positivo de un contraste y $q$ la proporción predicha, ambos se calculan con la suma de los tres canales digitales. En zonas sin brillo se fija la proporción a 1/2. Si $S$ es la suma predicha del bloque y $m$ la amplitud media, el umbral es $t=7,2m/\max(S,1)$. Se ordenan los ejes por $m$ decreciente y con desempate estable.
4. Se consultan las 10 752 primeras magnitudes. De los avisos positivos se escogen como máximo los primeros 3 584. Si faltan avisos, las posiciones restantes se toman de los siguientes ejes sin consultar. En la segunda ronda se pregunta el signo en esas 3 584 posiciones. Se usa la amplitud alta para los avisos y la media para el resto. Se aplica la misma corrección a los tres canales. La respuesta entera se proyecta al intervalo de la suma inicial.
5. El receptor recomputa posiciones y salida sin acceder al original. Se comprueban también los planes fijos y adaptativos de G33, los esquemas disperso, de grupos y de paquetes, la repetición, los controles de contexto y los bordes con sus mensajes reales. El cierre incluye la huella de cada mensaje, de la secuencia de consultas y de los RGB reproducidos. En cada etapa se verifican los archivos antes de reutilizarlos tras una interrupción.

## Qué significa la simulación

Para cada pregunta se sortean $n\sim\mathrm{Poisson}(\lambda)$ detecciones y luego $b\sim\mathrm{Binomial}(n,P)$. El estimador de proporción es $b/\max(1,n)$, incluido el convenio cero sin detecciones. Cuando se pide el signo o se usa el contador directo, $P=p$. El contador directo compara el valor observado con $q$ para el signo y su desviación absoluta respecto de $q$ con $t$ para la magnitud.

Para la magnitud del modelo de dos modos se ensaya

$$P=(\sqrt{p(1-q)}-\sqrt{(1-p)q})^2+2(1-V)\sqrt{p(1-p)q(1-q)}.$$

Se contrasta la proporción observada con $2(1-V)q(1-q)+t^2/\max(4q(1-q),0{,}001)$ recortado a [0,1]. Este segundo umbral procede del piloto y es una aproximación. $V$ es visibilidad en un modelo idealizado. Una proporción de intensidad de un JPEG no revela la fase óptica. También es posible simular estas distribuciones con computación clásica. No se comparan sensores físicos, potencia, tiempo real de adquisición ni ventajas cuánticas.

| Canal | Preguntas de amplitud + signo | Envío extra, ida y vuelta | Detecciones esperadas por ejecución |
| --- | ---: | ---: | ---: |
| Dos rondas con historial compartido | 10 752 + 3 584 | 2 048 B | 58 720 256 |
| Retorno explícito | 630 + 210 | 2 011 B | 3 440 640 |
| Retorno con igual luz total | 630 + 210 | 2 011 B | 58 720 256 |
| Signos fijos | 0 + 14 336 | 2 048 B | 58 720 256 |
| Magnitud y signo en los mismos ejes | 7 168 + 7 168 | 2 048 B | 58 720 256 |
| Bordes exactos | 1 638 bloques de tres canales | 18 633 B | Sin modelo de detecciones |

A todos se añaden 61 440 B de primera lectura. Los esquemas comparten calendario y calibración. En la ruta principal ambos extremos deducen las direcciones de los bits de respuesta. Las 14 decisiones por palabra se convierten en un índice $j$. Se transmite el entero $3j+1+\epsilon$ en 16 bits, con $\epsilon$ en {−1, 0, 1}. Se cobra la redundancia y se recupera el índice por división entera entre tres. La variante de retorno transmite además cada índice de lugar y eje en un entero protegido de 18 bits. Las dos rondas consumen 1 418 y 473 bytes de retorno, con cuatro bits de relleno en cada ronda. Se suman 120 bytes de respuestas y quedan 296 bits sin usar bajo el límite. Exigir el retorno de todos los índices es un protocolo concreto. No es un límite teórico.

## Controles y análisis

Se mantienen los 4 096 conteos esperados por consulta y $V=1$ como candidato. Los controles de conteo directo, signos fijos y pares están sometidos al mismo presupuesto de detecciones. Se exploran por separado 64, 128, 512, 1 024 y 2 048 detecciones, y visibilidades desde cero hasta 0,999. El control digital lee proporciones sin ruido de conteo. Las semillas de las tres realizaciones se derivan de los identificadores y de las etiquetas del [registro previo](../results/wave/prediction.md). La segunda terna queda fuera de la media primaria. Cada foto cuenta una vez.

Se remuestrean 100 000 veces fotos completas con reemplazo dentro de los ocho grupos, semilla 34261215. La estimación principal es $100(1-\bar A/\bar B)$, donde cada media usa el MSE de cada foto en RGB8 y las mismas realizaciones cuando procede. Los intervalos descriptivos se basan en los percentiles 2,5 y 97,5. Se informa por separado si el valor observado alcanza el 20 % y si lo sostiene el extremo inferior. Frente a familias se usa el menor MSE **medio** de sus integrantes, recalculándolo en cada réplica. Se publica además una banda simultánea basada en la desviación absoluta máxima. El coste en bytes no equipara los supuestos físicos.

En la comprobación previa de desarrollo, un ensayo pasó al emisor una lectura auxiliar sin el desplazamiento requerido por el transporte. Se detectó al exigir la misma cifra por foto. La corrección aplica el desplazamiento exclusivamente al empaquetar. El guion de prueba también usó por error el mismo nombre para el diccionario de controles y una máscara. Separamos ambos y exigimos que los 1 638 bloques consultados sean exactos. La receta de detección y los controles se fijan antes del nuevo examen.

## Repetir

Desde la raíz, prepara las siete entradas de desarrollo con `python -m scripts.fetch_data --dest ../lab/data --split all` y las dependencias de [la prueba anterior](WAVE-KNOWN.md). Fija a 1 los hilos de OpenBLAS, OMP, NumExpr y MKL. Usa el catálogo fijado, ya que las categorías en línea pueden cambiar. Un archivo externo con otra huella detiene la reproducción.

```powershell
python -B -m scripts.wave_validate --training ../lab/data --out ../lab/validation.json
python -B -m scripts.wave_run prepare --download --data ../lab/wave-input --exam ../lab/wave-exam
$h = (Get-FileHash ../lab/wave-exam/commitment.json).Hash.ToLowerInvariant()
python -B -m scripts.wave_run send --training ../lab/data --exam ../lab/wave-exam --messages ../lab/wave-messages --lock $h
$h = (Get-FileHash ../lab/wave-messages/packets.json).Hash.ToLowerInvariant()
python -B -m scripts.wave_run receive --training ../lab/data --inbox ../lab/wave-exam/inbox --messages ../lab/wave-messages --out ../lab/wave-output --lock $h
$h = (Get-FileHash ../lab/wave-output/predictions.json).Hash.ToLowerInvariant()
python -B -m scripts.wave_score --exam ../lab/wave-exam --messages ../lab/wave-messages --predictions ../lab/wave-output --cross results/wave/overlap.json --out ../lab/wave-scores --lock $h
```

La validación usa además cuatro ejemplos externos conocidos. Para ejecutarla hacen falta los archivos de `scripts.fetch_data --split all`. El informe final de solapamiento se añade solo después de completar las dos baterías. Se puede reproducir usando las dos órdenes de `review.source_overlap` en un laboratorio que contenga las evaluaciones anteriores. Se publican los recuentos, sin las firmas locales.

## English

The registered comparison tests a two-pass optical simulation on eighty new photographs in eight groups. It requires a measurement provider holding the original. A 30-bit sum record per 2 × 2 block is common. One additional physical bit per block on average covers 10,752 magnitude decisions and 3,584 sign decisions at 4,096 expected detections per query. Explicitly transmitting every address under the same limit leaves 840 questions, including byte alignment for both rounds. Each image is the sampling unit. The point estimate, paired interval and comparison to the strongest protected alternative are separate. The simulation does not establish a quantum advantage. See the individual Commons credits and licenses in the linked manifest.
