# VIDA Forge · Registro de ejecución / Run log

## Español

- Los [censos de lecturas enteras](CENSO.md) usaron una Tesla T4 en Google Colab para dos pruebas CUDA sin fotos ni pesos. Se comprobaron los mismos 38 654 705 664 casos por diseño, con cero fallos registrados. El tiempo de cálculo fue de 7,06 y 15,66 segundos. Las pruebas de generación y aprendizaje tienen su propio registro de hardware.

- En el [estudio II](VENTANAS.md) se generaron 30 cartas a partir del texto, incluidas seis de Tiny-SD. Con lectura parcial, la GTX 1650 procesó las 40 tandas de Base y la ampliación de 20 para el redondeo. [Registro por escena](../results/windows/tables/costs.csv).
- El [estudio III](PISTAS.md) incluye el [coste del contador simulado](../results/wave/costs.json), las [propuestas digitales](../results/digital/costs.json) y una [comparación posterior de archivos completos](ARCHIVE-CONTROL.md). Cada alternativa contabiliza etapas distintas. No se midió consumo eléctrico.

En la primera serie, **Klein rápido** produjo 18 salidas en ocho escenarios. **Klein Base** produjo tres variantes de una sola descripción con la misma semilla. Sus tiempos cubren operaciones distintas y no permiten comparar velocidades. La tabla usa punto decimal, segundos y bytes.

## English

- The [integer reading censuses](CENSO.md#english) ran two CUDA checks on a Tesla T4 in Google Colab. They covered the same 38,654,705,664 cases per design, with zero observed errors. Computation took 7.06 and 15.66 seconds. Generation and training experiments have separate hardware records.

- [Study II](VENTANAS.en.md) used 30 text-only charts, including six Tiny-SD outputs. For conditional reconstruction a GTX 1650 processed the 40 Base batches and 20 rounding batches. [Scene log](../results/windows/tables/costs.csv).
- [Study III](PISTAS.en.md) reports the [simulated counter](../results/wave/costs.json), [digital proposals](../results/digital/costs.json) and a [post hoc whole-file control](ARCHIVE-CONTROL.md#english). Timers cover different stages. Electricity consumption was not measured.

In the initial series, **Fast Klein** produced 18 outputs across eight scenarios. **Klein Base** produced three variants of one prompt with the same seed. Their timers cover different operations and cannot support a speed comparison. The table uses decimal points, seconds and bytes.

## Mediciones / Measurements

| Registro / Record | Alcance / Scope | Tiempo / Time (s) | Recursos / Resources |
|---|---|---:|---|
| [Klein 4B](../results/generation.json) | 11 generate + 6 edit + 1 restore, 384 × 384, 4 pasos / steps | 1370.73 | NVIDIA GeForce GTX 1650, CUDA 12.8, FP32. GPU peak 1 030 408 192, reserved 1 593 835 520, sampled RSS 1 597 816 832 |
| [Base 4B](../results/head/generation.json) · [50 pasos / steps](../results/head/full-description.json) | 256 × 256, seed 412906, guía / guidance 4 | 3189.75 | PyTorch CUDA peak 1 939 744 768 |
| [Base parcial / partial](../results/head/report.json) | 16 cartas de ajuste y 12 de prueba / 16 fit and 12 test charts, 3 niveles / levels | train 391.81, test 301.17 | CUDA peak 1 179 644 928 |
| [Última capa / final layer](../results/head/fit.json) | seed 6172048, 240 pasos por variante / steps per variant | plain 2.05, protected 1.06 | CPU, 12 800 parámetros por variante / parameters per variant |
| [Restauración / restoration](../results/training.json) | seed 770013, 64 escenas / scenes, 900 pasos por red / steps per network | prep 5.96, plain 23.22, guard 26.58 | CPU, 2 hilos / threads |
| [Calibración / calibration](../results/calibration.json) | seed 880013, 32 escenas / scenes | 8.46 | — |
| [Examen / exam](../results/exam-v1/summary.json) · [detalle / breakdown](../results/exam-v1/costs.csv) | 288 entradas / inputs, seed in config.seed | prediction 55.51, grading 77.93 | sampled RSS 561 254 400 |
| [LPIPS posterior / post hoc](../results/exam-v1/perceptual.json) | LPIPS-Squeeze 0.1 | 97.10 | CPU, 1 hilo / thread |

## Cómo leer los costes y fallos

- En Klein rápido sumamos una vez `generation.generative_s` por caso y tomamos el máximo de cada campo de memoria. Semillas 12571–12573, 12583–12585, 12595–12597, 12607–12609, 12619, 12631, 12643–12645 y 12655. Excluimos el tiempo de texto compartido por lote y las [intervenciones posteriores](figures/README.md). Dos ejemplos de libros quedaron sin cambios según la [ficha](MODEL_CARD.md).
- En [Base](BASE-RESULTS.md), los 3189.75 s corresponden al lote completo de seis trayectorias internas, dos por salida. Las tres imágenes repitieron una cuadrícula y ninguna mostró claramente los seis caracteres. En la prueba parcial, la diferencia de error absoluto medio entre ajuste protegido y simple fue inconclusa. Los tiempos de ajuste de la última capa se muestran por separado.
- El [piloto LoRA](LORA.md) usó pesos aleatorios en CPU. Los 14.45 s iniciales incluyen importaciones en frío y los 0.21 s posteriores no demuestran aceleración. El piloto no acredita entrenamiento de atención con pesos 4B ni uso de Colab.
- El [examen](PROTOCOL.md) informa la última sesión de cada etapa. Dentro de predicción, 19.31 s fueron compartidos y las búsquedas global y local registraron 6.42 y 8.50 s adicionales respectivamente. La memoria residente del proceso (RSS) se muestreó entre casos. Los contadores de CUDA no miden la ocupación total del equipo. No sumamos etapas potencialmente solapadas. No se midieron energía ni cargos monetarios en estos registros. El coste económico queda desconocido.

## Reading costs and failures

- For fast Klein we summed `generation.generative_s` once per case and took each memory field's maximum. The seed ranges above cover all 18 calls. We excluded shared text batches and [postprocessing](figures/README.md). Two book examples remained unchanged according to the [model card](MODEL_CARD.md).
- For [Base](BASE-RESULTS.md), 3189.75 s covers all six internal trajectories in one batch, two per output. All three images repeated a grid and none clearly showed the six characters. The protected versus plain mean absolute error difference was inconclusive in partial reconstruction. Final-layer fit timers are listed separately.
- The [LoRA pilot](LORA.md) used random weights on CPU. The first 14.45 s included cold imports. The subsequent 0.21 s cannot establish a speedup. This pilot provides no evidence of attention training with 4B weights or Colab execution.
- The [exam](PROTOCOL.md) reports the last session of each stage. Prediction included 19.31 s of shared work plus 6.42 s for global search and 8.50 s for local search. Process resident memory (RSS) was sampled between cases. CUDA counters omit other system usage. Potentially overlapping stages are not added together. Energy and monetary charges were unmeasured in these logs. Financial cost remains unknown.
