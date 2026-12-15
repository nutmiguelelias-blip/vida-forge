# El lector también se equivocó

[Ver la semilla 212845 con las zonas marcadas](https://nutmiguelelias-blip.github.io/vida-forge/web/nativas.html?model=fast&seed=212845&show=1) · [30 salidas nativas](figures/windows/contacto.pdf) · [Dos láminas de comparación](figures/windows/texto.pdf) · [English](#english)

**Ninguna de las treinta imágenes nativas pasó simultáneamente los cinco controles.** En las 24 salidas de Klein, el lector fijo reconoció exactamente VIDA42 solo 7 veces. Al localizar antes el renglón lo leyó las 24 veces. Este segundo análisis se diseñó después de ver los resultados. Conservamos la calificación original.

## Dos errores en una imagen

![El cuadro azul señala la región de lectura programada. El marco verde sigue el renglón. En rojo se muestran píxeles oscuros exteriores tras la corrección.](figures/windows/lector.png)

Klein rápido, semilla 212845. A la izquierda el lector leyó V porque apuntaba al rectángulo azul. La palabra está más abajo. El localizador posterior la reconoce en verde. El dibujo de la derecha del todo representa las diferencias absolutas, en amarillo cuando el cambio fue grande. En la versión central el código impuso las formas de la plantilla. **Quedó un 2 visible fuera del borde negro** y sigue habiendo restos de la cuadrícula anterior. Aun así el lector fijo devolvió cinco de cinco. El rojo señala tinta externa en la interfaz. No forma parte de los archivos evaluados.

[Archivo nativo](figures/windows/212845-fast.png) · [Redibujo sin las marcas](figures/windows/212845-fast-overlay.png)

## Prueba original G28

Se usó la [misma descripción](../data/window-generation.json) a 256 × 256 con seis semillas por variante. La comparación emparejada de Base comparte ruido inicial, 50 pasos y guía 4. Los dos adaptadores cambian la última proyección. Klein rápido usa cuatro pasos con guía 1. Tiny-SD es un control adicional con otro modelo de texto, otra representación y [adaptación de la longitud](THIRD-MODEL.md). Una misma semilla numérica entre arquitecturas no implica la misma muestra latente ni el mismo coste.

| Variante | Retícula aceptada | Patrón repetido | Estrella y cruz | Palabra exacta | Borde | Dos diagonales | Cinco a la vez |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Base sin adaptar | 0 | 6 | 0 | 2 | 0 | 0 | 0 |
| Base simple | 0 | 6 | 0 | 2 | 0 | 0 | 0 |
| Base protegida | 0 | 6 | 0 | 2 | 0 | 0 | 0 |
| Klein rápido | 0 | 6 | 0 | 1 | 0 | 0 | 0 |
| Tiny-SD | 0 | 3 | 0 | 0 | 0 | 0 | 0 |

Cada fila resume seis ejemplos del mismo encargo. La columna de repetición señala un defecto. Tres retículas de Tiny-SD quedaron sin resolver. El lector encontró 27 repeticiones en total, entre ellas seis de seis en Base sin adaptar. Ninguna lectura, incluida la de búsqueda local registrada, confirmó la estrella de 72 pares. Esto no establece la ausencia global de una cruz o de texto. Se exigió una estructura imprevisible, no adivinar una matriz secreta que nunca se dio al generador.

### Qué ocurrió al escoger y después redibujar

En cada variante se formaron dos ternas independientes de candidatas. Se seleccionó una de cada tres por correlación con las cuatro regiones conocidas, excluida toda la matriz. La [selección se cerró antes de calificar](../results/windows/text/selection.json). De diez requisitos individuales posibles en las dos imágenes elegidas por variante, cada rama de Klein pasó de cero con las dos primeras de las ternas a uno tras elegir. En Tiny-SD siguió en cero. El acierto fue siempre la palabra, nunca el conjunto completo. Dos ternas por variante solo permiten una descripción de este ensayo.

El redibujo cambió de media el 64,52 % de los píxeles, entre 59,47 y 67,48 %. Se permitían 44 260 de los 65 536 píxeles, el 67,54 %. No cambió nada fuera de los cinco rectángulos. Se creó una retícula nueva por semilla. Las 30 salidas pasaron tras imponer el patrón por código. Esto prueba la capacidad de colocar elementos conocidos, sin demostrar que el generador aprendiera ni que se recuperara una clave.

Las seis trayectorias compartidas de Base sumaron 19 391,51 s en los 300 pasos registrados. Los temporizadores de generación de Klein rápido sumaron 428,29 s y los de Tiny-SD 47,29 s. La primera cifra cubre tres variantes juntas. Los temporizadores de modelos distintos no abarcan las mismas operaciones. Una actualización interrumpió la cuarta semilla de Base en el paso 38. Se reanudó desde el estado validado y se conservan los 50 pasos por semilla. El tiempo de reinicio no está incluido en esa suma.

[Resultados completos](../results/windows/text/text-report.json) · [Comprobación separada](../results/windows/text/review.json) · [Criterios de lectura](WINDOW-READERS.md)

## T36 · Control posterior de los fallos del lector

Las [predicciones suplementarias](../results/windows/text/diagnostic-prediction.md) se fijaron con conocimiento explícito de las imágenes anteriores. No son una validación con otro encargo de generación. [El programa](../scripts/reader_audit.py) elige una sola agrupación de componentes por geometría y pasa ese recorte al mismo motor de reconocimiento, sin buscar entre varias transcripciones con la clave correcta. El segundo localizador busca cuatro brazos oscuros y cuatro huecos claros. Este criterio por sí solo no cuenta radios, interpreta letras ni identifica objetos.

- Texto de Klein en el recorte fijo y localizado, 7 de 24 y 24 de 24 respectivamente. Posibles cruces, 0 de 24 y 24 de 24. Son las mismas seis semillas y un único texto compartido entre variantes.
- Lecturas de Tiny-SD, cero palabras exactas por ambas vías. El localizador señaló una posible cruz en la semilla 481109, una intersección de trazos que no demuestra cumplimiento.
- Tinta exterior, los 30 redibujos conservan un componente conectado de al menos 16 píxeles con media de canales menor que 64 fuera de las zonas editadas. El más pequeño de los máximos ocupó 42 píxeles. Una mancha también puede proceder de un elemento legítimo. El indicador invita a mirar.
- En 24 cartas adicionales, al desplazar la palabra, el recorte fijo la leyó siete veces y el localizado las 24. Ninguno de los 24 textos negativos se leyó como VIDA42 por la vía localizada. Se localizaron las 24 cruces a menos de cuatro píxeles de su centro, sin positivos en las 24 cartas sin cruz.
- Las 24 cartas limpias y las 24 con una barra negra exterior pasaron los cinco controles originales. La alerta de tinta señaló las 24 con barra y dejó pasar las 24 limpias. Este control requiere un fondo esperado blanco.

[Tabla y coordenadas del diagnóstico](../results/windows/text/diagnostic.json). Para refutar una conclusión de generalidad haría falta una prueba prospectiva con otras palabras desconocidas para el selector, fondos, tamaños, tipografías y posiciones. El [formulario privado de comparación](../scripts/text_preferences.py) prepara seis pares aleatorizados, sin respuestas humanas incorporadas.

## Repetir

Después de ejecutar la [generación y selección cerrada](WINDOW-REPLAY.md), en la raíz del proyecto y con las carpetas de laboratorio fuera de Git

```powershell
python -m review.text_checks --source ../lab/window-gen --report ../lab/window-letters --out ../lab/window-letters/review.json
python -m scripts.reader_audit --source ../lab/window-gen --report ../lab/window-letters --languages ../lab/tessdata --out ../lab/window-letters/diagnostic.json
python -m scripts.text_gallery --source ../lab/window-gen --report ../lab/window-letters --out ../lab/galeria.html
```

La galería se genera sin publicar pesos. Crédito de los modelos a Black Forest Labs por [Klein rápido](https://huggingface.co/black-forest-labs/FLUX.2-klein-4B) y [Klein Base](https://huggingface.co/black-forest-labs/FLUX.2-klein-base-4B), y a Segmind por [Tiny-SD](https://huggingface.co/segmind/tiny-sd). Se aplican las condiciones correspondientes, incluidas las [restricciones de uso de Open RAIL-M](https://huggingface.co/spaces/CompVis/stable-diffusion-license/raw/main/license.txt). El texto y los patrones son del ensayo. La herramienta de lectura, los adaptadores y la composición se desarrollaron en Forge. No se atribuye respaldo de los creadores de los modelos.

## English

[Open the annotated comparison](https://nutmiguelelias-blip.github.io/vida-forge/web/nativas.html?model=fast&seed=212845&show=1&lang=en). None of thirty native outputs passed all five fixed-location tests. The matrix reader reported repetition for all 24 Klein outputs and three Tiny-SD outputs. The other three were unresolved. A retrospective line locator read VIDA42 in all 24 Klein outputs, versus seven under the original fixed crop. Locating a possible plus sign did not verify a 72-pair star. The supplement retains the original grades.

A scripted overlay passed all five checks in 30/30 cases while replacing an average of 64.52% of all pixels. Every result retained at least one large dark component outside the edited regions. On 24 additional controls, a black bar outside the regions went undetected by the original five checks every time. The separate alert detected all 24 bars. This was a diagnostic on a known layout and a single prompt. No human votes or evidence of learning from the overlay are claimed.
