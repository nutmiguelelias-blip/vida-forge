# G28, G29 y G30 · Reglas de calificación de las reconstrucciones

[Plan inicial](WINDOW-PROTOCOL.md) · [Suplemento minimax](ROBUST.md) · [Precisión de las lecturas](ROUNDING.md) · [Comandos](WINDOW-REPLAY.md)

### Separación de responsabilidades

1. El [productor de lecturas](../scripts/window_exam.py) simula dos canales con errores enteros independientes de radio uno. Solo el primero llega al predictor. El original y el auxiliar completo esperan en otro directorio. Se compara el compromiso inicial con su copia pública.
2. Los [generadores](../scripts/window_condition.py), [Tiny-SD](../scripts/window_tiny.py) y [controles](../scripts/window_controls.py) guardan sus salidas. Se comprobarán dimensiones, plan de pasos, semillas efectivas, referencias de modelo, emparejamiento y huellas mediante un [validador](../scripts/window_integrity.py). La mejora nativa de los modelos se evalúa **antes** de cualquier intervención local.
3. El [selector](../scripts/window_queries.py) fija todas las solicitudes con las respuestas aún ocultas. Se registra una huella de los artefactos, el código y las máscaras. Cada pregunta tiene exactamente 1 638 posiciones. De las ocho estrategias, seis corresponden a G28, una a G29 y otra a G30. Las ocho se comparan a coste idéntico. Las dos semillas del mismo método comparten máscara.
4. El emisor libera únicamente los símbolos de las posiciones solicitadas por cada política. El [reconstructor](../scripts/window_restore.py) recibe por separado cada respuesta, parte de la misma proyección y comprueba que no se modifique lo demás. Guarda todas las salidas numéricas, incluidas las de coma flotante, y fija sus huellas. No conoce el original.
5. El [calificador](../scripts/window_grade.py) recibe la huella anterior y rechaza cambios. Solo entonces abre la reserva. La capa de evaluación se separa de la de predicción en el código y en el procedimiento. Ambas se ejecutan en una misma máquina sin aislamiento criptográfico. Una huella por sí sola no acredita el momento de creación ni el origen de un archivo.
6. Un [segundo programa](../scripts/window_external_audit.py), escrito por otro agente con NumPy sin importar el código de evaluación, recalcula MSE, MAE y la fracción de sumas incompatibles desde los archivos, revisa la cobertura del conjunto y comprueba las posiciones modificadas. Una revisión interna automatizada sigue necesitando una réplica externa.

### Banco de predicciones

Se conservan dos semillas por escena en las ramas principales. Cada registro de costes distingue las llamadas compartidas. Al comienzo del trayecto de Base, las cuatro ramas protegidas tienen un estado idéntico. La primera velocidad se calcula una sola vez y se reutiliza antes de aplicar las ganancias. En los pasos siguientes cada rama depende de su propio estado. La rama de texto no lleva este anclaje.

| Código | Propuesta |
|---|---|
| `frozen` | Klein Base sin adaptación. |
| `plain`, `protected` | Ajustes de salida de rango cuatro, sin y con protección de regiones fiables del piloto. |
| `uniform`, `volume`, `shuffle` | Anclaje en la trayectoria protegida, con ganancia uniforme, alineada al volumen o permutada. |
| `fast` | Edición por Klein rápido con cuatro pasos, sin equiparar su coste al modelo Base. |
| `tiny` | Tiny-SD condicionado a la misma entrada visual, últimos seis pasos de cincuenta. |
| `nearest`, `classic` | Promedio repetido y remuestreo clásico E. |
| `net`, `guard` | Restauradores previos D0 y D, entrenados solo con imágenes sintéticas. |
| `draw` | Muestreo uniforme de cuádruplas compatibles. Es un control de detalle plausible bajo el sensor, sin modelo de fotografía. |
| `rounded`, `brightness`, `edge_rank` | Controles de precisión G30. Únicamente primera semilla y etapas nativa y proyectada. |

Se evalúan 13 propuestas principales por 20 escenas por dos semillas por 13 etapas. Las 6 760 filas resultantes incluyen controles deterministas repetidos para alinear el diseño. La tabla suplementaria de tres señales añade 120 filas. Un método repetido no aporta una escena adicional. Se agrupan por escena y nunca se tratan los píxeles como muestras independientes.

Las etapas son salida nativa, recorte conservador por píxel, proyección continua, proyección entera, aceptación por daño certificado y ocho formas de obtener una segunda lectura. La etiqueta `volume` en la columna de método identifica una intervención durante la generación. La misma etiqueta en la columna de etapa identifica un criterio de adquisición posterior. El informe siempre conserva las dos columnas.

### Medidas independientes del criterio de selección

Cada valor RGB está en el intervalo de 0 a 255. Se comparan [medidas separadas](../scripts/window_metrics.py). Menos es mejor en las pérdidas. Más es mejor en PSNR y SSIM. La diversidad, las reparaciones y la cobertura requieren interpretación conjunta con los errores.

