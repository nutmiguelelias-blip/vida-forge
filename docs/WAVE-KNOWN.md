# De dónde salió el 31,22 %

[Tabla recibida](../results/wave/exploratory/known.csv) · [Programa original](../scripts/wave_replay.py) · [Segunda cuenta](../review/wave_control.py) · [Resultados](../results/wave/exploratory/details.json) · [Predicción para imágenes nuevas](../results/wave/prediction.md)

**Sobre veinte imágenes conocidas, el error cuadrático medio de RGB bajó de 70,0070 a 48,1507.** El control midió exactamente 1 638 bloques situados en bordes. El candidato usó una predicción de contexto y dos rondas de preguntas al emisor que conserva el original. El coeficiente 31,22 % compara esas dos tareas completas. Es una exploración previa, sin prerregistro de esas veinte imágenes.

Se reprodujeron las veinte filas, el caso histórico adicional, las semillas alternativas y un decodificador de control que vuelve a leer los dos bytes de cada palabra. El registro de [ejecución](../results/wave/exploratory/replay.txt) se conserva. La huella SHA-256 de la tabla UTF-8 con saltos LF, sin salto al final, es `bc2c242255a07a0f5f38095a2c996920bc61593f50a05a6055f20e5d641db168`. Para obtener el MSE de una columna se divide cada entero por 589 824. La columna `best` es el promedio de otros tres sorteos prefijados. El nombre procede del programa recibido y no hubo selección a posteriori del menor error.

## El resultado cambia con la pregunta

| Qué se compara | Resultado |
| --- | ---: |
| Reducción del MSE medio frente a bordes | 31,22 % |
| Intervalo exploratorio emparejado, 95 % | 20,65 % a 40,14 % |
| Mediana de las veinte reducciones individuales | 13,54 % |
| Promedio de esas veinte reducciones | −9,64 % |
| Fotos que mejoraron / alcanzaron 20 % / empeoraron | 15 / 9 / 5 |
| Contribución de las tres mayores ganancias al ahorro total de error | 52,76 % |
| Reducción sin esas tres, análisis retrospectivo | 23,18 % |
| Frente al control por bordes con el mismo predictor de contexto | 10,52 % |
| Frente al contador convencional, con la misma regla adaptativa | 1,26 % |
| Contador convencional frente a bordes | 30,34 % |
| Mismo método con otra terna de semillas, frente a bordes | 31,27 % |

Si un error baja de 100 a 60 y otro sube de 1 a 2, la suma baja de 101 a 62. Las dos reducciones individuales son +40 % y −100 %, cuyo promedio es −30 %. Ambas operaciones son legítimas. La comparación principal divide las medias, con mayor peso relativo para imágenes que al inicio tenían más error. Los porcentajes individuales dan mucho peso a cambios pequeños cuando el error inicial era diminuto.

En GB82 el cociente de medias dio +29,08 % y en las imágenes de scikit-image +34,67 %. Empeoraron el atardecer, el foco, la casa, la Luna y la retina pública. En *Earthrise* el error aumentó un 248,35 %. Se conservó como caso externo en el informe recibido. Al agregarlo, la reducción conjunta pasa a 30,85 %. Los intervalos repiten 100 000 veces el muestreo de diez imágenes de cada colección con reemplazo, semilla 20261215. No miden el sesgo de selección ni la búsqueda previa de una receta prometedora.

## Qué se pagó

Cada original es RGB de 256 × 256. La suma ruidosa de cada canal de cada bloque de 2 × 2 cuesta 30 bits por bloque o 61 440 bytes por imagen. Esta lectura es común. El control por bordes de la comparación original copia 1 638 bloques del original. Transportar una máscara de 16 384 bits y tres lecturas exactas protegidas de 27 bits por bloque elegido costaría 18 633 bytes con alineación en el protocolo de Forge. En el programa exploratorio la copia se hizo por sustitución directa.

La alternativa añade 2 048 bytes, un bit físico en promedio por bloque. Hay 10 752 comparaciones de magnitud y 3 584 de signo. Los dos extremos comparten el primer registro, la calibración y el estado del intercambio. Cada grupo de 14 respuestas viaja en un entero de 16 bits con un error independiente acotado por ±1 por palabra. No hay 16 384 decisiones útiles. Se simulan **58 720 256 detecciones en esperanza por imagen y sorteo**, 4 096 en promedio por pregunta. Las tres repeticiones son para medir variación. Ninguna salida combina los mensajes de tres sorteos.

El emisor calcula proporciones de brillo a partir de RGB ya digitalizado. La variante `wave` simula interferencia de dos amplitudes con fase relativa supuesta y una predicción compartida. No se recupera una fase física de un archivo. La configuración para el signo usa el contador directo. Con visibilidad 0,99 la mejora baja a 20,35 %, con visibilidad cero se convierte en un aumento de error del 20,34 %. A 512 detecciones esperadas por pregunta con otra terna, la reducción fue 23,47 %. El canal digital ideal sin ruido de conteo logró 33,32 %. Son comparaciones de un simulador que ya conoce el original, sin dispositivo físico ni prueba de ventaja cuántica. La primera lectura, la referencia del segundo modo y la óptica no tienen un presupuesto de energía calibrado.

## Repetir el resultado conocido

El ejecutable conserva el diseño de directorios del programa recibido. Desde el repositorio, con Python 3.11.9 y una carpeta hermana de laboratorio nueva, en PowerShell

```powershell
python -m venv ../vida-forge-lab/env
$py = (Resolve-Path ../vida-forge-lab/env/Scripts/python.exe).Path
& $py -m pip install numpy==2.3.5 Pillow==12.1.1 scipy==1.16.3 scikit-image==0.26.0
$env:OPENBLAS_NUM_THREADS="1"
$env:MKL_NUM_THREADS="1"
$env:OMP_NUM_THREADS="1"
$env:NUMEXPR_NUM_THREADS="1"
& $py -B -m scripts.fetch_data --dest ../vida-forge-lab/data --split all
& $py -B -m scripts.sequence_workspace --training ../vida-forge-lab/data --out ../wave-local
$env:PYTHONPATH = (Resolve-Path ../wave-local).Path
& $py -B -u ../wave-local/scripts/wave_replay.py
& $py -B -m review.wave_control --input results/wave/exploratory/known.csv --out ../wave-review.json
```

El [primer catálogo](DATA.md) documenta GB82, la imagen histórica y las siete fuentes de desarrollo que aquí sí se usan para la regresión. Los [otros diez archivos](../data/wave-known.json) pertenecen a la distribución de [scikit-image 0.26](https://scikit-image.org/docs/0.26.x/api/skimage.data.html). Se consultaron las fichas del paquete, con [Middlebury](https://vision.middlebury.edu/stereo/data/scenes2014/) para la motocicleta. No se presupone CC0 para todo el conjunto ni se redistribuyen fotografías. Las dos imágenes oculares de prueba son muestras públicas del paquete. El estudio no interpreta imágenes clínicas.

## English

An exploratory run was reproduced exactly on twenty known images plus one separate historical case. The 31.22% reduction compares mean squared errors against a fixed edge baseline. Fifteen scenes improved, nine reached the 20% target and five got worse. The median per-scene reduction was 13.54%, while the mean of individual reductions was −9.64%. The advantage over a direct counter using the same adaptive protocol was 1.26%. At full visibility the simulation assumes a shared context, the original at the sender, 2,048 extra bytes and an expected 58,720,256 detections per image per trial. There is no physical sensor validation or evidence of quantum advantage. Earthrise was evaluated separately and its MSE increased by 248.35%.
