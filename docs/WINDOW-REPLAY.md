# Repetir las pruebas de ventanas

[Guía sin modelos](ASK.md) · [Diseño G28](WINDOW-PROTOCOL.md) · [Lectores](WINDOW-READERS.md) · [Riesgo G29](ROBUST.md) · [Precisión G30](ROUNDING.md) · [Licencias de Klein](FLUX.md) · [Control Tiny-SD](THIRD-MODEL.md)

En un primer contacto basta con el [simulador sin instalación](https://nutmiguelelias-blip.github.io/vida-forge/medir.html#preguntar) o el [cuaderno 04](../notebooks/04_ventanas.ipynb). La reproducción completa usa varios modelos de varios gigabytes y puede tardar muchas horas. Aquí todo se ejecuta en la máquina local. Nunca hace falta montar una cuenta de almacenamiento.

## Ruta corta sin pesos

En Windows puedes comprobar el resultado finito sin GPU con un entorno limpio. El resultado se guarda fuera del repositorio.

```powershell
$C = "../lab-g28-cpu"
py -3.11 -m venv "$C/env"
$PC = "$C/env/Scripts/python.exe"
& $PC -m pip install -e .
& $PC -m scripts.window_bruteforce --out "$C/brute.json"
```

Se evalúan los dominios pequeños descritos en [G29](ROBUST.md). Este control no ejecuta generadores.

## Entorno del ensayo

Los ejemplos de PowerShell se ejecutan desde la raíz del repositorio, con una instalación de Python 3.11 y una carpeta de trabajo hermana vacía. Evita usar como destino la carpeta de una prueba anterior. Las dependencias pesadas aparecen solo en la reproducción completa. Las [instrucciones oficiales de PyTorch](https://pytorch.org/get-started/previous-versions/#v291) ofrecen distintas configuraciones. En la ejecución local se usaron PyTorch 2.9.1, CUDA 12.8, FP32 y una GTX 1650 de 4 GB. La lectura de pesos por capas limita la memoria de la GPU a costa de repetidas lecturas del disco. El límite del asignador de PyTorch es el 60 % en los guiones de generación. La memoria del controlador y de otros programas se cuenta aparte.

```powershell
$L = "../lab-g28"
New-Item -ItemType Directory -Path $L
py -3.11 -m venv "$L/env"
$P = "$L/env/Scripts/python.exe"
& $P -m pip install torch==2.9.1 torchvision==0.24.1 --index-url https://download.pytorch.org/whl/cu128
& $P -m pip install -r requirements.txt -e ".[flux,test]" lpips==0.1.4 tesserocr==2.13.0
& $P -c "import torch; print(torch.__version__,torch.version.cuda,torch.cuda.is_available()); assert torch.cuda.is_available()"
if ($LASTEXITCODE -ne 0) { throw "Se requiere CUDA para esta ruta" }
$env:OMP_NUM_THREADS="2"
$env:OPENBLAS_NUM_THREADS="1"
$env:MKL_NUM_THREADS="2"
$env:HF_HUB_DISABLE_IMPLICIT_TOKEN="1"
$env:TOKENIZERS_PARALLELISM="false"
& $P -m pytest -q
```

Se requiere una GPU CUDA operativa para el bloque completo. La biblioteca de OCR puede requerir la instalación local de Tesseract. Si un comando devuelve un código de error, revisa su mensaje antes de continuar con el siguiente.

## Comprobar la muestra y descargar los modelos

Primero se verifican 16 archivos de referencia y los controles de CPU. Las direcciones del Smithsonian pueden cambiar, así que se comprueba cada huella. Después se comprueban imágenes, modelos y revisiones frente a sus manifiestos. El modelo rápido y Base comparten archivos. Se puede usar `--reuse-fast` en un sistema de archivos que permita enlaces duros y tenga ambas carpetas en el mismo volumen. Suprimir ese argumento mantiene dos copias. Los pesos no se incluyen en este proyecto. El paso de descarga de LPIPS verifica además la versión y las huellas de los dos componentes.

```powershell
& $P -m scripts.window_exam prepare --run "$L/exam" --data "$L/photos" --download
if ($LASTEXITCODE -ne 0) { throw "Revisa el paso anterior antes de descargar los modelos grandes" }
& $P -m scripts.window_exam validate --run "$L/exam"
if ($LASTEXITCODE -ne 0) { throw "Revisa el paso anterior antes de descargar los modelos grandes" }
& $P -m scripts.train --models "$L/controls"
if ($LASTEXITCODE -ne 0) { throw "Revisa el paso anterior antes de descargar los modelos grandes" }
& $P -m scripts.window_controls --inbox "$L/exam/inbox" --models "$L/controls" --out "$L/inputs"
if ($LASTEXITCODE -ne 0) { throw "Revisa el paso anterior antes de descargar los modelos grandes" }
& $P -m scripts.fetch_flux --model "$L/klein" --variant fast --download
& $P -m scripts.fetch_flux --model "$L/klein-base" --variant base --reuse-fast "$L/klein" --download
& $P -m scripts.fetch_tiny --model "$L/tiny-sd" --download
& $P -m scripts.convert_tiny --model "$L/tiny-sd" --out "$L/tiny-safe"
& $P -c "from vida_forge.typography import check_languages; check_languages('$L/tessdata',True)"
& $P -c "from pathlib import Path; from scripts.perceptual import load_metric; load_metric(Path('$L/lpips'),True)"
$env:HF_HUB_OFFLINE="1"
$env:TRANSFORMERS_OFFLINE="1"
```

Sin `--replay` se crea una clave nueva. Para reproducir las lecturas de una edición ya revelada, añade `--replay` y el campo `key` de su archivo `evaluation.json` al comando de preparación, con una carpeta de examen nueva. La semilla futura no se debe revelar hasta cerrar las predicciones. Los identificadores opacos y los directorios separados son un control de procedimiento local. Un proceso malicioso con los permisos del usuario podría ignorar esa separación.

## Entrenamientos y generación

El ajuste de Base es de rango cuatro en la proyección final. Ambos ajustes proceden de las mismas dieciséis plantillas sintéticas. Se recargan con sus dos archivos de parámetros propios y el tronco permanece sin modificar. El comparador exige que los modelos coincidan con las huellas publicadas. `window_identify` valida los dos adaptadores y todas las entradas entrenadas. Si solo cambia el cronometraje, separa el registro local de la ficha de referencia. Si cambian las características de entrada o los pesos, se necesita una réplica independiente, no una sustitución silenciosa. Las bibliotecas numéricas y el orden de cómputo de la GPU pueden cambiar la última cifra.

```powershell
& $P -m scripts.head_probe text --model "$L/klein-base" --root "$L/trained"
& $P -m scripts.head_probe train --model "$L/klein-base" --root "$L/trained"
& $P -m scripts.window_identify --trained "$L/trained" --out "$L/heads"
& $P -m scripts.window_generate --fast "$L/klein" --base "$L/klein-base" --heads "$L/heads" --out "$L/text"
& $P -m scripts.window_tiny --model "$L/tiny-safe" --inbox "$L/exam/inbox" --out "$L/inputs" --text "$L/text"
& $P -m scripts.window_condition --inbox "$L/exam/inbox" --fast "$L/klein" --base "$L/klein-base" --heads "$L/heads" --out "$L/inputs" --context "$L/embeddings"
& $P -m scripts.window_condition --inbox "$L/exam/inbox" --fast "$L/klein" --base "$L/klein-base" --heads "$L/heads" --out "$L/inputs" --context "$L/embeddings" --phase rounding
```

La salida de Tiny-SD se usa solo para investigación local. Su configuración de origen no incluye un clasificador de seguridad. El experimento utiliza instrucciones fijas de cartas y restauración. No se ofrece un servicio público de generación. Se necesita revisar los píxeles antes de difundir cualquier ejemplo.

Para reanudar una operación interrumpida, conserva los archivos de modelo y los pares de representación y registro de texto, repite el comando de esa operación y deja que se validen las huellas. Los pasos de Base se guardan de manera alternada. En el examen de texto, el primer registro histórico de Base no incluye en cada paso la huella de su representación textual. Las huellas de las representaciones de las dos variantes de Klein se comparan al cerrar la selección. Si la caché cambia en mitad de una generación no puede atribuirse la trayectoria completa al registro anterior.

## Selección y cierre

Publica o entrega a un verificador independiente las huellas de cada cierre antes de pasar al siguiente. El archivo de selección contiene el criterio y las seis salidas por modelo. Las máscaras de adquisición se eligen usando solo las sumas y las dos propuestas ya obtenidas por método. El segundo canal se lee después de cerrar las máscaras. Cada estrategia parte de la misma proyección y solo accede a las respuestas de su propia máscara.

```powershell
& $P -m scripts.window_text lock --inputs "$L/text" --out "$L/letters"
$T = (Get-FileHash -Algorithm SHA256 -LiteralPath "$L/letters/selection.json").Hash.ToLowerInvariant()
& $P -m scripts.window_text grade --inputs "$L/text" --out "$L/letters" --languages "$L/tessdata" --lock $T
& $P -m scripts.window_queries --inbox "$L/exam/inbox" --inputs "$L/inputs" --out "$L/requests"
$Q = (Get-FileHash -Algorithm SHA256 -LiteralPath "$L/requests/request-lock.json").Hash.ToLowerInvariant()
& $P -m scripts.window_exam deliver --run "$L/exam" --requests "$L/requests" --out "$L/replies"
& $P -m scripts.window_restore --inbox "$L/exam/inbox" --inputs "$L/inputs" --requests "$L/requests" --replies "$L/replies" --out "$L/recon" --lock $Q
$R = (Get-FileHash -Algorithm SHA256 -LiteralPath "$L/recon/output-lock.json").Hash.ToLowerInvariant()
```

## Calificar y auditar

Únicamente después del cierre anterior se contrasta la salida contra las fotografías y los patrones. Para una clave nueva, `--replay` en el calificador permite una prueba distinta de la huella publicada. En una réplica del examen original omite ese modificador para exigir identidad con el compromiso original. El auditor debe recibir la huella guardada antes de abrir la reserva.

```powershell
& $P -m scripts.window_grade --exam "$L/exam" --inputs "$L/inputs" --requests "$L/requests" --recon "$L/recon" --out "$L/scores" --languages "$L/tessdata" --lpips "$L/lpips" --lock $R --replay
& $P -m scripts.window_compare --scores "$L/scores" --out "$L/tables"
Copy-Item -LiteralPath "$L/scores/costs.csv","$L/scores/evaluation.json" -Destination "$L/tables"
& $P -m scripts.window_replay --source "$L/tables" --out "$L/replayed"
& $P -m scripts.window_cut_audit --inbox "$L/exam/inbox" --recon "$L/recon" --lock $R --out "$L/cuts.json"
& $P -m scripts.window_external_audit --exam "$L/exam" --requests "$L/requests" --recon "$L/recon" --rows "$L/scores/rows.csv" --out "$L/audit.json" --lock $R
```

La reconstrucción guarda unos 2 GB de predicciones intermedias antes de medir. Las tablas reúnen medias de semillas por escena, con los grupos de fotos y cartas separados. `window_replay` vuelve a calcular las comparaciones a partir de una distribución tabular completa, que debe incluir los cuatro CSV por grupo junto con `evaluation.json`, `costs.csv`, `means.csv`, `paired.csv` y `summary.json`. No necesita modelos ni originales.

## English

Use a fresh sibling folder. The full experiment needs a CUDA GPU, several large model downloads and significant time. The CPU notebook, simulator and published numerical tables can be inspected separately. Follow the command blocks in order. Keep seeds hidden for a new trial and store the hashes independently between stages. A released evaluation key can be supplied to the preparation command to reproduce a specific trial. Keep weights outside the repository. Even with matching software, hardware can change model output. Different weight hashes identify a different replication. The final independent check recalculates errors, measurement compliance, queried blocks, unchanged pixels and per-block changes directly from the arrays. It does not attest to the origin of the model outputs. The local process split is procedural.
