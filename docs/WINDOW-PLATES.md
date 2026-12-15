# Láminas de resultados / Result plates

El script [window_plates.py](../scripts/window_plates.py) prepara HTML local con los píxeles incrustados en PNG. No carga recursos externos. Necesita las salidas de la [secuencia de reproducción](WINDOW-REPLAY.md), después de calificar. Verifica las huellas de las imágenes utilizadas y de las tablas de puntuación. El informe de texto y las reconstrucciones se pueden suministrar por separado.

```powershell
& $P -m scripts.window_plates --generations "$L/text" --text "$L/letters" --exam "$L/exam" --requests "$L/requests" --recon "$L/recon" --scores "$L/scores" --tables "$L/tables" --out "$L/figures" --crops
```

- `texto.html` presenta la primera semilla y la selección de la primera terna antes y después de redibujar las zonas de la plantilla.
- `contacto.html` conserva las 30 salidas nativas de las seis semillas en el orden registrado. Se pueden contrastar los fallos del lector con los dibujos completos.
- `tablas.html` contiene los resultados numéricos de las fotografías. Los costes de generación difieren entre arquitecturas.
- `laminas.html` reúne la selección, las comparaciones y, si se solicitó `--crops`, tres escenas con sus mapas y una fila de recortes para cada una. La opción incluye referencias abiertas y debe usarse teniendo en cuenta las atribuciones del [manifiesto](../data/window-photos.json).

Los gráficos conservan el tamaño de 256 × 256 o el recorte central [64,192) × [64,192) de 128 × 128. Al 100 % del navegador hay un píxel CSS por muestra de imagen. Los mapas de 128 × 128 se presentan aparte repitiendo cada celda en 2 × 2. Al exportar el PDF se puede usar el tamaño de página indicado por la hoja de estilos, con gráficos de fondo y sin añadir cabeceras.

## Regla de selección previa a la calificación

En las fotos de Base protegida se calcula el MSE de la política de azar menos el MSE de la política de bordes, promediando ambas semillas de cada escena. Se muestran el máximo y el mínimo sin exigirles signo. En caso de empate se ordena por identificador opaco. La tercera escena es la primera carta reservada por nombre. La imagen que se muestra en todos los casos es la primera semilla nominal. El valor agregado puede no coincidir con el de esa semilla. Se conservan las tablas de todas las escenas.

## Visor de comparación local

El [visor](../scripts/window_view.py) reúne los mismos tres ejemplos. Permite recorrer dos versiones en paralelo, ampliar hasta el 400 % y alternar la imagen, el error, el mapa de consultas y la ambigüedad restante. Al mover una imagen se mueve la otra. Elige el original en uno de los paneles si quieres contrastar las formas. Se mantiene visible incluso al activar los mapas.

```powershell
& $P -m scripts.window_view --exam "$L/exam" --requests "$L/requests" --recon "$L/recon" --scores "$L/scores" --tables "$L/tables" --out "$L/figures/visor.html"
```

El visor verifica las imágenes, las máscaras y el error cuadrático contra las filas calificadas antes de integrarlos en un HTML sin conexión. El coste se refiere a las lecturas y al envío de la máscara, excluye el cálculo. En un bloque consultado queda una sola posibilidad bajo los supuestos del ensayo. En los demás se muestra el logaritmo en base dos del número de originales compatibles con la primera lectura. Una región clara en este mapa puede tener poco error.

## English

Use the command after scoring. The generator creates self-contained HTML plates for text generation, candidate selection, explicit compositing and matched reconstruction experiments. The contact sheet includes every native text sample. Full-size images and the same central 128-pixel crops are preserved. The optional reference plates show both extremes of the two-seed random-minus-edge MSE difference and the first chart by name. They display the first seed regardless of its individual result. Figures are illustrative and all observations remain in the data tables.

The second command builds a local offline viewer. Compare the original and eleven stages for the protected Base model. Both panels share the same zoom and scrolling position. Toggle between the image, absolute error, remaining ambiguity and queried locations. Remaining ambiguity counts compatible inputs in log₂ units and drops to zero on a resolved block. A count alone does not predict the model’s error.
