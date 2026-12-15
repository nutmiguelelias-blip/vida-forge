# FLUX.2 Klein 4B · Inferencia local / Local inference

## Español

El generador recibe texto y, opcionalmente, una referencia RGB. Cada propuesta usa una semilla consecutiva. La semilla fija el punto de partida aleatorio, como repartir siempre la misma baraja ordenada. Cambiar GPU, bibliotecas o precisión puede cambiar los resultados.

El cargador busca los pesos en caché y exige CUDA con BF16 nativo. Por defecto mueve componentes entre RAM y GPU. Esto no garantiza que quepan. Solo `allow_download=True` habilita la descarga del modelo desde Hugging Face, unos 16 GB de tensores por variante sin contar archivos auxiliares. No usa un servicio de generación. Antes de ejecutar, revisa la memoria, el espacio y el coste del entorno. El ejemplo supone que los pesos ya están en caché.

```python
from PIL import Image
from vida_forge.flux import generate, load_pipeline

pipe = load_pipeline("fast")
images, log = generate(pipe, "An empty wooden table", seed=123, width=512, height=512)
mask = Image.new("L", images[0].size, 0)
mask.paste(255, (160, 160, 352, 352))
edited, edit_log = generate(
    pipe, "Add one green cup in the center of the table",
    seed=124, image=images[0], mask=mask,
)
edited[0].save("cup.png")
```

La máscara debe tener el mismo tamaño que la referencia. El blanco (255) permite cambios y el negro (0) conserva los píxeles originales. Klein procesa la escena entera. Al terminar, Forge copia solo el área blanca de la propuesta. Esto puede crear un borde visible o cortar un objeto. La garantía cubre los valores RGB en memoria y al guardar sin pérdidas, por ejemplo en PNG. Una exportación JPEG puede alterar los píxeles. La rutina devuelve propuestas sin calificarlas ni decidir si conviene aceptarlas.

El [procesador](https://github.com/huggingface/diffusers/blob/v0.37.1/src/diffusers/pipelines/flux2/image_processor.py) exige referencias de al menos 64 píxeles por lado y relación máxima 8 a 1. La [implementación de Klein](https://github.com/huggingface/diffusers/blob/v0.37.1/src/diffusers/pipelines/flux2/pipeline_flux2_klein.py) reduce las referencias de más de 1 048 576 píxeles y puede recortar a múltiplos de 16. Aplicamos esos límites a ambas tareas y rechazamos el cambio de tamaño. Para esta prueba se permiten entre 1 y 8 propuestas por llamada y de 1 a 100 pasos. La guía de la versión rápida se fija en 1. Usa `variant="base"` también en `generate` cuando cargues la variante base.

Los registros incluyen tiempo de cada llamada en segundos, dimensiones, parámetros, semillas y SHA-256 del texto UTF-8 y de los píxeles en orden de filas. No guardan el texto ni el archivo original. Para repetir el ensayo conserva la descripción, las entradas y el entorno por separado. En un generador inyectado, el nombre y la revisión son los declarados por el llamante. Los registros no acreditan los pesos cargados. Mide por separado el tiempo de carga y la memoria. Las pruebas de contrato usan un simulador y no miden calidad visual.

## English

Use the example above with cached weights and native CUDA BF16 support. Default model CPU offload moves components between host and GPU memory. Check available resources and runtime charges first. Explicitly setting `allow_download=True` enables model downloads of roughly 16 GB of tensors per variant. No hosted inference is used.

One call returns RGB proposals and JSON-compatible records. Each proposal runs separately with a consecutive CPU generator seed. Use the same variant in both calls. The wrapper accepts 1–8 proposals, 1–100 steps, dimensions divisible by 16, at least 64 per side, aspect ratio at most 8 to 1 and area up to 1,048,576 pixels. This avoids automatic reference scaling and cropping in Diffusers. Editing requires equal input and output sizes. A same-size PIL L mask selects proposed pixels at 255 and copies original RGB pixels at 0 after full-frame inference. Boundaries may show seams. Save losslessly for exact preservation. Selection and acceptance are separate.

Records include per-call seconds excluding loading, parameters, seeds, SHA-256 of UTF-8 text and row-major pixel bytes. Keep the inputs, prompt, hardware and environment separately for replication. Results may vary across devices and versions. For injected pipelines the model identity is caller-declared. Track memory and startup separately. Contract tests use a stub and provide no visual quality evidence.

## Versiones y fuentes / Versions and sources

PyTorch 2.9.1 · Diffusers 0.37.1 · Transformers 4.57.6 · PEFT 0.18.1 · Accelerate 1.13.0 · Safetensors 0.7.0

| Material | Procedencia / Source | Licencia declarada / Declared license |
|---|---|---|
| Rápido / Fast · 4 steps · guidance 1 | [BFL 4B](https://huggingface.co/black-forest-labs/FLUX.2-klein-4B/tree/e7b7dc27f91deacad38e78976d1f2b499d76a294) | Apache-2.0 |
| Base · 50 steps · guidance 4 | [BFL Base 4B](https://huggingface.co/black-forest-labs/FLUX.2-klein-base-4B/tree/a3b4f4849157f664bdbc776fd7453c2783562f4d) | Apache-2.0 |
| VAE / autoencoder | [BFL, FLUX.2 autoencoder](https://github.com/black-forest-labs/flux2#flux2-autoencoder) | Apache-2.0 |
| Qwen3ForCausalLM · Qwen2TokenizerFast | [Index](https://huggingface.co/black-forest-labs/FLUX.2-klein-4B/raw/e7b7dc27f91deacad38e78976d1f2b499d76a294/model_index.json) · [Qwen3-4B](https://huggingface.co/Qwen/Qwen3-4B/tree/1cfa9a7208912126459214e8b04321603b3df60c) | Apache-2.0 |
| Código / Code | [BFL](https://github.com/black-forest-labs/flux2) · [Diffusers](https://github.com/huggingface/diffusers/blob/v0.37.1/LICENSE) · [Transformers](https://github.com/huggingface/transformers/blob/v4.57.6/LICENSE) | Apache-2.0 |

[Metadatos remotos / Remote metadata](../data/flux-models.json) · 2026-12-15. Las dos revisiones comparten las huellas de los tensores del codificador de texto, VAE y archivo tokenizer.json. Solo comprobamos contra Qwen3-4B la coincidencia de tokenizer.json. No inferimos identidad de todos sus pesos o plantillas. Las licencias de estos modelos no certifican las licencias de las imágenes de entrenamiento.

Both revisions share the published text encoder, VAE and tokenizer.json hashes. Only tokenizer.json was matched against upstream Qwen3-4B. Remote metadata does not verify local files or establish identical upstream weights or templates. Model licenses do not certify training image rights. Preserve applicable [Apache license and notices](https://www.apache.org/licenses/LICENSE-2.0) when redistributing covered components.

```sh
python -B -m pytest -p no:cacheprovider -q tests/test_flux.py
```
