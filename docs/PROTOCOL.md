# Protocolo 1 · Frozen evaluation plan

## Objetivo

Determinar si la retroalimentación mejora la restauración o evita estropear partes inicialmente correctas. El plan se congela después de un piloto exploratorio de cuatro cartas y siete fotografías de desarrollo. Solo el restaurador pequeño y los métodos clásicos participan en este examen. La generación abierta de FLUX tiene otra batería y otros costes.

### Hipótesis fijadas antes de calificar

1. La corrección local C reduce el error absoluto medio frente al método clásico E en las diez escenas GB82.
2. La red D reduce el daño frente a D0 en esas mismas escenas. Se publicarán siempre el error absoluto medio, las reparaciones y la fracción que cambió junto a este contraste. Una política que se abstiene de todo puede ocultar regresiones.

Estos contrastes y los intervalos son exploratorios. Se informarán efectos opuestos o nulos. Las 24 cartas de prueba constituyen otra población, Earthrise es un caso individual y los ocho pares ambiguos prueban un límite matemático. Sin agregación entre poblaciones. Los recortes de una escena nunca cruzan particiones. No se mide generalización a cámaras, formatos RAW ni preferencias humanas.

### Métodos y presupuesto

| ID | Entrada e intervención |
| --- | --- |
| A | Entrada o repetición de píxeles para reducción 2× |
| E | Método clásico central apropiado al operador |
| B | E y tres candidatos clásicos, selección global por error predicho con restricción de medición |
| C | Mismo banco, cambios locales con mejora predicha mayor de 0,0005 por píxel, hasta tres propuestas y parada por estancamiento |
| D0 | Red residual entrenada por error cuadrático |
| D | Misma red, inicialización y lotes con penalización adicional por dañar zonas fiables |

B y C usan las mismas cuatro propuestas en total, incluido E. La búsqueda se detiene antes si la máscara está vacía o hay dos rechazos consecutivos. Cada paso aceptado debe bajar la estimación de MAE más de 0,000001 y evitar aumentar el exceso respecto del límite del operador tanto frente al inicio como frente al mejor actual. Cuando el exceso inicial es positivo la regla solo exige no aumentarlo. El límite se expresa en RGB normalizado. Ver [verificador](../vida_forge/verifier.py).

D y D0 consumen 900 actualizaciones cada una, lotes de 8 parches 40×40, AdamW y 16 707 parámetros entrenables por red. Convoluciones replicadas, anchura 24 y máscara conocida para exposición y pérdida parcial. Pérdida media por píxel con e = error cuadrático medio de los tres canales y a = error absoluto medio por píxel. D agrega a e(D) el término 4 · 1[a(E) ≤ 0,025] · máx(0, e(D) − e(E)). La función se deriva respecto a la propuesta. Los umbrales usan la referencia solo en entrenamiento o calificación. Los más de 16 000 parámetros se guardan localmente.

**Calibración.** Se generan 64 escenas sintéticas de entrenamiento con semilla inicial 770013 y 32 escenas distintas para el verificador con semilla inicial 880013. Una escena de cada tres es una carta. Las demás son dibujos multicapa. Se calcula una tabla de MAE y P(a > 0,1) para cada experto usando operador, detalle local, desacuerdo y pérdidas, con regularización de 64 observaciones hacia el promedio de cada operador. La tabla tiene 1024 grupos posibles. Los grupos vacíos heredan la media de su operador. El riesgo es empírico y puede fallar al cambiar la distribución. El verificador nunca recibe las fotografías de referencia del examen.

**Presupuesto real.** La predicción compartida calcula los cuatro clásicos, dos redes y la tabla una vez por observación. El coste extra de cada búsqueda se informa aparte. No se asignan tiempos independientes a algoritmos que compartieron cálculo. La memoria residente se muestrea entre casos y no representa el máximo instantáneo. Los registros de ejecución no miden energía. Los tiempos de una reanudación se refieren a la última sesión indicada.

### Examen y cierre

Los archivos [del manifiesto](../data/manifest.json) se cotejan por SHA-256. Se corrige la orientación, se convierte a RGB y se hace un recorte central cuadrado con remuestreo Lanczos a 192×192. Las cartas nacen a esa resolución. De cada original se derivan en forma independiente las [ocho degradaciones](RESTORE.md). Se preparan (24 + 10 + 1) × 8 + 8 = 288 mediciones. Solo se conserva una medición por par ambiguo. Las 24 cartas comparten la familia de dibujos del entrenamiento, con nuevas semillas. Las fotos externas no pertenecen a esa familia.

