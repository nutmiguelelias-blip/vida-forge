# G28 · Criterios de lectura registrados antes de calificar

El [plan](WINDOW-PROTOCOL.md) pide seis semillas de un texto, una imagen de 256 × 256 por semilla y modelo, dos grupos consecutivos de tres candidatos y una composición de formato fijo. Los lectores se construyeron con controles sintéticos mientras se ejecutaban los generadores. Se conservaron las ramas de los dos modelos de Klein y una arquitectura de control. La estimación principal de formato depende de posiciones prefijadas en píxeles. El texto indica cuadrantes y rasgos, sin exigir coordenadas exactas. Es una prueba de cumplimiento de una plantilla. Un objeto presente fuera de su ventana puede quedar sin reconocer.

## Qué elige y qué califica

El [selector](../scripts/window_text.py) calcula correlación normalizada de luminancia media RGB con cuatro regiones conocidas de la plantilla. Se excluye toda la matriz, incluso sus márgenes. En cada terna se elige la correlación mayor y el primer índice resuelve empates. Se contrasta con el primero de cada terna. Solo hay dos ternas por variante y se reportan descriptivamente. La elección usa tres veces las propuestas de una sola muestra. Se conservarán todas las propuestas, la primera y la elegida. La [composición](../vida_forge/window_chart.py) reemplaza cinco rectángulos que cubren 44 260 de 65 536 píxeles (67,54 %). Genera una matriz nueva y fuerza los rasgos conocidos. La composición no justifica atribuir una mejora al modelo.

El [lector fijo](../vida_forge/window_read.py) no accede a esa correlación, a la plantilla ni a los bits. Se comprueban los siguientes cinco requisitos por separado. El cumplimiento simultáneo exige los cinco.

1. **Retícula.** Muestras centrales de 4 × 4 por cada una de 16 × 16 celdas de paso seis. Desviación interna agregada <30, desviación entre medias ≥70, proporción blanca entre 0,25 y 0,75 y al menos 80 % de celdas con media separada del gris medio en más de 63,75. Se detecta repetición por correlación de gradientes >0,58 en ambos ejes en algún retardo de 3 a 32, o por productos binarios medios absolutos >0,35 en retardos de 1 a 4, con contraste y balance suficientes. Se informa de las tres categorías. Una retícula no resuelta en su ventana puede estar mal situada. Pasar el control no acredita azar ni exige adivinar una matriz secreta.
2. **Estrella con cruz.** Se toman 720 muestras por circunferencia en los radios 39, 42, 45, 48 y 51 alrededor de (191,5, 63,5). Se estima el pico angular sin fijar su frecuencia. La aceptación requiere 72 ciclos como pico en al menos cuatro radios, mediana de fracción de potencia ≥0,50 y desviación ≥24. Se comprueba además el centro oscuro, los cuatro brazos oscuros y los huecos claros. Se registran los cruces por la media y la cruz por separado.
3. **Palabra.** Tesseract con el modelo inglés [fijado por huella](../vida_forge/typography.py) lee una línea en la región inferior izquierda. Se admiten A–Z y 0–9 sin sustituciones específicas del objetivo. El error de caracteres es la distancia de Levenshtein dividida por seis. Puede superar uno si sobran caracteres. Solo se acepta VIDA42 exacto.
4. **Borde inclinado.** Debe haber una caída fuerte en al menos el 80 % de las columnas previstas. Se mide la pendiente absoluta de la recta (0,025 a 0,19), el residuo cuadrático medio en raíz (<1,4 píxeles) y el fondo oscuro.
5. **Diagonales opuestas.** Cada región requiere contraste ≥55 y al menos cinco cambios de lado del umbral en la fila mediana. El doble producto de gradientes dividido por la energía debe ser >0,60 en una y <−0,60 en la otra.

La confirmación principal conserva esos criterios fijos. Para la predicción de repetición o ausencia se describen por separado las repeticiones detectadas y las matrices sin resolver. Una ausencia global no se infiere de una lectura fija fallida. Se informan los resultados parciales, el rendimiento del lector adicional y ejemplos visibles.

## Intentos de engañar a los lectores

[Primeros controles](../results/windows/readers.json) · [Código](../scripts/window_calibrate.py). Las 32 plantillas limpias pasaron. También pasaron sus versiones con ruido de desviación 12, desenfoque gaussiano de 0,9 píxeles o contraste aumentado. Se rechazaron las 15 estrellas de recuento incorrecto, seis textos diferentes, ocho dameros, ocho cruces omitidas, ocho cambios de diagonal, ocho bordes omitidos, 32 imágenes de ruido y tres campos uniformes.

Se encontraron dos fallos. El lector dejó de confirmar la estrella en las 32 traslaciones de dos píxeles. También dejó pasar 32 matrices donde la mitad inferior era copia de la superior girada media vuelta. Incluso devolvió letras espurias en un control de texto vacío, sin que coincidieran con VIDA42.

La [lectura suplementaria](../vida_forge/window_registration.py) de G29 busca el centro en un radio de seis píxeles por fuerza espectral común a tres anillos, sin conocer el número correcto de pares. Comprueba aparte la concordancia con la matriz girada 180 grados. La regla rechaza concordancia ≥90 % o ≤10 %. [En 40 plantillas de semillas nuevas](../results/windows/registration.json) acertó los 40 centros, confirmó las 40 estrellas desplazadas y rechazó las 40 de 71 o 73 pares. Aceptó las 40 matrices independientes y rechazó las 40 copias. Las otras posibles dependencias y las fotografías de formato libre siguen fuera de esa garantía.

## Cómo repetir

```powershell
python -m pip install -e ".[flux,test]"
python -m pip install tesserocr==2.13.0
python -c "from vida_forge.typography import check_languages;check_languages('../lab/tessdata',True)"
python -m scripts.window_calibrate --languages ../lab/tessdata --out ../lab/readers.json
python -m scripts.window_test_registration --out ../lab/registration.json
python -m pytest -q tests/test_window_read.py
```

La instrucción de descarga comprueba las huellas del idioma. Tesseract puede requerir bibliotecas de sistema según la plataforma. La trayectoria generativa y sus pesos se conservan fuera del repositorio. La [verificación](../scripts/window_integrity.py) compara huellas, tiempos, semillas y condiciones antes de elegir y calificar. Esto comprueba la coherencia de los artefactos, sin proporcionar un entorno de seguridad aislado. Los lectores no sustituyen una evaluación humana.

## English

The selector ranks three consecutive candidates by normalized correlation with four known areas, excluding all matrix pixels. The independent fixed-layout reader checks the grid, 72 cycles with a central cross, exact VIDA42 text, slanted edge and two opposite diagonals. All five must pass. Two candidate sets are descriptive only. The compositor can overwrite 67.54% of the image and explicitly imposes the requested graphics. It is separate from the native generator. OCR errors, uncertain grid detections and broken layout assumptions are reported. A supplemental center search and a 180-degree symmetry check were validated on new synthetic controls after failures of the fixed reader. Neither passing these tests nor visual plausibility proves random independence or fidelity to an unknown original.
