# Reproducir las pruebas del canal

[Presentación](CANAL.md) · [Probar en el navegador](https://nutmiguelelias-blip.github.io/vida-forge/web/canal.html) · [English](#english)

## Nivel 1 · Calcular con las tablas

En la raíz del proyecto ejecuta `python scripts/channel/comprobar.py --todos`. No requiere las fotos ni las bibliotecas de aprendizaje. Con `--intervalos` requiere NumPy. El [lector](../scripts/channel/comprobar.py) también incluye un enumerador pequeño para comprobar por fuerza bruta el conjunto de futuros admisibles.

En [pilots.csv](../results/channel/pilots.csv) hay 16 filas de escena y 56 columnas de pérdidas. Las cifras son enteros. En cada columna, una fila expresa la suma de errores cuadrados de dos semillas en 256 × 256 × 3 intensidades. Si el método es determinista se duplica la suma solo para mantener la escala. Divide entre 393 216 para obtener el MSE de la escena. Las columnas terminadas en `20` o `30` acumulan además el número indicado de realizaciones del canal. Divide también entre ese número. Para que cada foto cuente una vez, se promedian las realizaciones dentro de la escena antes de calcular el cociente entre los MSE medios. No promedies porcentajes por foto.

| Campos | Interpretación |
|---|---|
| `id`, `group` | Identificador histórico y estrato para el remuestreo. Hay ocho GB82, cuatro cuencos y cuatro conchas. |
| `G`, `T`, `C` | G29 certificado, R38 prudente sobre propuestas protegidas de FLUX y R38 prudente sobre interpolación cúbica. Se conservan las sumas medidas en la decisión del bit. Cada método de partida puede dejar grupos fuera de la banda de medida. |
| `T1`, `C1`, `Tf`, `Cf`, `Ts`, `Cs` | Eje elegido, eje fijo, y eje elegido con aprobación estricta por canal y semilla. Un bit por bloque. |
| `tree`, `p-ok` | Árbol continuo y árbol con 16 bits por grupo de 16 bloques. |
| `d-first`, `p-first`, `d-last`, `d-onepct`, `p-onepct` | Error en el primer bit de las dos tramas, último bit del continuo y una sola máscara al 1 % compartida por las dos variantes. |
| `strict-tree`, `edge-tree`, `axis`, `p-static-onepct`, `skip`, `fixed`, `depth1`, `depth2` | Estricto por color, predictor por bordes, estático por ejes, estático con ruido, salto de consultas redundantes, primera consulta sin redistribuir y dos límites de profundidad. |
| `3adaptive`, `3random`, `6adaptive`, `6edge` | Tres o seis propuestas y comparación del reparto contra azar o bordes. |
| `packet_A`, `packet_B`, `packet_A20`, `packet_B20`, `packet_F20` | Reparto de 8 a 24 bits entre 16 bloques y de 4 a 16 entre 8 bloques, en limpio y con ruido. F es el paquete anterior. |
| `fec_A20`, `fec_F20`, `fec_shuffle20` | Protección selectiva, modo 11 fijo sin cabecera y asignación al azar de la misma cantidad de protección. |
| `noise_…30` | `earlier` es el anterior informado. `hard` usa decisión dura. `blind` estima la tasa. `fixed` presupone 1 %, `oracle` conoce la tasa, `robust` presupone 1,5 % y `dry` presupone cero. |
| `fb_…30` | Retorno con 32 bits de control, perfil sin coste de control y otra tanda para ambos. El control sin retorno con la misma reserva produjo las mismas pérdidas que el sistema de retorno en las dos tandas al 1 %. |
| `futures_…30` | `min` protege frente al conjunto compatible, `all` frente a los tres estados, `regret` frente al máximo exceso sobre el mejor de cada columna, `point` estima un estado, `keep` conserva la última lectura y `free` usa protección media sin controles. `Net` incorpora la red de detalle. |

El ruido independiente se aplica con `default_rng(3769 + h + 10000*j)`, donde `h` es la fila desde cero en su orden original. Para los paquetes iniciales con una sola máscara, `j=0`. Para reparto variable y paridad se usan 1 a 20. Para el estimador y el retorno inicial, 41 a 70. La segunda tanda de retorno usa 101 a 130. En FE-FUTUROS-01 los índices de prueba son 901 a 930 al 1 %. El mismo índice mantiene la correspondencia de las inversiones dentro de cada comparación. Los perfiles alteran el lugar que ocupa cada respuesta en el flujo.

En [futures.json](../results/channel/futures.json), `constant.sse` recoge las sumas sobre 30 realizaciones por escena. `constant.ci` contiene los percentiles 1,25, 2,5, 97,5, 98,75 y la desviación estándar del remuestreo. `time` reúne cuatro regímenes por cuatro demoras. Cada objeto contiene `groupG` y `groupSSE` para las ocho unidades temporales del remuestreo y `groupRisk` para los tres niveles impuestos en las historias compartidas. Divide sus sumas por `decisions × 393216` para obtener los errores medios de riesgo. El máximo individual se informa por separado porque no se puede deducir de una media. `params` indica solamente el número de parámetros por pliegue.

La tabla incluye las pérdidas principales de los pilotos anteriores. Los cambios de tasa, el ensayo de silencio y el de llegada se documentan como resúmenes históricos en [el artículo](CANAL.md). No se pretende repetir esos tres barridos a partir del CSV.

## Nivel 2 · Volver a calcular FE-FUTUROS-01

Esta ruta requiere preparar antes los materiales abiertos de [G28](WINDOW-REPLAY.md) y [R38](REPARACION-REPLAY.md). Utiliza únicamente sus 16 escenas de desarrollo, en el orden registrado. Un conjunto de archivos con huellas diferentes no sirve para esta reproducción. No se descargan datos automáticamente. La versión comprobada usa Python 3.11.9, NumPy 2.3.5 y PyTorch para CPU. Dentro del directorio externo del histórico deben existir los siguientes elementos.

- `windows-G28/inbox` contiene `index.json` y mediciones `.sum`.
- `windows-G28/vault` contiene matrices de referencia del histórico.
- `window-recon` contiene los resultados certificados para las semillas 708093 y 527681.
- `r38-decisions` conserva las matrices prudentes de los métodos protegido y clásico.

El ejemplo parte de la raíz de un repositorio ya instalado. Usa un directorio de laboratorio hermano y una salida nueva en cada réplica. Si tu laboratorio está en otro sitio cambia las rutas del ejemplo.

```powershell
$programas = Join-Path (Get-Location) 'scripts/channel'
$lab = (Resolve-Path -LiteralPath '../vida-forge-lab').Path
$salida = Join-Path $lab ('canal-' + [guid]::NewGuid().ToString('N'))
$env:OMP_NUM_THREADS = '1'
$env:OPENBLAS_NUM_THREADS = '1'
$env:MKL_NUM_THREADS = '1'
$env:NUMEXPR_NUM_THREADS = '1'
$env:CUDA_VISIBLE_DEVICES = ''
Push-Location -LiteralPath $lab
try {
    python -IB -X utf8 "$programas/medir.py" $salida
    if ($LASTEXITCODE -ne 0) { throw 'Falló el cálculo de las tramas.' }
    python -IB -X utf8 "$programas/calificar.py" $salida
    if ($LASTEXITCODE -ne 0) { throw 'Falló la evaluación.' }
} finally {
    Pop-Location
}
Get-FileHash -LiteralPath "$salida/futures.json", 'results/channel/futures.json'
```

[medir.py](../scripts/channel/medir.py) llama al [motor](../scripts/channel/motor.py) que recalcula la tabla de sensibilidad en cada grupo de entrenamiento, entrena dos redes por separado y registra los resultados potenciales. Los parámetros aprendidos se crean localmente fuera del repositorio. [calificar.py](../scripts/channel/calificar.py) verifica el ajuste, conserva el orden temporal, prueba historias por enumeración y compara los perfiles. El programa de reproducción opera sobre escenas cuyo resultado ya se conoce. La separación del software no constituye un doble ciego externo. Distintas versiones de bibliotecas o hardware pueden cambiar el entrenamiento. Si difieren las huellas compara las tablas por escena y conserva las discrepancias.

La réplica local de esta versión recalculó las prioridades en ambos pliegues, volvió a entrenar las dos redes y reconstruyó el banco de las 16 escenas. Al comparar el resultado con el fichero público coincidieron tanto los valores como los bytes. La huella SHA-256 con finales de línea LF es `e564fe1f2f965b38bb5aefe258678d829b695beb479648ce2a911c7c0cd00bc1`. Se trata de una repetición dentro del mismo entorno del proyecto.

El [visor](../web/canal.html) contiene sus propios datos numéricos para poder abrirse desde disco. La comprobación pública no exige cargar ninguna fotografía. Las condiciones de imágenes y modelos están descritas en [datos](DATA.md), [G28](WINDOW-PROTOCOL.md) y [FLUX](FLUX.md).

## English

From the project root, run `python scripts/channel/comprobar.py --todos` for a standard-library replay. Add `--intervalos` to recompute paired intervals with NumPy. Each integer in the loss table is twice a single-scene RGB sum of squares or the sum over two seeds. Divide by 393,216 and also by the suffix 20 or 30 when present. Compare the resulting mean square errors across 16 scenes. The first two columns give the scene and resampling stratum.

The full FE-FUTUROS-01 replay requires previously prepared G28 measurements, reference matrices, two protected outputs per picture and the R38 results listed above. Run the two scripts from that external data directory with a fresh output path, as in the PowerShell example. The motor refits sensitivity from training data. Network parameters stay outside the source tree. The repository provides program code, numerical losses and aggregate checks. Earlier changes in noise, the feedback schedule and the delayed-forecast pilot are reported as historical summaries.