El programa de preparación crea 32 bytes aleatorios y separa las semillas del resto de los datos. Cada semilla se deriva mediante SHA-256 del secreto, una barra y el identificador. El [compromiso](../results/commitment.json) publica las huellas del código, la clave y las mediciones antes de revelar las respuestas. El reconstructor se ejecuta como otro proceso y recibe un directorio con matrices observadas e identificadores opacos, parámetros del operador y un directorio de modelos. No recibe la ruta de la clave ni las fotos. La calificación exige cerrar todas las respuestas y comprobar sus huellas, regenera cada referencia y confirma su observación. Es una separación de funciones para evitar filtraciones accidentales. No constituye una caja de seguridad frente a un proceso hostil con acceso al mismo disco. Una semilla revelada para reproducción pierde el carácter de examen nuevo. Para otro examen hay que generar una nueva.

### Medidas y análisis

Se reportan MAE, PSNR sobre RGB en [0,1], SSIM, error de color y bordes, exceso de alta frecuencia, consistencia al repetir la medida, riesgo, cobertura y calibración. Las medidas se calculan de nuevo con el [evaluador independiente](EVALUATOR.md). Los promedios de PSNR son medias de dB por imagen y se omiten los valores infinitos de coincidencias exactas. El daño es la fracción de **todos** los píxeles con a(E) ≤ 0,025 y a(candidato) > 0,05. Las reparaciones son la fracción con a(E) > 0,05 y a(candidato) ≤ 0,025. Se informa además la fracción que cambió respecto de E.

El verificador declara un píxel de riesgo alto con probabilidad estimada ≥ 0,5. El riesgo de las regiones aceptadas se registra junto a la cobertura. Al fijar 80 % se acepta el 80 % de menor riesgo estimado, con desempate en orden de lectura. Las regiones ambiguas por física se registran por separado. Las cartas informan aciertos, errores y abstenciones sobre cada matriz de 256 bits, así como información mutua empírica entre el bit y la decisión ternaria. El lector de seis caracteres recibe la segmentación conocida y usa plantillas del mismo tipo de letra. Su error en la referencia se informa como control. Este lector no mide lectura de texto libre.

Para cada colección se promedia primero la diferencia pareada sobre los ocho operadores de cada original. El intervalo percentil del 95 % se obtiene remuestreando escenas completas con reemplazo 10 000 veces y semilla 418293. Una sola escena no recibe intervalo. No se tratan los píxeles como ensayos independientes. Los intervalos son descriptivos, sin ajuste por multiplicidad. No se seleccionan hiperparámetros después de observar el examen.

### Control de imposibilidad

Con promedio de bloques 2×2, dos imágenes x± = z ± d dan la misma medida si d tiene media cero en cada bloque. Para cualquier propuesta g fija, el promedio de ambos errores cuadrados es MSE(g,z) + MSE(d,0). En los gemelos cada componente de d tiene módulo 1/8, por tanto el piso es 1/64. Para una media y la intensidad de un píxel pertenece a [máx(0,4y−3), mín(1,4y)]. La mitad de esa amplitud, promediada en RGB, es un límite minimax local para error absoluto sobre valores continuos. Si supera 0,1 se rechaza certificar el detalle. Un acierto fortuito no invalida la cota. La ambigüedad física y la probabilidad aprendida se informan por separado.

## English

We freeze the code, models, metrics and scoring rules after a development pilot. The two exploratory comparisons on ten external GB82 scenes are local selection C minus classic E in MAE and the protected loss D minus plain D0 in damage. Damage counts pixels going from mean absolute RGB error ≤ 0.025 under E to > 0.05, divided by all pixels. Repairs reverse both cutoffs. Report both with MAE. Each source is separate. Earthrise is a single example. Neither a synthetic chart nor a crop counts as an independent photograph.

The blind process receives only sensor measurements, operator parameters and trained models. All predictions are locked and checked before regenerating the answers. A public commitment precedes disclosure. This guards against accidental leakage on a shared computer. The key is revealed for replay only after scoring. Fresh exams require fresh seeds. We test 24 new charts, ten GB82 photos, one NASA photo, eight operators per scene and eight ambiguous observations. B and C share the same four classical candidates. D0 and D share architecture, initialization, batches and 900 updates. Selection uses a 32-scene synthetic calibration set independent of 64 training scenes. No photos train the models.

Average paired differences across eight operators within each scene. Bootstrap scenes with replacement 10,000 times using seed 418293. Report percentile 95% intervals for groups with more than one scene. No multiple-comparison adjustment. The two indistinguishable originals have a pairwise MSE floor of 1/64. Calibrated risk and physical non-identifiability are different. Character recognition uses known segmentation and font. Text-to-image generation is a separate exploratory study.
