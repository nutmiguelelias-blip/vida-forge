# VIDA Evaluator · ES

`evaluate(reference, candidate, *, uncertainty=None, threshold=0.1)` compara dos imágenes alineadas. `diagnose(candidate)` solo describe indicios. Ambos devuelven un diccionario de medidas compatible con JSON estricto y otro de mapas NumPy H×W. Usar RGB H×W×3 float32 en [0,1], mínimo 7×7, mismo tamaño, espacio de color y exposición. No hay conversión de color ni alineación automática. Se calcula en float64.

```python
import numpy as np
from vida_forge.evaluator import evaluate, diagnose

x = np.zeros((32, 32, 3), dtype=np.float32)
y = x.copy()
y[:, :16] = 0.25
p = np.full((32, 32), 0.5)
metrics, maps = evaluate(x, y, uncertainty=p)
signals, hints = diagnose(y)
assert metrics["error_rate"] == 0.5 and metrics["coverage"] == 0
assert metrics["risk"] is None and maps["error"].shape == (32, 32)
```

## Con referencia

Una coincidencia mide semejanza visible. Una conjetura afortunada puede coincidir incluso cuando dos originales producen la misma entrada. Para estudiar recuperación se necesita además el proceso de degradación y controles de ambigüedad. No se debe usar la referencia reservada para generar o elegir candidatos.

Para referencia X y candidato Y usamos la señal de gris x o y con pesos RGB (0.2126, 0.7152, 0.0722) sobre los valores entregados. Gₛ suaviza con una gaussiana de desviación s en píxeles, con borde reflejado. Las filas con mapa dan su media espacial salvo indicación distinta.

| Clave | Definición y alcance |
|---|---|
| `mae` | Media del mapa `error`, e = media de \|Y−X\| entre canales por píxel. |
| `rmse`, `psnr`, `exact` | Raíz del promedio de todos los cuadrados RGB, −20 log₁₀(RMSE) en dB. Coincidencia exacta da `true` en exact y `null` en psnr por infinito positivo. No sustituir por cero. |
| `ssim` | scikit-image structural_similarity, rango 1, media de tres canales, ventana uniforme 7×7, covarianza muestral. |
| `chroma_error` | Mapa de la media entre canales de \|(Y−X)−(y−x)\|. Diferencia cromática aproximada, sin unidades perceptuales. |
| `contrast_loss` | Mapa max(σ₇(x)−σ₇(y),0) con desviación poblacional local 7×7. Varianzas ≤10⁻¹⁴ se toman como cero. Aumentar el contraste puede ocultar este síntoma. |
| `hf_excess` | Mapa max(\|y−G₁y\|−\|x−G₁x\|,0). Penaliza detalle local adicional. Un desplazamiento o un desenfoque también pueden elevarlo. |
| `scale_error` | Mapa \|r−G√₃r\| con r=G₁y−G₁x. Aísla diferencias aproximadamente entre escalas 1 y 2 px. |
| `edge_error` | Mapa de diferencia absoluta entre magnitudes Sobel divididas por 4. |
| `edge_shift_px` | Umbral de magnitud ≥0.1. Media de ambas distancias medias al borde más cercano en píxeles. Sin bordes en alguna imagen se devuelve `null`. Es sensible a bordes añadidos o borrados, sin correspondencia de objetos. |
| `halo_excess` | Mapa de distancia de y al intervalo local de x (mínimo y máximo 7×7), cero si la amplitud de x es inferior a 0.1. También responde a exposición o desplazamiento. |
| `near_nyquist`, `near_nyquist_ref` | Amplitud RMS de banda alta del candidato y la referencia. Se resta la media, se aplica ventana Hann separable W y se calcula √(Σ_banda \|FFT\|² / (HW Σ W²)). Banda si alguna frecuencia absoluta ≥0.4 ciclos/píxel. Una textura real puede producir la misma señal. Identificar aliasing requiere conocer el muestreo o tener mediciones adicionales. |

## Incertidumbre y cobertura

`threshold` en [0,1] define el evento z=1[e>threshold]. `error_rate` es su frecuencia en toda la imagen. `uncertainty` es un mapa de probabilidades previstas p de ese evento, calculado sin respuestas de examen. Usar el mismo umbral en predicción y evaluación. Si falta, las cuatro medidas siguientes son `null`. Si se suministra, se copia al mapa `uncertainty`.

- `coverage` es la fracción con p<0.5 y `risk` es la media de z en esa fracción, indefinida (`null`) si está vacía.
- `brier` es la media de (p−z)². `ece` es Σ por intervalo de \|Σ(p−z)\| dividido por HW, con diez intervalos iguales cerrados a la izquierda y el último también a la derecha. Ambos incluyen los rechazos.
- En el ejemplo, ECE vale cero y Brier vale 0.25. Acertar la proporción global no localiza los fallos. Agrupar por escenas independientes para inferencia. Evitar interpretar los píxeles vecinos como ensayos independientes.

## Sin referencia

`diagnose` informa `near_nyquist` y cuatro indicios con mapas del mismo nombre. Ninguno verifica verdad, causa física ni calidad estética.

