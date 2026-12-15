# VIDA Learn · LoRA para FLUX.2 [klein] Base 4B / Base 4B adapters

## Español

LoRA añade dos matrices pequeñas a ciertas capas. Es como poner una hoja de correcciones encima de un libro sin cambiar la impresión original. Este piloto entrena el aspecto de una lámina con una descripción común. Ni el texto ni el modelo reciben las respuestas de un examen. Un dibujo convincente no acredita haber recuperado bits desconocidos.

**Resultado local** · Dos pruebas pasaron en CPU, un hilo, sin red. Se usó el verdadero `Flux2Transformer2DModel` de Diffusers con un bloque doble y uno simple, dos cabezas de dimensión 16, pesos aleatorios, 1024 parámetros PEFT entrenables. El texto es un tensor aleatorio fijo y los parches son promedios de cartas de 128 px reordenados. Se comprobó que los pesos originales permanecen idénticos, que el término espacial aporta gradiente y que reanudar 1+2 pasos da exactamente los mismos adaptadores e historial que 3 seguidos. **No se ejecutaron los pesos 4B, el VAE, el codificador Qwen ni Colab en esta prueba.** Tampoco se midió calidad generativa.

| Peso λ / weight | Pérdida de flujo inicial / initial flow MSE | Norma inicial del gradiente / initial gradient norm | Flujo paso 3 / step 3 MSE | Segundos / seconds |
|---:|---:|---:|---:|---:|
| 0 | 2.03269124 | 0.01470198 | 1.53901803 | 14.45 |
| 0.1 | 2.03269124 | 0.01510907 | 1.53901780 | 0.21 |

La primera llamada incluye importaciones en frío. Los tiempos no permiten comparar velocidad. Cada paso cambia la carta, el ruido y el instante. La diferencia entre pérdidas de entrenamiento no demuestra una mejora. La ejecución emparejada usó dos archivos temporales de 21 291 bytes cada uno. No se conservaron pesos.

### Reproducción / Reproduction

En un entorno aislado Python 3.11 o 3.12, instale las versiones de [03_flux_base_lora.ipynb](../notebooks/03_flux_base_lora.ipynb) y pytest para las pruebas. Para el ensayo pequeño basta CPU y PyTorch compatible. La prueba local usó PyTorch 2.9.1+cu128 con CUDA oculta, torchvision 0.24.1+cu128, Diffusers 0.37.1, Transformers 4.57.6, PEFT 0.18.1, Accelerate 1.13.0, huggingface-hub 0.36.2, NumPy 2.3.5 y Pillow 12.1.1. Desde la raíz ejecute `python -m pytest -q tests/test_lora.py`. Si faltan dependencias opcionales pytest puede omitir pruebas. Compruebe que diga `2 passed`.

```python
import tempfile
from pathlib import Path
import torch
from vida_forge.lora import train

torch.set_num_threads(1)
with tempfile.TemporaryDirectory() as folder:
    for weight in (0.0, 0.1):
        print(train(Path(folder) / str(weight), steps=3, edge_weight=weight))
```

