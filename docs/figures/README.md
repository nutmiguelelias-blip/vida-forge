# Figuras · Figures

Las imágenes generativas de este directorio proceden de [FLUX.2 Klein 4B](https://huggingface.co/black-forest-labs/FLUX.2-klein-4B) de Black Forest Labs, revisión `e7b7dc27f91deacad38e78976d1f2b499d76a294`. Los pesos del modelo se distribuyen por separado bajo Apache 2.0. El prefijo indica la escena del [manifiesto de encargos](../../data/scenarios.json). El número es la semilla de la generación. Una imagen con sufijo `-after` es una intervención local de Forge. Dos archivos `-source` son entradas sintéticas propias. La simulación de reflejos se obtuvo con [un trazador de rayos sencillo](../../scripts/reflections.py).

El [registro de generación](../../results/generation.json) detalla cada caso. Se excluyen las fotos de referencia y la imagen derivada de la fotografía histórica. El alcance MIT del código no establece permisos sobre componentes de terceros, resultados generados o marcas.

Generative examples were computed locally with Black Forest Labs' FLUX.2 Klein 4B. Model weights are separately licensed. Filenames identify prompt and seed. The suffix `-after` marks a local correction and `-source` marks an original procedural input. Reference photos, the historical reconstruction and all weights are excluded. The MIT code license does not establish rights over third-party assets or generated outputs.

## Base

Los tres archivos `base-*.png` proceden de [FLUX.2 Klein Base 4B](https://huggingface.co/black-forest-labs/FLUX.2-klein-base-4B) de Black Forest Labs, revisión `a3b4f4849157f664bdbc776fd7453c2783562f4d`. Se usó la semilla 412906 para las tres ramas de [este experimento](../BASE-RESULTS.md). Los sufijos identifican el control congelado y dos ajustes propios de rango bajo en la última capa. Los archivos de libros 12596 y 12597 tras la intervención son intencionadamente idénticos a la entrada. Se incluyen para reproducir los controles de la [ficha](../FICHA.md).

Three `base-*.png` files show the frozen and two adapted outputs of the separate Base model under identical initial noise. Two unchanged book controls are included to reproduce the ticket benchmark.