- `noise_proxy` usa diferencias diagonales mixtas absolutas 2×2 divididas por dos. La mediana interior dividida por 0.67448975 estima σ bajo ruido blanco gaussiano en zonas lisas. Texturas finas lo sesgan.
- `blur_proxy` promedia min(1, Sobel(G₁y)/Sobel(y)) donde Sobel(y)≥0.05 con la misma normalización. Transiciones anchas suelen puntuar alto. El mapa fuera del soporte vale cero y sin soporte la media es `null`.
- `repeat_proxy` toma el máximo positivo del producto escalar normalizado por la media de energías de dos regiones solapadas del detalle y−G₁y. Se resta la media a lo largo del eje examinado. `repeat_lag_yx` indica el desplazamiento ganador o `null`. El mapa local es el producto positivo sin normalizar sobre el segundo recorte y cero fuera. Se prueban 2,3,4,6,8,12,16,24,32 px hasta media dimensión por eje. Puede detectar patrones legítimos y omitir repeticiones oblicuas.
- `halo_proxy` promedia la menor magnitud de dos diferencias consecutivas de signo contrario, cero sin inversión, máximo entre ejes. Responde también a líneas finas y ruido.

## Coste y pruebas

Trabajo O(HW log(HW)) por FFT y memoria O(HW). Los mapas float64 ocupan 8 HW bytes cada uno. Para imágenes grandes, dividir en bloques cambia ventanas, bordes y frecuencias. Verificar antes de comparar. Medición local orientativa con CPU compartida, sin carga de archivos ni importaciones, mediana de tres bloques de 50 llamadas de 128×128. Resultado de 19.34 ms por comparación con p y 5.72 ms por diagnóstico. Para repetir, generar dos imágenes juntas con `rng=np.random.default_rng(42)`, `a,b=rng.random((2,128,128,3),dtype=np.float32)` y `p=rng.random((128,128))`. Usar `timeit.repeat(lambda: evaluate(a,b,uncertainty=p),number=50,repeat=3)` y repetir con `diagnose(a)`.

`python -B -m pytest -p no:cacheprovider tests/test_evaluator.py` verifica identidad, calibración, abstención, ruido, patrones, color, geometría, contraste, enfoque y entradas inválidas. Los controles son sintéticos. No prueban eficacia en fotografías reales. No se produce una puntuación combinada.

# VIDA Evaluator · EN

Use the Python example above with aligned H×W×3 RGB float32 in [0,1], minimum 7×7, identical color encoding and exposure. Both calls return strict JSON-compatible metrics and H×W NumPy maps, computed in float64. Neither performs registration. Never use held-out references to select candidates. Matching a target by chance does not establish recovery when distinct originals yield the same observation.

## Full reference

The table above gives the formulas. Lowercase x and y denote input reference and candidate grayscale projections with RGB weights (0.2126, 0.7152, 0.0722). G denotes reflected Gaussian smoothing in pixels.

- `mae` averages the `error` map of per-pixel mean absolute RGB differences. `rmse` pools squared errors over all channels. `psnr` is −20 log₁₀(RMSE) dB, encoded as null for positive infinity when `exact` is true. `ssim` averages scikit-image SSIM across channels with uniform 7×7 windows, sample covariance and range 1.
- The following metrics average their matching maps. `chroma_error` removes the gray difference from each channel before absolute averaging. It has no perceptual units. `contrast_loss` measures only decreases in 7×7 population standard deviation. `hf_excess` measures only increases in absolute detail after subtracting G₁. `scale_error` measures discrepancies between approximately 1 and 2 px scales. `edge_error` compares Sobel magnitudes divided by four. `halo_excess` measures excursions outside the reference 7×7 range where its width is at least 0.1. Exposure, blur and shifts can confound these indicators.
- `edge_shift_px` averages both directed mean nearest-edge distances at normalized magnitude ≥0.1, null if either set is empty. Missing and extra edges change it. It does not match objects.
- `near_nyquist` and `near_nyquist_ref` report candidate and reference high-band RMS after mean removal and separable Hann windowing. Either axis at ≥0.4 absolute cycles/pixel qualifies. True texture can trigger this. Aliasing attribution needs a sampling model or extra observations.

## Calibration and diagnosis

`error_rate` averages z=1[error>threshold]. Optional H×W `uncertainty` estimates P(z=1) at the same threshold. It is copied to the output maps. Missing probabilities yield null calibration and selection metrics. `coverage` measures the fraction with p<0.5. `risk` averages z there, null if empty. Across all pixels including abstentions, `brier` averages squared probability errors and `ece` averages absolute bin calibration gaps weighted by bin frequency. Ten equal bins include their lower endpoint and the final bin includes 1. The example yields zero ECE but Brier 0.25 and no accepted pixels. Report coverage and overall error alongside risk. Use independent scenes for inference.

`diagnose` returns candidate high-band RMS and four descriptive signals with maps. `noise_proxy` estimates white Gaussian noise using the interior median of absolute mixed 2×2 differences divided by 2 and then 0.67448975. `blur_proxy` averages smoothed-to-original edge strength capped at one on edges ≥0.05, null without support. `repeat_proxy` finds peak positive normalized detail correlation after axis centering at the listed horizontal and vertical offsets up to half the dimension. `repeat_lag_yx` is the winning offset or null. The map shows unnormalized positive products on the shifted overlap. `halo_proxy` averages weaker adjacent opposite-signed slope magnitudes, taking the larger response across axes. Natural structure can trigger all four. These signals cannot certify fidelity.

FFT work scales as O(HW log(HW)), memory as O(HW), 8 HW bytes per float64 map. Tiling changes these measures. The local shared-CPU timing recipe above yielded 19.34 ms per comparison with probabilities and 5.72 ms per diagnosis at 128×128. Synthetic unit tests exercise failure modes and abstention. Real-image performance remains unverified by those tests. No composite score is defined.
