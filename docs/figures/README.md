# Figuras · Figures

Las imágenes generativas numeradas del primer ensayo proceden de [FLUX.2 Klein 4B](https://huggingface.co/black-forest-labs/FLUX.2-klein-4B) de Black Forest Labs, revisión `e7b7dc27f91deacad38e78976d1f2b499d76a294`. Los pesos del modelo se distribuyen por separado bajo Apache 2.0. El prefijo indica la escena del [manifiesto de encargos](https://github.com/nutmiguelelias-blip/vida-forge/blob/main/data/scenarios.json). El número es la semilla de la generación. Una imagen con sufijo `-after` es una intervención local de Forge. Dos archivos `-source` son entradas sintéticas propias. La simulación de reflejos se obtuvo con [un trazador de rayos sencillo](https://github.com/nutmiguelelias-blip/vida-forge/blob/main/scripts/reflections.py).

El [registro de generación](https://github.com/nutmiguelelias-blip/vida-forge/blob/main/results/generation.json) detalla cada caso. Se excluyen las fotos de referencia y la imagen derivada de la fotografía histórica. El alcance MIT del código no establece permisos sobre componentes de terceros, resultados generados o marcas.

Numbered examples in the first series were computed locally with Black Forest Labs' FLUX.2 Klein 4B. Model weights are separately licensed. Filenames identify prompt and seed. The suffix `-after` marks a local correction and `-source` marks an original procedural input. Reference photos, the historical reconstruction and all weights are excluded. The MIT code license does not establish rights over third-party assets or generated outputs.

## Base

Los tres archivos `base-*.png` proceden de [FLUX.2 Klein Base 4B](https://huggingface.co/black-forest-labs/FLUX.2-klein-base-4B) de Black Forest Labs, revisión `a3b4f4849157f664bdbc776fd7453c2783562f4d`. Se usó la semilla 412906 para las tres ramas de [este experimento](https://github.com/nutmiguelelias-blip/vida-forge/blob/main/docs/BASE-RESULTS.md). Los sufijos identifican el control congelado y dos ajustes propios de rango bajo en la última capa. Los archivos de libros 12596 y 12597 tras la intervención son intencionadamente idénticos a la entrada. Se incluyen para reproducir los controles de la [ficha](https://github.com/nutmiguelelias-blip/vida-forge/blob/main/docs/FICHA.md).

Three `base-*.png` files show the frozen and two adapted outputs of the separate Base model under identical initial noise. Two unchanged book controls are included to reproduce the ticket benchmark.

## Estudios II y III · Studies II and III

Las [30 cartas](https://nutmiguelelias-blip.github.io/vida-forge/web/nativas.html) salen de una misma descripción con seis semillas. Se usaron las dos versiones de Klein citadas arriba, dos adaptaciones de la última capa de Base y [Tiny-SD de Segmind](https://huggingface.co/segmind/tiny-sd), con licencia CreativeML Open RAIL-M para el modelo. Los [parámetros](https://github.com/nutmiguelelias-blip/vida-forge/blob/main/data/window-generation.json), el [tercer generador](https://github.com/nutmiguelelias-blip/vida-forge/blob/main/docs/THIRD-MODEL.md) y los [fallos del lector](https://github.com/nutmiguelelias-blip/vida-forge/blob/main/docs/TEXT-RESULTS.md) se documentan por separado. El patrón de ejemplo de la carpeta packet es sintético. Los gráficos de contrasts y wave se producen con las tablas del estudio. Las fotos y sus recortes no están en el ZIP público.

The [30 charts](https://nutmiguelelias-blip.github.io/vida-forge/web/nativas.html?lang=en) use a single prompt and six seeds. They cover the two Klein models above, two last-layer Base adaptations and Segmind Tiny-SD. Tiny-SD model terms are CreativeML Open RAIL-M. The example in packet is synthetic. The plots in contrasts and wave use the reported tables. Original photographs and their crops are excluded from the public archive.

## Estudio IV · Study IV

Los gráficos de redondeo se obtienen de las sumas y de las medidas de los ensayos R37 y R38. [Código de las figuras](https://github.com/nutmiguelelias-blip/vida-forge/blob/main/scripts/round_figures.py). Los dibujos de cuatro casillas son ejemplos numéricos sintéticos.

Study IV plots use the integer examples and measured R37 and R38 results. The four-tile diagrams are synthetic numerical examples.
