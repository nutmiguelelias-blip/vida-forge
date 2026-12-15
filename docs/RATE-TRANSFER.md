# Repetición con veinte objetos nuevos / Replication on twenty new objects

[Predicción previa](../results/windows/transfer/prediction.md) · [Barrido G32](RATES.md) · [Inventario de imágenes](../data/rate-transfer.json) · [Programa](../scripts/rate_transfer.py)

## Español

Para comprobar si la conclusión cambia al escoger otras escenas, repetimos por separado el barrido de la media proyectada con cuatro objetos de cada una de cinco categorías. Las categorías coinciden con la primera [réplica del Smithsonian](REPLICATION.md). Los objetos y las fotografías son diferentes. Los 20 objetos permanecen separados de las 16 imágenes abiertas y las cuatro cartas del estudio principal. No añadimos inferencias de FLUX.

Usamos listas de metadatos de [Smithsonian Open Access](https://www.si.edu/openaccess/faq) en el orden recuperado antes del ensayo. Por registro se eligió la primera foto indicada como CC0 en el campo de uso del recurso. Se descartaron 17 registros anteriores y seis direcciones que devolvieron HTTP 404. Se verificaron el tamaño, la longitud y la huella de cada archivo. El inventario conserva autoría, fecha, identificadores de objeto y de imagen, créditos, vínculos y huellas de los listados utilizados. Los 20 archivos ocupan en total 1 872 316 bytes. No se distribuyen las imágenes originales.

Revisamos las 1 653 parejas entre las 20 imágenes de réplica y 38 imágenes previas, incluida la calibración. El mínimo fue 12 bits distintos en una huella de 63, permitiendo reflexión horizontal. Los identificadores y las huellas SHA-256 también se contrastaron con el manifiesto público de G28. La comparación visual automatizada con los archivos de esas 16 fuentes se reserva hasta cerrar los dos exámenes. Una distancia de hasta nueve bits activa un análisis de sensibilidad sin los objetos cercanos, sin sustituirlos. Estas comprobaciones pueden omitir derivados y no garantizan independencia estadística entre objetos semejantes.

La réplica reutiliza sin ajuste las políticas, las tablas, los filtros, los precios, la tolerancia al ruido y el estimador de G32. Cambian las escenas y la semilla de simulación. Se comprometen la clave, el código y las mediciones antes de enviar los mensajes. Un proceso de recuperación sin argumento de originales produce 780 imágenes. El evaluador requiere la huella del cierre. Este aislamiento es lógico y los procesos comparten el mismo equipo.

La unidad de análisis es un objeto de museo. Los 20 000 remuestreos se realizan dentro de las cinco categorías, con cuatro registros por categoría y semilla 321589. La reducción se calcula como porcentaje de la media del error del control fijo que desaparece al cambiar de política. Conservamos las 28 opciones, el control fijo de 1 638 mediciones, los nueve controles de coste reducido y la media inicial. El tiempo de emisión refleja cálculo compartido y excluye la creación separada del mensaje de control fijo. El tiempo de recepción del control incluye su propia lectura de archivo.

## Reproducción

Se utilizan las variables de la [secuencia G32](RATES.md), incluida la función `Get-FileDigest`. El directorio `$D` debe estar fuera del repositorio y `$First` contiene las 16 imágenes verificadas de G28. Sin `--replay` se crea una nueva semilla aleatoria. Para repetir la misma medición debe usarse la semilla del cierre de calificación.

```powershell
& $P -m scripts.rate_transfer prepare --data "$D/data" --exam "$D/exam" --download
$C = Get-FileDigest "$D/exam/commitment.json"
& $P -m scripts.rate_transfer send --exam "$D/exam" --messages "$D/messages" --commitment $C
$M = Get-FileDigest "$D/messages/transfer.json"
& $P -m scripts.rate_transfer receive --inbox "$D/exam/inbox" --messages "$D/messages" --out "$D/predictions" --receipt $M
$Q = Get-FileDigest "$D/predictions/predictions.json"
& $P -m scripts.rate_transfer score --exam "$D/exam" --messages "$D/messages" --data "$D/data" --first-data "$First" --predictions "$D/predictions" --out "$D/results" --lock $Q
```

## English

We repeat the mean-decoder experiment on twenty new Smithsonian objects, four per category. We retain the G32 calibration and compare all 28 viable candidates against 1,638 exact edge queries. The study also retains a control at each reduced budget and a zero-extra-data control. The 20 objects are a separate sample. No generator is run in this replication.

The manifest contains individual CC0 asset records, attribution, dates and file hashes. We excluded earlier identifiers and unavailable URLs in fixed list order. We checked duplicate hashes and perceptual distances separately from the outcome metrics. The final cross-check against the original G28 images is deferred until both sets of predictions have been locked. The statistical unit is the object. We use 20,000 paired resamples within five categories. The simultaneous interval covers the declared candidate family within this replication. It does not account for other studies, topics or acquisition conditions.
