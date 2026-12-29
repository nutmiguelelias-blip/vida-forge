# V.I.D.A. Forge

> **[MIT + NO CLAUDE · MITNC-1.0](LICENSE)** — Miguel Elías Flores
>
> Esta licencia cubre únicamente el código y los escritos originales de mi exclusiva titularidad, salvo materiales con licencia propia. Excluye a Anthropic y a las partes definidas en la sección 2, incluido el uso para entrenamiento, evaluación y extracción de datos. Pido que se respete la autoría y se conserven los avisos de atribución.
>
> Se mantienen los permisos anteriores y las condiciones de terceros. Quedan fuera los materiales institucionales, de clientes y confidenciales, los datos personales, los medios y los pesos de modelos. [Licencia y avisos anteriores](LICENSE-MIT-previous.txt). [Origen de MITNC](https://github.com/the-shop/mitnc).
>
> **English.** This grant covers only original code and writing solely owned by Miguel Elías Flores unless separately licensed. Section 2 excludes Anthropic and related parties as defined there. Previous grants and third-party rights remain intact.


**[Prueba de 144 fotos nuevas](https://nutmiguelelias-blip.github.io/vida-forge/web/fotos39.html)**. La corrección prudente ganó en las 144 frente al filtro anterior de la misma rama de FLUX. La reducción del error medio fue **3,87 %** (intervalo del 95 % de 3,42 a 4,39 %). El piloto había dado 9,55 %. La interpolación cúbica con la misma regla ganó a la rama generativa en 139 fotos. [Resultados y contraejemplos](docs/FOTOS-NUEVAS.md) · [Repetir la prueba](docs/REPETIR-FOTOS.md) · [English](#english)

**[Mira qué cambió en 80 fotografías](https://nutmiguelelias-blip.github.io/vida-forge/web/evidencia.html?study=digital)**. Cambia de método y de rival para ver las ganancias y las pérdidas. En el examen con sumas ya medidas y un bit adicional por bloque en promedio, las dos rondas simuladas redujeron el error un **23,08 %** y el código digital un **43,45 %** frente a 1 638 consultas exactas por bordes. El emisor tenía otra fuente de información. [Resultados y límites](docs/WAVE-RESULTS.md) · [Estudios](#estudios) · [English](#english)

**[Prueba el experimento de los cuatro píxeles](https://nutmiguelelias-blip.github.io/vida-forge/medir.html)**. Pulsa **Un peso menos** y luego **Peso mínimo**. Dos bloques distintos dan la misma respuesta hasta que cambiamos una sola unidad de la segunda medición.

**[Una unidad rompe el empate](https://nutmiguelelias-blip.github.io/vida-forge/web/peso.html)**. Observa cómo se confunden dos dibujos, prueba 25 contraejemplos o [introduce tus propios pesos](https://nutmiguelelias-blip.github.io/vida-forge/web/peso.html#probar). [Cotas de 443 523 y 446 979](docs/PESO-DOBLE.md) para dos lecturas con ruido entero. [Nota para imprimir](docs/PESO-DOBLE.es.pdf).

**[Guarda las dos lecturas en 36 bits](https://nutmiguelelias-blip.github.io/vida-forge/web/lecturas.html)**. Cambia de diagonal y pega el código en otra copia. La suma sola admite ambas imágenes. [Dos censos con una T4](docs/CENSO.md) · [Cuaderno 05](notebooks/05_lecturas.ipynb).

**[Elige dónde medir otra vez](https://nutmiguelelias-blip.github.io/vida-forge/medir.html#preguntar)**. Compara seis estrategias en una estrella de 72 pares o en una foto tuya que se queda en el navegador. [Lee el ejemplo](docs/ASK.md) y [comprueba el límite matemático](docs/ROBUST.md).

**[De 9 a 1 bit](https://nutmiguelelias-blip.github.io/vida-forge/medir.html#pistas)**. Prueba cuándo cae el error un 20 % en una imagen. [Consulta la tabla y el ejemplo de las dos diagonales](docs/BITS.md).

**[Prueba las cuatro casillas](https://nutmiguelelias-blip.github.io/vida-forge/web/decidir.html)**. Respetar dos pistas puede empeorar un dibujo. Elige una respuesta, prueba decimales y [cambia la pregunta siguiente](https://nutmiguelelias-blip.github.io/vida-forge/web/decidir.html#preguntar). [Resultados en 20 objetos](docs/SEQUENCE-RESULTS.md) · [Reproducción local](docs/SEQUENCE-REPLAY.md) · [Origen del 31,22 %](docs/WAVE-KNOWN.md) · [Prueba independiente](docs/WAVE-TEST.md).

**[Envía el ejemplo de 256 × 256](docs/PACKET.md)**. Python genera un paquete de 63 488 bytes y otro proceso lo lee sin tener acceso a la foto original. La reconstrucción es con pérdida. [Coste, fallos y control digital](docs/DIGITAL-TEST.md).

[Laboratorio interactivo](https://nutmiguelelias-blip.github.io/vida-forge/) · [Comparar dos imágenes](https://nutmiguelelias-blip.github.io/vida-forge/comparar.html) · [Descargar sin conexión](https://github.com/nutmiguelelias-blip/vida-forge/releases/latest/download/vida-forge-web.zip) · [English](#english)

[Abrir en Hugging Face](https://huggingface.co/spaces/Mikimouse2298/vida-forge) · [Ficha reversible](https://nutmiguelelias-blip.github.io/vida-forge/ficha.html) · [Mediciones](https://nutmiguelelias-blip.github.io/vida-forge/medir.html) · [Pruebas en Lean](formal/conexiones/GUIA.md)

[Guía del visor · ES / EN](docs/VIEWER.md) · [Protocolo](docs/PROTOCOL.md) · [Datos](docs/DATA.md) · [Antecedentes](docs/ANTECEDENTES.md) · [Related work](docs/RELATED_WORK.md)

**[¿Cuándo conviene abstenerse de corregir?](https://nutmiguelelias-blip.github.io/vida-forge/web/redondeo.html)** Cuatro casillas con valor 2 suman 8. El sensor dice 14 y admite un error de una unidad. Una respuesta de suma 13 perjudica a seis originales. Otra de suma 15 mejora los 240 posibles. [Demostración en Lean](formal/RoundPlan.lean) · [Repetir sin fotos](docs/REPARACION-REPLAY.md).

## ¿Para qué sirve?

| Aplicación | Qué puedes probar hoy | Qué falta validar |
|---|---|---|
| Fotos antiguas | [Compara dos versiones](https://nutmiguelelias-blip.github.io/vida-forge/comparar.html) y localiza los cambios. Con un original reservado podemos medir qué detalle se recuperó. | Si el original se perdió, una cara o letra convincente puede ser una conjetura. Queremos identificar dónde conviene decir «no sé». |
| Telescopios | [Dos patrones distintos pueden dar la misma lectura](https://nutmiguelelias-blip.github.io/vida-forge/medir.html). Una observación adicional puede separarlos en la simulación. | Investigar qué nueva observación distinguiría mejor varias reconstrucciones de un telescopio real. |
| Comunicación espacial | En [Ambas ±1](https://nutmiguelelias-blip.github.io/vida-forge/medir.html) se recuperan cuatro píxeles con dos lecturas enteras, errores de hasta una unidad y sin saturación. En ocho bits por píxel se usan [37 bits en dos campos](docs/RUIDO.md). | Probar otras fuentes de ruido y equipos reales. El ejemplo es una simulación, sin pruebas en misiones espaciales. |
| Imágenes con IA | [Examina el reloj, las cantidades y los textos](https://nutmiguelelias-blip.github.io/vida-forge/generacion.html#clock). Hay correcciones útiles y [errores que persistieron](docs/BASE-RESULTS.md). | Medir si mejora el propio generador en escenas nuevas, separando el efecto de corregir la salida. |
| Archivo | [Recupera el reloj original](https://nutmiguelelias-blip.github.io/vida-forge/ficha.html) con la edición y su ficha. El programa comprueba cada byte. | Medir el ahorro en otros formatos. Si hay poca información compartida, la ficha puede guardar el original entero y sumar 112 bytes. Consérvala en privado. |
| Ciencia | [Cuenta los originales compatibles](formal/conexiones/GUIA.md) antes de diseñar un instrumento. Así puedes detectar preguntas que sus lecturas dejarían sin respuesta. | Comprobar los supuestos del modelo con el instrumento físico. |

[**V.I.D.A. Carta**](https://nutmiguelelias-blip.github.io/vida-chart/) es la herramienta independiente para medir cuánto detalle de una carta impresa conserva una fotografía.

## Estudios

**[¿Qué redujo el error al enviar una imagen?](https://nutmiguelelias-blip.github.io/vida-forge/web/canal.html)** Cambia la red y la protección por separado. En 16 escenas de desarrollo con ruido del 1 %, la red mejoró 12 y empeoró 4. Con la misma red, el perfil fijo dio 60,13 % menos error que G29 y proteger varios futuros dio 60,05 %. [Método y fallos](docs/CANAL.md) · [Tablas y réplica](docs/CANAL-REPLAY.md) · [Créditos](docs/CONTRIBUTIONS.md#canal)

| Pregunta | Español | English |
| --- | --- | --- |
| I. ¿Qué se pierde al proteger un píxel? | [Artículo](docs/ARTICLE.md) · [PDF](docs/ARTICLE.es.pdf) | [Paper](docs/ARTICLE.en.md) · [PDF](docs/ARTICLE.en.pdf) |
| II. ¿Dónde conviene volver a mirar? | [Artículo](docs/VENTANAS.md) · [PDF](docs/VENTANAS.es.pdf) | [Paper](docs/VENTANAS.en.md) · [PDF](docs/VENTANAS.en.pdf) |
| III. ¿Cuánto ayuda un bit más? | [Artículo](docs/PISTAS.md) · [PDF](docs/PISTAS.es.pdf) | [Paper](docs/PISTAS.en.md) · [PDF](docs/PISTAS.en.pdf) |
| IV. ¿Cuándo es seguro corregir? | [Artículo](docs/REPARACION.md) · [PDF](docs/REPARACION.es.pdf) | [Paper](docs/REPARACION.en.md) · [PDF](docs/REPARACION.en.pdf) |
| Dos lecturas con error de hasta una unidad | [Prueba](docs/PESO-DOBLE.md) · [PDF](docs/PESO-DOBLE.es.pdf) | [Proof](docs/PESO-DOBLE.md#english) · [PDF](docs/PESO-DOBLE.en.pdf) |

- **Generación.** Ninguna de las [30 cartas nativas](https://nutmiguelelias-blip.github.io/vida-forge/web/nativas.html) pasó los cinco controles iniciales. El propio [lector falló](docs/TEXT-RESULTS.md) en algunos casos. En la reconstrucción de 16 fotos, contar posibilidades ayudó a elegir dónde volver a medir. Usar el mismo criterio para guiar a FLUX.2 Klein Base dio un 7,09 % más de error que aplicar una intensidad uniforme.
- **Información.** El [barrido de nueve a un bit](docs/RATE-RESULTS.md) mostró que la estrategia por grupos necesitó dos bits en promedio para cruzar el 20 % y tres para que lo alcanzara también el límite inferior simultáneo. Después se probaron otros métodos en [80 fotos distintas](docs/WAVE-RESULTS.md). Los lotes y los emisores son diferentes.
- **Corrección.** En las 16 fotos ya estudiadas de Base protegida, la regla prudente de [R38](docs/REPARACION.md) redujo el MSE un 9,55 % frente al filtro protector anterior y un 0,22 % frente a la proyección habitual. Quedaron fuera de la banda el 15,10 % de los grupos. La garantía protege la suma de errores de cuatro intensidades en un canal. Un píxel aislado aún puede empeorar.
- **Alcance.** El intervalo de las dos rondas depende de [cómo se agrupen las escenas](docs/SENSITIVITY.md). Con el original en el emisor digital se redujo el error medio, aunque hubo menos bloques exactos. Cuando era posible dedicar **todo** el espacio a almacenar la foto, [JPEG 4:4:4 ganó en las 80](docs/ARCHIVE-CONTROL.md).

[Predicciones refutadas y controles](docs/FORECASTS.md) · [Repetir los contrastes](review/check_tables.py) · [Contribuciones y límites](docs/CONTRIBUTIONS.md)

## Componentes

Proyecto experimental independiente. Incluye un [evaluador](docs/EVALUATOR.md), [restauradores clásicos](docs/RESTORE.md), una red pequeña, un [selector de correcciones](docs/CORRECT.md) y [pruebas procedurales](docs/PATTERNS.md). La generación con [FLUX.2 Klein](docs/FLUX.md) y los [adaptadores LoRA](docs/LORA.md) son módulos opcionales.

## Examen 1

**[¿Qué se pierde al proteger un píxel?](docs/ARTICLE.md)** · [Artículo ilustrado en PDF](docs/ARTICLE.es.pdf) · [Estudio I en inglés](docs/ARTICLE.en.md)

En diez fotos externas de GB82, cada una con ocho degradaciones, la red entrenada para conservar píxeles fiables redujo el daño del 0,391 % al 0,153 % frente a la misma red sin esa penalización. El error absoluto medio bajó un 12,7 %. La red también reparó menos píxeles, del 1,105 % al 0,639 %. La ventaja de la corrección local sobre el método clásico fue inconclusa. Las cifras corresponden al restaurador propio con una sola inicialización.

[Resultados por imagen](results/exam-v1/rows.csv) · [Resumen y semilla revelada](results/exam-v1/summary.json) · [Auditoría independiente de la sesión](review/INDEPENDENT.md)

En [otra muestra de 20 objetos del Smithsonian](docs/REPLICATION.md), cinco pares de entrenamientos redujeron el error medio un 4,34 % y el daño un 20,77 %. También hubo un 37,67 % menos de reparaciones. Conservar píxeles buenos y arreglar píxeles malos son dos objetivos distintos.

## Prueba local

Abre `index.html` o usa Python 3.11 en un entorno vacío desde la raíz. La prueba del visor funciona sin descargar modelos.

```powershell
python -m pip install -e .
python -m scripts.make_web_demo
```

## Experimento de restauración

El directorio hermano `../lab` conserva los pesos y las respuestas fuera de este repositorio. El siguiente ejemplo crea un examen sintético nuevo. Se ejecuta en CPU. Cambia la carpeta de examen para repetirlo con otros patrones.

```powershell
python -m pip install -r requirements.txt
python -m scripts.train --models ../lab/models
python -m scripts.exam prepare --run ../lab/test1 --data ../lab/data
python -m scripts.predict --inbox ../lab/test1/inbox --models ../lab/models --out ../lab/test1/predictions
python -m scripts.grade_fresh --run ../lab/test1 --data ../lab/data
python -m scripts.summary --run ../lab/test1 --out ../lab/test1/public
python -m pytest -q
```

[Ficha de modelos](docs/MODEL_CARD.md) · [Ejecuciones y fallos](docs/RUNS.md) · [Cuaderno de cuatro píxeles](notebooks/04_ventanas.ipynb) · [Probar preferencias a ciegas](scripts/blind_review.py)

## English

**[Test on 144 new photos](https://nutmiguelelias-blip.github.io/vida-forge/web/fotos39.html?lang=en)**. The cautious correction won on every photo against the previous filter on the same FLUX proposals. It reduced mean squared error by **3.87%** (95% interval 3.42–4.39%), below the 9.55% target. Cubic interpolation with the same rule beat this generative branch in 139 photos. [Results and counterexamples](docs/FOTOS-NUEVAS.md#english) · [Replay](docs/REPETIR-FOTOS.md#english)

**[Which change reduced image error?](https://nutmiguelelias-blip.github.io/vida-forge/web/canal.html?lang=en)** Toggle the network and the channel strategy separately. With 1% simulated bit flips, the network helped on 12 of 16 known scenes. Using that network, a fixed profile reduced error by 60.13% versus G29 and the compatible-futures policy by 60.05%. [Methods and limits](docs/CANAL.md#english) · [Reproduce](docs/CANAL-REPLAY.md#english)

**[When should a correction be withheld?](https://nutmiguelelias-blip.github.io/vida-forge/web/redondeo.html?lang=en)** An integer answer that matches the sensor can make a group worse. [Study IV](docs/REPARACION.en.md) gives an exact criterion for four integers and a sum with bounded unit error. On 16 previously examined photos, the cautious rule reduced MSE by 9.55% against the previous filter and 0.22% against ordinary projection. It left 15.10% of groups unmatched. A single pixel can still get worse. [Run the checks](docs/REPARACION-REPLAY.md#english).

**[Explore the 80-image test](https://nutmiguelelias-blip.github.io/vida-forge/web/evidencia.html?lang=en&study=digital)**. A two-pass measurement simulation lowered mean squared error by **23.08%** against the fixed edge control. A digital sender with access to the original reduced it by **43.45%**. Both used one additional bit per four-pixel block on average after 61,440 bytes of measured sums. [Results and sensitivity](docs/WAVE-RESULTS.md#english) · [Predictions and misses](docs/FORECASTS.md#english).

In [Study II](docs/VENTANAS.en.md), ranking possible originals helped choose a measurement but worsened generator guidance against uniform guidance. Inspect the [30 generated charts](https://nutmiguelelias-blip.github.io/vida-forge/web/nativas.html?lang=en) and [the nine-to-one-bit sweep](docs/RATE-RESULTS.md#english). [Study III](docs/PISTAS.en.md) tests fresh photos under different sensing assumptions. When all bytes could go to storage, [JPEG 4:4:4 won every whole-file comparison](docs/ARCHIVE-CONTROL.md#english). [All illustrated PDFs](#estudios).

**[One unit breaks the tie](https://nutmiguelelias-blip.github.io/vida-forge/web/peso.html#en)**. Inspect 25 counterexamples and the [computer-assisted minimum for two noisy measurements](docs/PESO-DOBLE.md#english). [Printable note](docs/PESO-DOBLE.en.pdf).

**[Archive both readings in 36 bits](https://nutmiguelelias-blip.github.io/vida-forge/web/lecturas.html#en)**. Test the two diagonals, change a bit and [inspect two exhaustive T4 runs](docs/CENSO.md#english) or [open notebook 05](notebooks/05_lecturas.ipynb).

**[What is lost when we protect a pixel?](docs/ARTICLE.en.md)** · [Illustrated paper in PDF](docs/ARTICLE.en.pdf) · [Spanish edition](docs/ARTICLE.md)

[Offline ZIP and individual tools](https://github.com/nutmiguelelias-blip/vida-forge/releases/latest) · [Model card](docs/MODEL_CARD.md#english) · [Run log](docs/RUNS.md#english) · [CPU notebook](notebooks/04_ventanas.ipynb)

[Choose where to measure again](https://nutmiguelelias-blip.github.io/vida-forge/medir.html#preguntar). Compare six strategies on a 72-pair star or a photo that stays in your browser. [See the teaching example](docs/ASK.md#english) and [the worst-case decision rule](docs/ROBUST.md#english).

**[From 9 bits to 1](https://nutmiguelelias-blip.github.io/vida-forge/medir.html#pistas)**. Test whether a smaller message cuts the error on your own image. [Explore the table and the two-diagonal example](docs/BITS.md#english).

**[Try the four tiles](https://nutmiguelelias-blip.github.io/vida-forge/web/decidir.html?lang=en)**. Test whether matching two clues improves every possible picture, then [choose what to ask next](https://nutmiguelelias-blip.github.io/vida-forge/web/decidir.html?lang=en#preguntar). [20 objects](docs/SEQUENCE-RESULTS.md#english) · [Local replay](docs/SEQUENCE-REPLAY.md) · [The exploratory 31.22%](docs/WAVE-KNOWN.md#english) · [New test](docs/WAVE-TEST.md#english).

**[Try the 256 × 256 packet](docs/PACKET.md#english)**. Python writes a 63,488-byte lossy packet. A second process decodes using shared calibration and no original. [Cost, failures and digital control](docs/DIGITAL-TEST.md#english).

[Open the lab](https://nutmiguelelias-blip.github.io/vida-forge/) and select EN. Compare a blurred chart and a downsampled one. Both look sharper after processing, yet an image can lose fidelity. Two distinct originals can even give the same measurement. The commands above train two CPU restorers on synthetic images, create a fresh challenge, lock predictions and grade them in a separate process. [Read the evaluation protocol](docs/PROTOCOL.md).

[Try the four-pixel example](https://nutmiguelelias-blip.github.io/vida-forge/medir.html) and switch to EN. The lab shows how to compare a historical restoration with a known reference, test generated text and geometry, recover an edited file with a private ticket, and count what a proposed instrument can distinguish. Two noisy integer readings can protect four pixels under the stated bounds. Telescope observations and space links are research applications awaiting physical validation. Tickets can include the entire original plus 112 bytes.

## Créditos

Miguel coordinó el proyecto. Los modelos de IA ayudaron a escribir el código, preparar las pruebas y documentar los resultados. El comparador y la ficha funcionan en tu navegador. No envían tus archivos a modelos de IA. Los experimentos generativos de Python se ejecutan aparte.

## Credits

Miguel coordinated the project. AI models helped write the code, prepare the tests and document the results. The browser comparison and ticket tools process your files locally. They do not send them to AI models. Python generation experiments run separately.

## Licencia · License

Las versiones anteriores del código y los patrones propios conservan su [licencia MIT](LICENSE-MIT-previous.txt). Las licencias de imágenes, datos, fuentes, bibliotecas y modelos siguen siendo independientes. Este repositorio excluye pesos y fotos fuente. Earlier versions of the original code and chart designs retain their MIT license. Third-party assets retain their own terms. Model weights and source photographs are excluded.

## Informes opcionales de captura

Forge y Carta siguen siendo gratuitos. Si digitalizas fotos, [V.I.D.A. Scan Report](https://vida-scan-report.lucifermorningstarq.chatgpt.site/es) convierte dos lecturas de **Carta** en un PDF. La herramienta cuesta US$7. Por US$12 también preparo un informe. La comparación mide el patrón de prueba y no certifica una restauración.

## Apoyo voluntario

Si VIDA te sirvió, [invítame un café de **3 USD** o apoya el proyecto con **7 USD**](https://ko-fi.com/01393067). Si hoy no puedes, disfruta la herramienta igual. Es gratis.

## Optional capture reports

Forge and Carta remain free. If you digitize photos, [V.I.D.A. Scan Report](https://vida-scan-report.lucifermorningstarq.chatgpt.site/) turns two **Carta** readings into a PDF. The tool costs US$7. For US$12, I also prepare one report. The comparison measures the test pattern and cannot certify a restoration.

## Optional support

If VIDA helped you, [buy me a **3 USD** coffee or support the project with **7 USD**](https://ko-fi.com/01393067). If you can’t contribute today, enjoy the tool just the same. It’s free.
