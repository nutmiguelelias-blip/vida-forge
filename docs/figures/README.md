# Figuras · Figures

Las imágenes generativas de este directorio proceden de [FLUX.2 Klein 4B](https://huggingface.co/black-forest-labs/FLUX.2-klein-4B) de Black Forest Labs, revisión `e7b7dc27f91deacad38e78976d1f2b499d76a294`. Los pesos del modelo se distribuyen por separado bajo Apache 2.0. El prefijo indica la escena del [manifiesto de encargos](../../data/scenarios.json). El número es la semilla de la generación. Una imagen con sufijo `-after` es una intervención local de Forge. Dos archivos `-source` son entradas sintéticas propias. La simulación de reflejos se obtuvo con [un trazador de rayos sencillo](../../scripts/reflections.py).

El [registro de generación](../../results/generation.json) detalla cada caso. Se excluyen las fotos de referencia y la imagen derivada de la fotografía histórica. El alcance MIT del código no establece permisos sobre componentes de terceros, resultados generados o marcas.

Generative examples were computed locally with Black Forest Labs' FLUX.2 Klein 4B. Model weights are separately licensed. Filenames identify prompt and seed. The suffix `-after` marks a local correction and `-source` marks an original procedural input. Reference photos, the historical reconstruction and all weights are excluded. The MIT code license does not establish rights over third-party assets or generated outputs.
