# Corrección local y selección / Local correction and selection

## Español

Las imágenes son RGB de forma H×W×3, tipo float32 y valores en [0,1]. La máscara es booleana H×W. True autoriza cambios. El verificador recibe una copia y devuelve pérdidas numéricas con nombres estables. Menor es mejor. Use únicamente mediciones disponibles al crear la imagen. La referencia del examen se conserva en otro proceso. El código no aísla funciones externas, así que tampoco deben leer archivos ni capturar respuestas reservadas.

- `select_candidates` evalúa la imagen inicial e itera sobre propuestas independientes. Gana la menor pérdida principal admisible. En empate conserva la primera. La mejora debe superar estrictamente `min_gain` frente al inicio. Para cada pérdida secundaria j se exige Lⱼ(propuesta) ≤ Lⱼ(inicial) + toleranciaⱼ. Las tolerancias por nombre son absolutas y por defecto cero. No se suman métricas.
- `correct_local` parte del último resultado aceptado. Exige la mejora mínima frente a él y aplica el límite secundario tanto frente a él como frente al inicio. Acepta máscara fija o función (imagen, paso) y propuesta (imagen, máscara, paso) con salida RGB completa. El paso comienza en 1. Solo copia la zona autorizada antes de evaluar. Si la máscara varía, la protección permanente requiere excluir los píxeles intocables en cada paso. Para ahorrar cómputo, el generador debe aprovechar la máscara por su cuenta.
- `preserve_patch` copia un recorte público a partir de fila y columna con origen cero. Verifica coincidencia RGB y conservación de los bytes exteriores. Supone alineación exacta, sin oclusiones ni cambios geométricos. Puede producir bordes visibles. Se mide preservación de contenido proporcionado, sin atribuirle capacidad de leer o inferir el texto.

`budget` limita propuestas adicionales, por defecto cuatro. La medición inicial se cuenta aparte. El presupuesto no limita tiempo ni trabajo interno de cada función. `Result` contiene image, losses, best_index (0 inicial), history y reason. El historial registra pérdidas, aceptación, motivo y restricciones incumplidas. Una medición inicial ausente o indefinida causa abstención (`no_observation`). Propuestas con pérdidas incompletas o no finitas se rechazan. La búsqueda termina al agotar presupuesto (`budget`), acabar las propuestas (`exhausted`, también al devolver None), vaciar la máscara (`empty_mask`) o acumular `patience` rechazos consecutivos (`stalled`, uno por defecto).

## Ejemplo ejecutable / Runnable example

```python
import numpy as np
from vida_forge.restore import forward
from vida_forge.correct import select_candidates, correct_local, preserve_patch

params = dict(kind="down2", height=8, width=8)
y = np.zeros((4, 4, 3), np.float32)
y[1, 1] = 0.5
initial = np.zeros((8, 8, 3), np.float32)

def verify(x):
    err = np.abs(forward(x, params) - y)
    return {"mae": err.mean(), "peak": err.max()}

def mask(x, step):
    bad = np.max(np.abs(forward(x, params) - y), axis=2) > 0
    return bad.repeat(2, 0).repeat(2, 1)

def propose(x, area, step):
    return np.full_like(x, 0.5)

ranked = select_candidates(initial, [np.full_like(initial, 0.5)], verify, primary="mae")
local = correct_local(initial, mask, propose, verify, primary="mae")
print(ranked.best_index, local.best_index, local.losses, local.reason)
code = np.eye(3, dtype=np.float32)[..., None].repeat(3, 2)
saved = preserve_patch(initial, code, top=1, left=2)
print(saved.history[0]["losses"], saved.losses)
```

| Condición / Condition | Error medio / MAE | Máximo / Peak | Decisión / Decision |
|---|---:|---:|---|
| Inicial / Initial | 0.03125 | 0.5 | Base |
| Gris global / Global gray | 0.46875 | 0.5 | Rechazo / Rejected |
| Gris en 2×2 / Gray in 2×2 | 0 | 0 | Aceptada / Accepted |

La medición promedia bloques 2×2. Se alteran cuatro de 64 píxeles y el ciclo termina con máscara vacía. El ejemplo independiente de preservación reduce de tres a cero los píxeles incorrectos. Son controles sintéticos de funcionamiento. Dos patrones de franjas opuestas dan exactamente la misma medición que el gris uniforme. La prueba de empate conserva el gris. No se ha demostrado recuperación del detalle. Con ruido, reducir el residuo incluso puede reproducir ruido. Fije criterios y tolerancias en validación y mida después con una evaluación independiente.

## English

Inputs are H×W×3 RGB float32 in [0,1]. A boolean H×W mask allows changes where True. A verifier gets a copy and returns consistently named numerical losses, lower being better. Use only evidence available at inference. Keep final answers in a separate process. Callbacks are trusted code and must never load or capture held-out answers.

- `select_candidates` selects the lowest feasible primary loss, keeping the first tie. Gain over the initial image must strictly exceed `min_gain`. Each secondary loss must stay within its initial value plus the corresponding absolute tolerance (zero by default). No weighted sum.
- `correct_local` requires the minimum gain relative to the incumbent and enforces secondary bounds against both incumbent and initial losses. Supply a fixed mask or callable (image, step) and a proposal function (image, mask, step) returning full RGB. Steps start at 1. Only allowed pixels are copied before scoring. Exclude protected pixels on every dynamic mask. Compute savings depend on the generator actually using the mask.
- `preserve_patch` copies a public crop at zero-based row and column and checks RGB equality and unchanged exterior bytes. This requires exact alignment without occlusion or geometric edits. Seams are possible. Copying supplied content tests preservation, without showing text recognition.

`budget` allows four extra proposals by default, excluding initial scoring. Callback cost and runtime are separate. `Result` includes image, losses, best_index (0 means initial), history and reason. History records losses, acceptance, reason and violated constraints. Missing initial evidence yields `no_observation`. Incomplete or nonfinite proposals are rejected. Stops include `budget`, `exhausted` (including None), `empty_mask` and `stalled` after `patience` consecutive rejections (default one).

The example above averages 2×2 blocks. Four out of 64 pixels change before the mask clears. The separate public patch test reduces mismatched pixels from three to zero. These are synthetic functional checks. Opposite stripes yield the same observation as flat gray. The tie test keeps gray, leaving detail unresolved. With noise, reducing the residual can even fit noise. Set criteria on validation and assess quality separately on held-out data.

```sh
python -B -m pytest tests/test_correct.py
```
