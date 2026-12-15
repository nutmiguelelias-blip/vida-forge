# Conectar un generador a una comprobación de medidas

[Función en Python](../vida_forge/measurement_gate.py) · [Pruebas](../tests/test_measurement_gate.py) · [Fundamento](ROBUST.md) · [English](#english)

El uso más directo es una revisión después de generar. Se requiere otra medición **independiente de la imagen generada**. Para cada grupo de 2 × 2 y canal RGB debe haber una suma entera con error de una unidad como máximo. Si tienes solo un texto o una foto común y no conoces esas sumas, el certificado no se aplica. Una suma inventada con la respuesta del propio modelo no aporta evidencia.

## Ejemplo reproducible en CPU

Usa una copia local del proyecto con Python, NumPy y Pillow. El código llama a una función de revisión, sin leer archivos ni cargar una red.

```python
import numpy as np
from PIL import Image
from vida_forge.measurement_gate import check_edit

entrada = Image.new("RGB", (2, 2), (4, 4, 4))
suma = np.full((1, 1, 3), 18, dtype=np.int64)
prueba = check_edit(entrada, suma)
print(prueba.summary())
assert not prueba.accepted.any()
assert not prueba.compatible.any()
```

La suma real estaría entre 17 y 19. La propuesta inicial suma 16. Una reparación entera que añade una unidad al píxel equivocado puede empeorar el error. La función conserva los grupos sin garantía y muestra que siguen siendo incompatibles. Puedes repetir con una lectura de cero para ver una corrección que sí está certificada.

Si ya tienes un segundo candidato, pásalo como `candidate=otra_foto`. Una máscara opcional `allow` de tipo booleano con una entrada por píxel permite cambiar solo los grupos en los que estén autorizadas las cuatro posiciones. Los tres canales se consideran por separado. Esta decisión puede combinar colores de dos candidatos y hay que comprobar también el resultado perceptual.

## Salida de Diffusers

El ejemplo siguiente empieza después de una inferencia con `output_type="pil"`. La función no edita pesos, no abre conexiones y no invoca el generador. Se comprobó la compatibilidad con la clase de salida real de FLUX.2 en Diffusers 0.37.1 usando una entrada mínima para aislar el comportamiento del conector.

```python
from diffusers.pipelines.flux2.pipeline_output import Flux2PipelineOutput
from vida_forge.measurement_gate import check_outputs

lote = Flux2PipelineOutput(images=[entrada])
informe = check_outputs(lote, [suma])[0]
imagen_rgb = informe.output
print(informe.summary())
```

En una aplicación, utiliza el resultado real del [pipeline](https://huggingface.co/docs/diffusers/v0.37.1/en/api/pipelines/overview) y una medida de cada escena. No se aceptan latentes, cambios implícitos de dimensiones, conversiones automáticas de canales o sumas en coma flotante. La alineación, el dominio de color y el margen de error deben ser ciertos antes de invocar la función.

| Campo | Interpretación |
| --- | --- |
| `proposed` | El candidato cambiaría al menos una de las cuatro intensidades de ese canal |
| `accepted` | Se aplicó el cambio autorizado con cota de daño no positiva |
| `loss_bound` | Mayor variación posible de la suma de errores cuadrados para la propuesta, dada la medición |
| `compatible` | Las cuatro intensidades devueltas respetan la medición |
| `bound_total` | Suma de cotas solo sobre los cambios realmente aplicados |

La garantía es sobre cuatro intensidades de un mismo canal. No cubre palabras, píxeles individuales, marcas estéticas o la preferencia humana. Su validez depende del sensor supuesto. Tampoco prueba que una distribución de imágenes reales cumpla el modelo. El procedimiento original y sus limitaciones matemáticas están en [G29](ROBUST.md). La salida de la red se mantiene intacta si se evalúa sin permiso de cambiar ningún bloque.

## Una integración distinta con adaptadores

Los [adaptadores de la última capa](BASE-PROTOCOL.md) cambiaron 12 800 parámetros por variante. Se conservaron los pesos de Base. El efecto frente al ajuste simple sobre el [contraste inicial](BASE-RESULTS.md) quedó inconcluso. Es una técnica distinta de la revisión de medidas y depende de la arquitectura. No se intenta fusionar estos parámetros en una distribución del proveedor. Cualquier estudio de fusión requiere una copia separada, control de regresiones y una decisión explícita de distribución.

## English

`check_edit` and `check_outputs` run after RGB decoding. They require independently measured sums for aligned 2 × 2 RGB blocks, each within one integer of the true sum. Without such data the guarantee does not apply. An edit is accepted per block and colour channel only when all four pixels are authorized and its maximum possible increase in squared error is nonpositive. The returned image can remain inconsistent where a proposed move is rejected. Check both the acceptance map and the compatibility map. This is a downstream Python adapter tested with the real Diffusers 0.37.1 FLUX.2 output class, without loading a model in the interface test. It is not part of an upstream release.
