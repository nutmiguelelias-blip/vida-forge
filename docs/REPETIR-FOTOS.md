# Cómo refutar o reproducir el estudio de 144 fotos

[Resultados](FOTOS-NUEVAS.md) · [Explorador](https://nutmiguelelias-blip.github.io/vida-forge/web/fotos39.html) · [English](#english)

Hay tres niveles de comprobación. El primero reconstruye la cifra desde la tabla anónima. El segundo compara con fotografías y lecturas. El tercero vuelve a ejecutar el generador. Solo el último requiere sus parámetros. Para una repetición prospectiva hará falta otra muestra que no haya intervenido en la elección de reglas.

## 1. Cifras con Python

Desde la raíz del repositorio, con Python 3.11, esta operación usa solo la biblioteca estándar. Lee las dos semillas en [la tabla anónima](../results/fresh39/anonymous.csv), los [códigos](../results/fresh39/aliases.json), las [fuentes](../results/fresh39/sources.json) y la huella de la tabla. No importa la biblioteca de VIDA, no abre imágenes y no utiliza el resumen publicado.

~~~powershell
py -3.11 -I -B scripts/fresh39/desde_cero.py
~~~

`sse_t` y `sse_g` son sumas enteras de los errores al cuadrado de la opción prudente y del filtro anterior. El contraste puntual llega al 9,55 % si `9045 × sse_g - 10000 × sse_t` es no negativo. Una sola cifra no decide la prueba. Hace falta el intervalo.

Para la siguiente ruta usa una carpeta de trabajo nueva, fuera del proyecto. NumPy genera los mismos sorteos. El lector de contraste suma enteros y ordena fracciones exactas. El lector general verifica también las otras comparaciones y los compromisos.

~~~powershell
$L = "../vida-repeticion-39"
py -3.11 -m venv "$L/env"
$P = "$L/env/Scripts/python.exe"
& $P -m pip install numpy==2.3.5
& $P -I -B scripts/fresh39/desde_cero.py --intervalo
& $P -B scripts/fresh39/comprobar.py
~~~

Cada una de las 200.000 extracciones contiene 144 fotografías, doce por estrato. Una escena repetida conserva sus dos realizaciones y todos los métodos. Se usan la semilla 39161216, orden léxico de los estratos y luego de los identificadores, generador `default_rng`, cuentas multinomiales y percentiles lineales 2,5 y 97,5. Una réplica puede discrepar en las últimas cifras por el orden aritmético. Se comparan las estimaciones con tolerancia absoluta de 1e-9 puntos porcentuales.

Los [controles de programación](../tests/test_fresh39_replay.py) incluyen una fila ausente, una repetida, una pérdida negativa, una etiqueta desconocida y los dos lados del umbral, incluida la igualdad. El [protocolo de cálculo](../scripts/fresh39/resumen.py) explica controles y remuestreos secundarios. El lector anónimo adicional se ejecutó por separado. Se publican su [huella y sus resultados](../results/fresh39/other.json). El recálculo desde cero no requiere su instalación.

## 2. Repetición con originales y CPU

Este paso opcional contacta con los dos archivos públicos y descarga las copias de trabajo de la selección. Comprueba la licencia de cada entrada antes de reutilizar una imagen. El acceso a los enlaces puede cambiar. Si los bytes ya no son los mismos, el programa se detendrá y conservará la incidencia. No se cambia la imagen por otra para terminar la tabla.

~~~powershell
& $P -m pip install pillow==12.1.1 scipy==1.16.3 scikit-image==0.26.0 requests
$env:PYTHONPATH = (Get-Location).Path
& $P -B scripts/fresh39/atribucion.py --manifest results/fresh39/sources.json --out "$L/control" --download
if ($LASTEXITCODE -ne 0) { throw "Falta reproducir una fuente o una lectura" }
& $P -B scripts/fresh39/repetir_pixeles.py --images "$L/control/fuentes" --inbox "$L/control/entrada"
~~~

También puedes colocar por tu cuenta las imágenes con el nombre `<identificador>.jpg` en la carpeta `fuentes` y omitir `--download`. Se cotejan hashes antes y después de orientar y recortar. La semilla publicada por escena reproduce cada lectura. Los controles `classic` y `classic_plus` se calculan desde esas sumas y se comparan con los píxeles comprometidos mediante sus huellas, además de las pérdidas y SSIM. Sus dos copias son idénticas porque la interpolación es determinista. El recuento de 576 filas no equivale a 576 fotografías.

## 3. Repetición completa

Consulta [cómo se reconstruyeron los adaptadores de G28](WINDOW-REPLAY.md) y la [ficha del modelo](https://huggingface.co/black-forest-labs/FLUX.2-klein-base-4B). Se utilizó la variante Base de Klein 4B. Sus parámetros y los del adaptador no se distribuyen aquí. La ejecución puede requerir varios gigabytes de descarga y horas de cómputo. Conserva el entorno de PyTorch y CUDA de la receta original y registra cualquier cambio de máquina.

Ejecuta las etapas de preparación de Base, entrenamiento e identificación de G28 en la misma carpeta externa. Las carpetas resultantes son `klein-base` y `heads`. Solo se necesita el texto de condicionamiento de Base para R39. Las siguientes líneas permiten recomponer esa entrada, usar los lotes protegidos y revisar todas las matrices. En PowerShell, conserva la variable `PYTHONPATH` del paso anterior.

~~~powershell
& $P -m scripts.fetch_flux --model "$L/klein-base" --variant base --download
$env:HF_HUB_OFFLINE = "1"
$env:TRANSFORMERS_OFFLINE = "1"
$env:OMP_NUM_THREADS = "2"
$env:OPENBLAS_NUM_THREADS = "1"
& $P -m scripts.head_probe text --model "$L/klein-base" --root "$L/trained"
& $P -m scripts.head_probe train --model "$L/klein-base" --root "$L/trained"
& $P -m scripts.window_identify --trained "$L/trained" --out "$L/heads"
if ($LASTEXITCODE -ne 0) { throw "Identidad de los adaptadores sin confirmar" }
& $P -c "from pathlib import Path; from scripts.window_generate import prepare_prompt; from scripts.window_input import PROMPT; prepare_prompt(Path('$L/klein-base'),Path('$L/context'),PROMPT)"
& $P -B scripts/fresh39/infer39.py --base "$L/klein-base" --heads "$L/heads" --context "$L/context" --inbox "$L/control/entrada" --out "$L/generado"
if ($LASTEXITCODE -ne 0) { throw "La inferencia ha quedado incompleta" }
& $P -B scripts/fresh39/repetir_pixeles.py --images "$L/control/fuentes" --inbox "$L/control/entrada" --infer "$L/generado"
~~~

Si ya preparaste los modelos y los adaptadores, salta la descarga y el entrenamiento. Para reanudar la inferencia, utiliza su misma orden y el mismo directorio. Si las entradas, parámetros o píxeles no coinciden, conserva esa ejecución como una réplica con diferencias. No sustituyas las huellas para hacerla coincidir. Volver a calificar una propuesta guardada verifica el procesamiento y el juez, pero no vuelve a muestrear el generador.

La [prueba formal y la demostración del empate](LECTURA7.md) se pueden ejecutar sin el generador. La prueba de Lean verifica las relaciones matemáticas bajo sus hipótesis. El programa contrasta por separado el orden de los píxeles, la aritmética, los datos y las huellas.

## Cómo poner en duda el resultado

1. Recalcula la cifra en la tabla completa, incluidas las pérdidas y los empates. Cita el identificador de cualquier fila cuya cuenta no cierre.
2. Para una foto concreta, separa el cambio de SSE frente al filtro anterior del cambio frente a la propuesta inicial. Un perjuicio frente al filtro anterior no basta para invalidar una garantía referida a la propuesta inicial.
3. Para atacar la garantía, da cuatro enteros de 0 a 255, una lectura a distancia máxima uno de su suma, una propuesta inicial y una salida de la regla que empeore la suma de errores cuadrados de ese grupo. Una sola intensidad que empeore no alcanza para ello.
4. Para atacar la transferencia a más fotografías, congela el rival, la muestra, las semillas y el umbral antes de medir. Reporta el cociente de medias, su intervalo por escena y los fallos. Usa una fuente distinta si quieres probar otra población.

## English

[Study](FOTOS-NUEVAS.md#english) · [Interactive explorer](https://nutmiguelelias-blip.github.io/vida-forge/web/fotos39.html?lang=en)

Follow the numbered command blocks above from the project root. The first command uses only Python's standard library. It joins two seeds and the anonymous judge table through the codebook. Run `desde_cero.py --intervalo` with NumPy 2.3.5 to regenerate the stratified multinomial counts and calculate both percentile endpoints with integer sums and rational order statistics. The separate `comprobar.py` audit also checks the published tables and commitments.

The second route retrieves only the pinned working copies when `--download` is supplied. Source URLs can disappear or change. A byte mismatch is a documented non-replication. Do not silently replace an image. The CPU-only route checks both classical branches, including their output hashes, SSE, absolute errors and SSIM. The two seeds of each deterministic method are duplicates for weighting purposes.

Use the [G28 environment and adapter instructions](WINDOW-REPLAY.md) for the optional third route. Base weights, the two heads and the conditioning embedding must match the experiment. The full replay checks 3,456 output rows from 144 scenes with two realizations and twelve methods. A different device or numerical environment may change pixels. Keep a distinct run when this occurs.

A falsification of the four-sample guarantee requires a legal block, a valid sum, the initial proposal and a strictly larger summed squared loss after correction. To test whether the measured percentage generalizes, freeze a fresh cohort and a comparator before measuring. Report all losses and paired scene-level uncertainty, with an explicit description of the new population.
