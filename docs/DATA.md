# Fotografías de control / Photographic controls

## Español

La versión 1 del [manifiesto](../data/manifest.json) registra 18 escenas el 15 de diciembre de 2026. Se conservaron los archivos de cada colección tal como se distribuyen. El repositorio contiene sus identificadores y huellas. Las fotos se descargan aparte. Ninguna se usa para entrenar. Los permisos del código de Forge no se extienden a los datos.

| Uso | Procedencia y derechos | Límites |
|---|---|---|
| Desarrollo, 7 | [scikit-image 0.25.2](https://scikit-image.org/docs/0.25.x/api/skimage.data.html) y [procedencia por archivo](https://github.com/scikit-image/scikit-image/blob/e8a42ba85aaf5fd9322ef9ca51bc21063b22fcae/skimage/data/_fetchers.py). Brick, Chelsea, Coffee, Grass y Gravel llevan [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/). Clock y Rocket figuran como liberadas al dominio público. | Clock ya tiene desenfoque de movimiento. Algunas texturas se recortaron o transformaron en origen. La referencia es el archivo publicado. |
| Examen externo, 10 | [GB82 original](https://github.com/gianni-rosato/gb82-image-set/blob/502f9f94cb73d1ad5c89ce06fe6b100d0a27df8f/README.md#license), selección PNG de Gianni Rosato, CC0 1.0. | Se eligieron nombres de naturaleza, objetos y exteriores, evitando retratos humanos. La colección no acredita fotógrafos individuales. Es una submuestra, no el resultado oficial de GB82. [codec-corpus](https://github.com/imazen/codec-corpus) reúne conjuntos con distintas condiciones. No se extendió CC0 al resto ni se incluyó GB82-SC. |
| Examen histórico, 1 | [Earthrise, AS08-14-2383](https://images.nasa.gov/details/as08-14-2383), NASA / William Anders, Apolo 8, 24 de diciembre de 1968. [Identificación de NASA](https://ntrs.nasa.gov/api/citations/20250006936/downloads/A2Sci_to_BigPicture.pdf#page=8). [Espejo documentado](https://github.com/aimanmalib/spaceapps26/blob/d8bc67d02068c4c86a1d68da5f8926124a706226/REFERENCES.md) del JPEG mediano. | Uso factual local. Obra federal estadounidense, dominio público por derechos de autor en EE. UU. según [17 USC §105](https://www.copyright.gov/title17/92chap1.html#105), con [pautas NASA](https://www.nasa.gov/nasa-brand-center/images-and-media/). Sin presunción de permiso mundial, aval, uso de marca ni CC0. No redistribuir en este proyecto. La descarga directa de NASA dio HTTP 403. El espejo declara conservar el JPEG y no se pudo cotejar byte a byte con NASA. |

**Protocolo.** El campo `source` agrupa por colección, `scene` identifica la escena original y `path` parte de la carpeta de destino. No repartir derivados, recortes ni exposiciones de la misma escena entre particiones. Los identificadores del examen son públicos. Reservar `external` para una ejecución independiente tras fijar código, parámetros y métricas. No elegir algoritmos ni umbrales de restauración con esas fotos. Pueden ser conocidas por modelos preentrenados. Informar por colección y escena. Una escena histórica solo ilustra un caso.

### Reproducción / Reproduction

Desde la raíz, con Python, Pillow y NumPy / From the repository root with Python, Pillow and NumPy.

```powershell
python scripts/fetch_data.py --dest ../vida-forge-lab/data
python -m unittest discover -s tests -p test_manifest.py -v
# Custodia del examen y control de procedencia / Exam custody and provenance audit
python scripts/fetch_data.py --dest ../vida-forge-lab/data --split all
python scripts/fetch_data.py --dest ../vida-forge-lab/data --split all --offline --check-thumbnails
```

La primera orden descarga solo desarrollo. El modo sin red exige que existan todos los archivos solicitados. Se comprueban bytes, SHA-256 y dimensiones. Si hay una discrepancia, el programa se detiene sin reemplazar el archivo. Revisar su procedencia antes de volver a descargar en una carpeta vacía. Usar `--split all` para comparar también entre particiones.

**Control de copias.** Se compara una miniatura gris de 32 × 32 con su reflejo horizontal y las otras imágenes. La transformada discreta del coseno resume su estructura. Se descarta el brillo medio de los 8 × 8 coeficientes iniciales y se marca cada valor superior a la mediana. Se alerta cuando la distancia mínima entre orientaciones es ≤9 bits de 63. Umbral heurístico para revisión humana. La prueba local verificó 6 281 406 bytes, ninguna alerta en 153 pares y detección de 18/18 copias de control reflejadas, reducidas a una caja de 96 × 96 y recomprimidas en JPEG con calidad 75. Distancias máxima de copia 2 y mínima entre archivos 20. Sirve para controlar procedencia, sin medir calidad visual. Puede fallar con recortes, rotaciones, escenas parecidas o regiones uniformes.

**Fuentes aplazadas.**

- [LUCID CC0 v2](https://huggingface.co/datasets/Phips/lucid-cc0-v2) deriva de [nyuuzyou/pxhere](https://huggingface.co/datasets/nyuuzyou/pxhere). Ambas fichas indican CC0. Agruparlas como una sola procedencia y exigir vínculo al identificador PxHere y verificación individual previa. El filtro de miniaturas no basta para excluir parches. No se descargaron sus archivos masivos.
- [Natural Image Noise Dataset](https://commons.wikimedia.org/wiki/Natural_Image_Noise_Dataset) reúne tomas de una misma escena. Revisar la ficha de cada archivo y mantener juntas sus variantes. La licencia de metadatos no determina la de la foto.
- [Smithsonian Open Access](https://www.si.edu/openaccess) permite seleccionar objetos con archivos [marcados CC0](https://www.si.edu/openaccess/faq). La portada devolvió 403 al cliente local. No se incluyeron objetos sin comprobar cada activo.

## English

Version 1 records 18 scenes as accessed on 2026-12-15. The manifest stores the collection, scene, relative file path, attribution, terms, source links, commit, size, dimensions and SHA-256 for each item. The repository contains no photographs. Code licensing is separate. No photographic training is allowed by this protocol.

- **Development.** Seven scikit-image 0.25.2 examples. Five CC0 images and two public-domain releases (Clock, Rocket). Clock already has motion blur. Some textures were transformed upstream. The reference is the distributed file.
- **External.** Ten CC0 PNG files from Gianni Rosato’s GB82 collection, selected by subject name to avoid human portraits. Individual photographers are unspecified. Report as a subset. Other codec-corpus licenses vary. GB82-SC excluded.
- **Historical external case.** NASA / William Anders, Earthrise, 1968. US government work under US copyright rules, subject to NASA media guidelines linked above. Local factual research only. No worldwide clearance, endorsement, branding rights or CC0 claim. No redistribution here. NASA access returned HTTP 403. The pinned mirror describes an unchanged medium JPEG. Equivalence to the original NASA bytes remains unverified.

Run the commands above. The default retrieves development files only. Offline mode requires cached files. Mismatched content stops the run without overwriting. Use all files to audit across splits. Never split derivatives or repeated exposures of one scene. Freeze methods before external scoring. Public images could occur in pretraining. Report by collection and scene. A single historical case cannot establish generalization.

The audit checks exact digests and compares 63 median-thresholded low-frequency cosine coefficients from grayscale 32 × 32 thumbnails, excluding the mean. A minimum Hamming distance ≤9 over horizontal mirror orientations flags a possible copy. Local audit covered 6,281,406 bytes, 153 pairs with no flags (minimum 20), and 18/18 detected mirrored JPEG controls (96-pixel bounding box, quality 75, maximum distance 2). This heuristic can miss crops or rotations and confuse similar or flat scenes. It measures provenance risk only.

Deferred sources are linked above. Treat LUCID and PxHere as one family despite separate CC0 dataset cards. Require original identifiers for patches. Check NIND file rights individually and group exposures. Admit only Smithsonian assets individually marked CC0. No files from these three families were used.
