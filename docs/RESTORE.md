# VIDA Restore · Métodos clásicos / Classical baselines

## Español

La observación es como una fotocopia. El restaurador recibe esa copia y las características de la máquina. Solo el evaluador debe ver el original una vez fijada la respuesta.

- `degrade(reference, kind, seed)` devuelve la observación y un diccionario JSON con `kind`, `height`, `width` originales y los campos físicos de la tabla. Solo `noise` usa la semilla. Guárdala fuera del restaurador para repetir el experimento.
- `baseline(observed, params, method="simple")` devuelve la reconstrucción al tamaño original. El control `simple` copia la entrada o repite cada píxel en un bloque 2×2 para `down2`.
- `forward(image, params)` aplica la degradación determinista. Para ruido devuelve la imagen limpia propuesta. La diferencia con la observación incluye el ruido y su recorte. Nunca equivale por sí misma al error contra la referencia.
- Tanto la entrada como la salida son matrices RGB de alto × ancho × 3, float32 en [0,1]. Los operadores actúan en los valores RGB suministrados, sin linealizar la luz ni simular una cámara calibrada.

## English

Treat the observation as a photocopy. Reconstruction receives the copy and public machine settings. Only the scorer should see the original after a prediction is frozen.

- `degrade(reference, kind, seed)` returns the observation and JSON-compatible parameters containing `kind`, original `height`, original `width` and the operator settings below. Only `noise` uses the seed. Log it separately from reconstruction inputs.
- `baseline(observed, params, method="simple")` returns an original-size reconstruction. The simple control copies its input or replicates each downsampled pixel to a 2×2 block.
- `forward(image, params)` applies the deterministic operator. For noise it returns the proposed clean image. The residual includes noise and clipping effects. It cannot establish fidelity to the reference.
- Arrays are RGB HWC float32 in [0,1]. Operations use supplied RGB values without light linearization or a calibrated camera model.

## Operadores / Operators

Las columnas finales siguen el orden `weak / classic / strong`. Son opciones fijas, sin garantía de calidad creciente. / Final entries follow `weak / classic / strong`. These are fixed alternatives without a quality ranking.

| kind | Medición / Measurement | Reconstrucción / Reconstruction |
|---|---|---|
| blur | Difusión discreta / Discrete diffusion, sigma=1.2 px | Inversa regularizada / Regularized inverse, λ = 0.03 / 0.003 / 0.0003 |
| motion | Media horizontal / Horizontal average, length=7 px | Misma inversa y λ / Same inverse and λ |
| jpeg | RGB redondeado a 8 bits / Rounded 8-bit RGB, quality=35, 4:2:0 | Wiener local, σ=0.025 heurístico / heuristic |
| noise | Ruido normal independiente, recorte / Independent Gaussian noise, clipping, sigma=0.05 | Wiener local, σ=0.05 |
| down2 | Media 2×2, dimensiones pares / 2×2 mean, even dimensions | Splines centrados / Centered splines, order 1 / 3 / 5 |
| exposure | min(1, gain × x), gain=1.6 | x/gain si no satura / if unsaturated. Saturación / saturation → 0.625 / 0.8125 / 1 |
| missing | rect=[y0,x0,y1,x1], centro a cero, extremos finales excluidos / zeroed center, exclusive ends, ≥3×3 | Interpolación lineal / Linear interpolation, horizontal / promedio de ambas (mean of both) / vertical |
| distort | Remuestreo radial bilineal / Bilinear radial resampling, k=0.15 | Inversa radial / Radial inverse, order 0 / 1 / 3 |

### Fórmulas / Equations

- Blur y motion usan bordes reflejados y transformada discreta de coseno tipo II. / Blur and motion use reflected boundaries and a type-II discrete cosine transform. With u = πj/W, v = πi/H, transfer factors are F = exp(σ²(cos u + cos v − 2)) and F = sin(7u/2)/(7 sin(u/2)) respectively, F(0,0)=1. Inverse multiplier = (1+λ)F/(F²+λ).
- Wiener por canal / Per-channel Wiener, ventana / window 5×5, media / mean μ, varianza / variance V. Output = x + (μ−x)t/max(V,t), t = σ² × (0.5 / 1 / 2).
- Distort usa coordenadas centradas p y radio normalizado a la esquina. / Distort samples centered coordinates p at p(1+k r²), with r normalized by the corner radius and reflected boundaries. Inverse sampling solves s+k r²s³=1 with four Newton steps.

## Control sintético / Synthetic smoke test

Desde la raíz del repositorio, con las dependencias de prueba instaladas. / From the repository root with test dependencies installed.

```sh
python -B -m pytest tests/test_restore.py -p no:cacheprovider
```

```python
import numpy as np, runpy
from vida_forge.restore import KINDS, baseline, degrade
ref = runpy.run_path("tests/test_restore.py")["scene"](128, 128)
for kind in KINDS:
    obs, p = degrade(ref, kind, 9)
    print(kind, *[float(np.mean((baseline(obs, p, m) - ref)**2)) for m in ("simple", "classic")])
```

Python 3.11.9, NumPy 2.3.5, SciPy 1.16.3, Pillow 12.1.1. Error cuadrático medio RGB, menor es mejor. / RGB mean squared error, lower is better.

| kind | simple | classic |
|---|---:|---:|
| blur | 0.00072635 | 0.000000117 |
| motion | 0.00082027 | 0.000003248 |
| jpeg | 0.00130030 | 0.00128814 |
| noise | 0.00232185 | 0.00138738 |
| down2 | 0.00239881 | 0.00003527 |
| exposure | 0.04480155 | 0.00470906 |
| missing | 0.01839784 | 0.00320319 |
| distort | 0.04461340 | 0.00005735 |

Una sola escena suave de desarrollo comparte los operadores exactos con el restaurador. La ligera mejora JPEG puede invertirse en otras imágenes. No hay evidencia de generalización. Las pruebas incluyen franjas opuestas que al promediar dan gris, dos intensidades saturadas y dos contenidos ocultos por el mismo hueco. Los métodos dan la misma respuesta a cada par. Aunque una predicción coincida con un original, sigue siendo ambigua. Este módulo no estima probabilidades ni elige candidatos usando el original.

A single smooth development scene uses perfectly known operators. The small JPEG improvement may reverse on other images. Generalization remains untested. Opposite stripes averaging to gray, distinct clipped intensities and different hidden content produce identical inputs within each pair. All methods return matching predictions for each pair. A lucky match remains ambiguous. This module neither estimates probabilities nor selects candidates using the original.
