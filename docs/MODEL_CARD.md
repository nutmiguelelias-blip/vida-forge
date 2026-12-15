# VIDA Forge · Ficha de modelos / Model card

[Español](#español) · [English](#english) · 2026-12-15

## Español

**Uso experimental.** ¿Cuándo conviene cambiar un píxel? En diez fotos externas, la red protegida estropeó menos píxeles y también arregló menos. Al generar desde texto, los tres modelos Base dibujaron un tablero donde se pedían celdas aleatorias. Estas pruebas permiten estudiar errores en condiciones controladas. Conserva siempre el original. Una imagen convincente puede contener detalles falsos y carece por sí sola de valor probatorio.

### Restauración con una degradación conocida

El [control clásico E](RESTORE.md) usa reglas fijas sin entrenamiento. Elige el método según la degradación simulada, entre ellas ruido, JPEG, desenfoque, movimiento, reducción, exposición, zonas ausentes y distorsión. Por ejemplo, interpola para rellenar huecos. Los modelos [D0 y D](../vida_forge/learn.py) predicen un cambio sobre E a partir de cuatro propuestas clásicas, la zona editable, el detalle local y el tipo de degradación. Devuelven RGB en [0, 1].

Cada red tiene cuatro capas de convolución y 16 707 parámetros. Compartieron inicialización, 64 escenas sintéticas, lotes de ocho parches de 40 × 40 y 900 actualizaciones AdamW en CPU con semilla 770013. D0 minimiza el error cuadrático. D añade una penalización de peso cuatro cuando aumenta ese error en píxeles que E ya estimaba bien. La referencia sirve para entrenar y calificar. El predictor recibe solo los datos observados y los ajustes del operador. La selección local C se calibró aparte con 32 escenas sintéticas.

[Entrenamiento](../results/training.json) · [Protocolo](PROTOCOL.md) · [Resultados por imagen](../results/exam-v1/rows.csv) · [Resumen](../results/exam-v1/summary.json)

En diez fotos GB82 con ocho degradaciones por foto y una inicialización, D redujo el error absoluto medio (MAE) un 12,7 % frente a D0. El daño bajó del 0,391 % al 0,153 % y las reparaciones del 1,105 % al 0,639 %. El daño cuenta los píxeles que pasan de error absoluto medio RGB ≤ 0,025 con E a > 0,05 con la red. La reparación invierte esos límites. Ambos porcentajes usan todos los píxeles. La ventaja de C sobre E en MAE fue inconclusa. En [20 objetos del Smithsonian](REPLICATION.md) con cinco pares de entrenamientos, el MAE de D bajó un 4,34 % frente a D0 y las reparaciones bajaron un 37,67 % [según el informe](../results/museum/report.json).

### Generación y adaptación

- **FLUX.2 Klein 4B rápido.** Se mantuvieron los pesos de Black Forest Labs. El [registro de 18 casos](../results/generation.json) incluye generación y edición. Por ejemplo, el reloj 12583 usó 384 × 384, cuatro pasos y guía 1. En la [galería](figures/README.md), el sufijo `-after` identifica una intervención posterior. Dos ejemplos de libros quedaron iguales. Modificar píxeles al final no demuestra aprendizaje del generador.
- **FLUX.2 Klein Base 4B.** Se comparó el original congelado con dos adaptaciones de rango cuatro de la última capa, cada una con 12 800 parámetros entrenables. Se usaron 16 cartas sintéticas de 256 × 256, tres niveles de ruido por carta y 240 actualizaciones en CPU. El ajuste simple minimiza el error cuadrático de la velocidad que predice el modelo. El protegido penaliza además empeorar el cuarto de posiciones internas con menor error inicial. El [experimento de atención](LORA.md) es distinto y no se completó su entrenamiento.
- **Prueba parcial.** En doce cartas nuevas agrupando los tres niveles por carta, el MAE de un paso fue 0,146489 con Base, 0,145666 con el ajuste simple y 0,145642 con el protegido. La diferencia protegido menos simple fue −0,000024 con intervalo del 95 % [−0,000366, +0,000266]. La ventaja es inconclusa. El error cuadrático de velocidad aumentó frente al simple. Esta prueba suministró parte del original.
- **Solo texto.** Con la semilla 412906, 50 pasos y guía 4, se observó repetición en las tres variantes y faltó una secuencia legible de seis caracteres. Se eligió la región tras mirar las salidas. Un solo ejemplo no mide la frecuencia de fallo.

[Diseño](BASE-PROTOCOL.md) · [Ajuste](../results/head/fit.json) · [Evaluación](../results/head/report.json) · [Generación](../results/head/generation.json) · [Imágenes y reproducción](BASE-RESULTS.md)

### Alcance y permisos

Los [protocolos de ventanas](WINDOW-PROTOCOL.md) distinguen generación, corrección y mediciones adicionales. Esta ficha no presenta resultados de G28 ni G29. [Tiny-SD de Segmind](THIRD-MODEL.md) figura como control exploratorio previsto con U-Net y CLIP, 12 archivos de unos 1,06 GB y licencia CreativeML Open RAIL-M. Igualar semilla y resolución entre arquitecturas no iguala el coste.

El [código propio](../LICENSE) usa MIT. Los [modelos Klein, componentes y versiones](FLUX.md) se documentan por separado bajo Apache-2.0, con unos 16 GB de tensores por variante. Estas licencias no acreditan los derechos de las imágenes de preentrenamiento ni conceden permisos generales sobre las salidas. Las [fotos externas](DATA.md) tienen condiciones individuales, entre ellas CC0 para la selección GB82. Ninguna foto entrenó las redes o adaptaciones propias descritas aquí. Las versiones de software, el equipo y la precisión pueden alterar las salidas. Si dos originales producen la misma observación, la coincidencia con uno de ellos puede deberse al azar. Evita inferir hechos médicos, forenses o históricos de una reconstrucción.

## English

**Intended use.** Study when changing a pixel helps under controlled conditions. The protected restorer damaged fewer pixels and repaired fewer too. All three Base variants drew a regular board when asked for random cells. Preserve the original. Plausible details can be false. Avoid medical, forensic or historical conclusions from a reconstruction alone.

### Restoration with known degradation

[Classical baseline E](RESTORE.md) uses fixed rules for blur, motion, JPEG, noise, downsampling, exposure, missing regions and distortion. The [D0 and D networks](../vida_forge/learn.py) predict a correction to E using four classical proposals, an edit mask, local detail and the degradation type. Output is RGB in [0, 1]. Each has four convolutional layers and 16,707 parameters. Both shared initialization, 64 synthetic scenes, batches of eight 40 × 40 patches and 900 CPU AdamW updates with seed 770013. D0 minimizes squared error. D adds a penalty of weight four for increasing squared error on pixels E already estimated well. Only training and scoring use the reference. Local selection C used 32 separate synthetic scenes for calibration.

Across ten external GB82 photos with eight degradations each and one initialization, D reduced mean absolute error (MAE) by 12.7% versus D0. Damage fell from 0.391% to 0.153% and repairs from 1.105% to 0.639%. Damage counts pixels moving from RGB MAE ≤ 0.025 under E to > 0.05 under the network. Repairs reverse the thresholds. Both use all pixels as denominator. The MAE advantage of C over E was inconclusive. On [20 Smithsonian objects](REPLICATION.md) with five paired training runs, D reduced MAE by 4.34% and repairs by 37.67% versus D0.

[Training](../results/training.json) · [Protocol](PROTOCOL.md) · [Scene records](../results/exam-v1/rows.csv) · [Summary](../results/exam-v1/summary.json) · [Replication](../results/museum/report.json)

### Generation and adaptation

- **Fast FLUX.2 Klein 4B.** The [18 logged cases](../results/generation.json) include generation and editing with unchanged Black Forest Labs weights. Clock 12583 used 384 × 384, four steps and guidance 1. The [gallery](figures/README.md) marks postprocessing with `-after`. Two book examples stayed unchanged. Pixel edits after generation do not demonstrate learning.
- **FLUX.2 Klein Base 4B.** Frozen Base was compared with two rank-four final-layer updates of 12,800 trainable parameters each. Both used 16 synthetic 256 × 256 charts, three noise levels per chart and 240 CPU updates. Plain minimizes velocity squared error. Protected adds a penalty for worsening the quarter of latent positions with the lowest initial error. The separate [attention adapter](LORA.md) did not undergo full training.
- **Partial observation.** Across twelve new charts with noise levels grouped by chart, one-step MAE was 0.146489 frozen, 0.145666 plain and 0.145642 protected. Protected minus plain was −0.000024 with a 95% interval of [−0.000366, +0.000266]. The advantage was inconclusive. Velocity squared error worsened versus plain.
- **Text only.** Seed 412906, 50 steps and guidance 4 produced repetitive grids and no clearly legible six-character string in all three branches. The region was selected after viewing the images. One draw cannot estimate failure rates.

[Design](BASE-PROTOCOL.md) · [Fit](../results/head/fit.json) · [Evaluation](../results/head/report.json) · [Generation](../results/head/generation.json) · [Figures and replay](BASE-RESULTS.md)

### Scope and permissions

The [window protocol](WINDOW-PROTOCOL.md) separates generation, correction and extra measurements. This card reports no G28 or G29 outcomes. [Segmind Tiny-SD](THIRD-MODEL.md) is a planned exploratory U-Net and CLIP control with 12 selected files totaling about 1.06 GB under CreativeML Open RAIL-M. Matching seed and resolution across architectures does not match compute.

[Original code](../LICENSE) uses MIT. [Klein versions and components](FLUX.md) have separate Apache-2.0 declarations and roughly 16 GB of tensors per variant. These licenses do not establish pretraining image rights or blanket permissions for outputs. [External photos](DATA.md) have individual terms, including CC0 for the GB82 subset. No photographs trained the local networks or adapters described here. Software, hardware and precision can affect replay. When two originals yield the same observation, a match to one may simply be luck.