| Campo | Definición |
|---|---|
| `mse`, `mae` | Media de cuadrados y de valores absolutos de las diferencias, sobre todos los canales y píxeles. |
| `psnr` | $10\log_{10}(255^2/\mathrm{MSE})$. Se deja sin valor finito para MSE cero. |
| `ssim` | SSIM por canales, ventana 7 × 7 y rango de datos 255. |
| `lpips` | Distancia complementaria LPIPS-Squeeze 0.1, pesos por huella, entradas RGB reescaladas a [0,1]. No representa votación humana. |
| `violation`, `sum_excess` | Fracción de cuádruplas por canal con suma fuera de la banda en más de $10^{-7}$ y media de la distancia sobrante a la banda. |
| `extra_detail`, `lost_detail` | Exceso y déficit de valor absoluto del residuo de luminancia después de un desenfoque gaussiano de desviación 1. |
| `unsupported` | Fracción de píxeles con exceso de ese residuo superior a 12,75. Es un indicio de detalle sin respaldo, no una lectura semántica ni una prueba de engaño. |
| `repetition`, `extra_repeat` | Máxima correlación positiva normalizada del residuo en los retardos del evaluador inicial, y aumento positivo frente al original. |
| `damage`, `repair` | Fracción de todos los píxeles que pasan de error absoluto medio RGB ≤2,5 % del rango a >5 % o en sentido inverso frente a la salida nativa del método. Los campos `relative_` usan como referencia común la salida nativa congelada. |
| `quad_hurt`, `quad_improved` | Conteos de cuádruplas por canal cuyo error cuadrático sumado aumenta o disminuye en más de $10^{-7}$ respecto a la propuesta nativa. |
| `covered`, `covered_correct` | Fracción de posiciones que quedan determinadas de forma única por datos disponibles, y fracción de todas las posiciones que además coinciden con la referencia. |
| `fully_recovered`, `unproved_equal` | Fracción de posiciones con los doce valores exactos y fracción de coincidencias en posiciones aún ambiguas. El segundo grupo puede deberse a la suerte. |
| `seed_gap`, `unqueried_gap` | Media de diferencias absolutas entre las dos realizaciones en toda la imagen y en las posiciones ambiguas sin consultar. Se conservan ambos números porque pedir un dato elimina diversidad donde se responde. |
| `pair_bound` | Cota minimax del MSE medio de ambas propuestas proyectadas tras sustituir las posiciones consultadas. Evalúa el mismo original posible para ambas realizaciones. |

Se mide el error de las posiciones de menor volumen a coberturas fijas del 10, 50, 90 y 100 % para estudiar la abstención. No se interpreta ese volumen como una probabilidad calibrada. En las cartas, el lector de celdas usa una media de los 4 × 4 píxeles centrales y deja sin decidir valores estrictamente entre 35 % y 65 % del rango. Solo aquí hay una imagen original para comparar los 256 bits. Se conservan los recuentos de aciertos, errores y abstenciones por separado. En texto libre [no existe esa clave](WINDOW-READERS.md).

### Inferencia y límites

Se promedian las dos semillas de cada fotografía y se restan los valores del control emparejado. En los contrastes de G30 entre trayectorias se restringen ambas ramas a la primera semilla. Para cada remuestra se toman con reemplazo ocho fotos de GB82, cuatro objetos y cuatro diseños del Smithsonian, cada grupo por separado. Se mantienen los pares y se calculan 10 000 medias con semilla 712634. Las cuatro cartas sintéticas se remuestrean en un grupo aparte. Los límites de los intervalos son percentiles 2,5 y 97,5. La reducción relativa usa el cociente de medias y queda sin estimar si se anula el denominador de una remuestra.

La salida `paired.csv` muestra diferencias candidato menos control. Se consideran principales los contrastes previstos en [G28](WINDOW-PROTOCOL.md), [G29](ROBUST.md) y [G30](ROUNDING.md). Las demás comparaciones ayudan a explorar fallos. Los intervalos no se corrigen por comparaciones múltiples y una señal aislada no acredita un récord. Se conservan las ocho políticas y todos los controles aunque alguno resulte desfavorable.

## English

The comparison separates native output, conservative clipping, continuous and quantized projection, certified changes and eight equal-budget query policies. All primary methods use two seeds per scene. Three additional guidance controls use the same first seed. Fixed logical budgets do not imply equal computation between architectures. Method and postprocessing columns are distinct. All answers are sealed by digests before reference grading. We average seeds within scenes and bootstrap intact scene pairs 10,000 times within source strata. Four synthetic charts are a separate group. Relative reductions use ratios of means. Coverage is reported together with accuracy. Exact matches at ambiguous locations are identified separately. Pixel, perceptual and physical metrics have no arbitrary combined score. Exploratory intervals do not correct for multiple comparisons. A separate NumPy script checks the saved arrays without calling the predictor or grader.