**Ruta Base preparada** · Verifique primero la cuenta, el tiempo disponible y que el entorno sea gratuito. El notebook crea un entorno separado, sin Drive ni claves. Si el repositorio todavía es privado, coloque el código en `/content/vida-forge` antes de SETUP. Active SMOKE antes de BASE. El entrenamiento real requiere CUDA con BF16 nativo en esta implementación y pesos en caché o DOWNLOAD explícito. Los [tensores por componente](https://huggingface.co/black-forest-labs/FLUX.2-klein-base-4B/tree/a3b4f4849157f664bdbc776fd7453c2783562f4d) suman 15 964 212 614 bytes en disco, sin duplicar el archivo monolítico. Reserve espacio adicional para bibliotecas, caché y puntos de reanudación. El mayor componente por sí solo ocupa aproximadamente 8.05 GB en BF16. Se carga primero Qwen3, después el VAE y por último el transformador. Las activaciones y el sistema CUDA requieren más memoria. No se conoce el mínimo efectivo de VRAM de entrenamiento. Los ~13 GB de la ficha son una referencia de inferencia. Si se agota memoria, deténgase. El contador CUDA de PyTorch solo mide sus asignaciones.

Cada paso guarda adaptadores, optimizador, configuración e historial en un archivo local reemplazado de forma atómica. Para continuar aumente `steps` sobre el mismo archivo con idénticas versiones, código y λ. Copie sus propios archivos fuera del disco temporal antes de perder la sesión. No cargue archivos ajenos. No hay fusión ni publicación. La igualdad exacta verificada en CPU puede variar en GPU. Para comparar antes y después en otra sesión con suficiente memoria y pesos en caché, use una instancia nueva sin descarga a CPU durante la inserción del adaptador.

```python
from vida_forge.flux import generate, load_pipeline
from vida_forge.lora import PROMPT, apply_adapter

pipe = load_pipeline("base", offload=False)
opts = dict(seed=10423, variant="base", width=256, height=256)
before, log_a = generate(pipe, PROMPT, **opts)
apply_adapter(pipe, "/content/forge-adapters/base-0.1.pt")
after, log_b = generate(pipe, PROMPT, **opts)
```

Anote aparte el hash del adaptador y λ. Este ejemplo de inferencia no se ejecutó. Compare una instancia por condición con idénticas semillas, presupuestos y escenas de desarrollo. Use un evaluador independiente para medir geometría y legibilidad. No premie coincidencias fortuitas de códigos sin referencia. Mantenga el examen final fuera de cualquier ajuste. No se implementaron preferencias humanas.

### Método / Method

Ocho cartas públicas de entrenamiento, semillas en `vida_forge.lora.TRAIN`, tamaño 256 para Base, lote 1, rango y escala LoRA 4, AdamW a 0.0001, norma máxima 1, solo `to_q, to_k, to_v, to_out.0`. Inicialización 7261 y semilla de ruido 81729 + índice de paso desde cero. Para Base usamos la moda del VAE, parches 2×2 y normalización por sus estadísticas. Sea z el tensor latente normalizado, ε ruido normal estándar y t uniforme en {0.001, …, 1}. El modelo predice la velocidad v desde (1−t)z + tε. Para r = v − (ε−z), el error de la estimación limpia es −tr. Con Δ diferencias finitas sin envolver a través de cada eje espacial,

```text
L = mean(r²) + λ [mean((Δx(−tr))²) + mean((Δy(−tr))²)] / 2
```

La segunda parte penaliza errores de cambio local entre parches. Es un proxy diferenciable en coordenadas latentes, sin garantía de fidelidad en píxeles. No se reivindica novedad. La ablación mantiene las mismas muestras y cambia λ de 0 a 0.1. La referencia es la [receta de Diffusers v0.37.1](https://github.com/huggingface/diffusers/blob/v0.37.1/examples/dreambooth/train_dreambooth_lora_flux2_klein.py). Esta implementación simplificada elige muestreo uniforme y entrenamiento secuencial, sin DreamBooth completo. La [ficha BFL](https://huggingface.co/black-forest-labs/FLUX.2-klein-base-4B/blob/a3b4f4849157f664bdbc776fd7453c2783562f4d/README.md) recomienda Base sin destilar para LoRA. El [índice fijado](https://huggingface.co/black-forest-labs/FLUX.2-klein-base-4B/blob/a3b4f4849157f664bdbc776fd7453c2783562f4d/model_index.json) identifica Qwen3ForCausalLM.

### Licencias / Licenses

Los [pesos Base 4B](https://huggingface.co/black-forest-labs/FLUX.2-klein-base-4B/blob/a3b4f4849157f664bdbc776fd7453c2783562f4d/LICENSE.md) se ofrecen bajo Apache-2.0. Cada biblioteca mantiene su licencia propia. [Diffusers](https://github.com/huggingface/diffusers/blob/v0.37.1/LICENSE), [Transformers](https://github.com/huggingface/transformers/blob/v4.57.6/LICENSE), [PEFT](https://github.com/huggingface/peft/blob/v0.18.1/LICENSE) y [Accelerate](https://github.com/huggingface/accelerate/blob/v1.13.0/LICENSE) usan Apache-2.0. [PyTorch](https://github.com/pytorch/pytorch/blob/v2.9.1/LICENSE) usa una licencia BSD con avisos de terceros. Esta receta no redistribuye componentes, pesos ni datos de preentrenamiento. La licencia del modelo no determina la de esos datos.

## English

The local offline CPU run used a randomly initialized miniature Diffusers FLUX.2 transformer and real PEFT adapters, a fixed random text tensor and pooled synthetic charts in place of pretrained encoders. Two tests passed. Frozen weights stayed unchanged, the auxiliary gradient was nonzero and 1+2 resumed steps matched three uninterrupted steps exactly. The first timing includes cold imports. Different inputs per step preclude reading the table as a learning curve. There is no evidence of better generated images. Full Base training, inference, Qwen, VAE and Colab execution remain unverified.

Run the reproduction block above with the notebook pins and pytest. The notebook opts into setup, CPU smoke, GPU training, weight downloads and paired ablation separately. Supply a local checkout at `/content/vida-forge` if public source is unavailable. This Base path needs native CUDA BF16, about 16 GB of weight files plus environment space and extra memory beyond the largest component (~8.05 GB). Minimum training VRAM is unmeasured. The model card's inference estimate cannot guarantee training capacity. Components are loaded sequentially. The CUDA figure covers PyTorch allocations only.

The objective above combines uniform flow matching with an optional spatial finite-difference loss on clean latent errors. It is a surrogate, not a pixel guarantee or novelty claim. Use the same eight public training charts, prompts, noise and budgets for both λ values. Keep final exams isolated. Measure legibility and geometry independently, without credit for guessing unseen codes. No human preferences were collected or trained. For inference use a fresh Base pipeline and separately record adapter hash and λ.

Increase the cumulative step count with the same source, versions and settings to resume. Save trusted checkpoints outside ephemeral storage before disconnecting. GPU bitwise equality is unverified. No merging, model hosting or publication. The pinned Base 4B weights and Hugging Face libraries above use Apache-2.0. PyTorch has separate BSD and third-party terms. These licenses do not establish rights over pretraining data.
