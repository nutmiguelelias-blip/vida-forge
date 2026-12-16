# Autoría y verificación en Forge

Miguel coordinó el proyecto como aficionado. Propuso los retos, eligió las preguntas y autorizó compartir los resultados y el código propio. Los modelos de IA ayudaron a escribir el código, preparar las pruebas, revisar los cálculos y documentar los resultados. La coordinación técnica, las ejecuciones locales y la comparación entre rutas se hicieron con Codex. Las revisiones entre programas o agentes del mismo proyecto no sustituyen la réplica por un equipo externo.

## Quién hizo qué

La actividad de Forge registra **30 agentes auxiliares distintos de GPT-6.3 Astra** con inicio y cierre de asignación. El primer reparto incluyó diez. El presupuesto posterior amplió el trabajo a treinta en total. Hubo como máximo tres auxiliares a la vez junto al coordinador técnico. Reutilizar un agente para otro control no lo suma de nuevo. Diecinueve usaron esfuerzo de razonamiento bajo y once medio. No se certifica un nivel de servicio acelerado.

| Asignaciones | Trabajo concretado | Ejemplo que puedes revisar |
| --- | --- | --- |
| 01 a 03 | Antecedentes, procedencia y separación de imágenes, cartas con respuestas reservadas | [Datos](DATA.md) y [patrones](PATTERNS.md) |
| 04 a 07 | Evaluación con y sin referencia, métodos clásicos, ejecución de FLUX y criterios de corrección local | [Evaluador](EVALUATOR.md), [restauración](RESTORE.md), [modelos](FLUX.md) y [corrección](CORRECT.md) |
| 08 a 10 | Adaptación pequeña, comparador y revisión separada del primer ensayo | [LoRA](LORA.md), [visor](VIEWER.md) y [auditoría](../review/INDEPENDENT.md) |
| 11 a 15 | Uso sin conexión, revisión de la guía, cuaderno, integridad de entradas y ficha técnica | [Cuaderno CPU](../notebooks/04_ventanas.ipynb), [comprobador](../scripts/window_integrity.py) y [ficha](MODEL_CARD.md) |
| 16 a 20 | Cotas de error, preparación de evaluación humana, selección formal de consultas, simulación y antecedentes | [Decisiones](ROBUST.md), [Lean](../formal/AskLargest.lean) y [simulador](ASK.md) |
| 21 a 26 | Costes, verificación de regiones, prueba del límite de daño y de su construcción, reproducción y comparación visual | [Regiones](REGIONES.md), [certificado](../formal/CertifiedChange.lean), [construcción](../formal/CutWitness.lean) y [reproducción](WINDOW-REPLAY.md) |
| 27 y 28 | Canal pequeño, combinaciones protegidas y revisión de la incertidumbre al elegir entre presupuestos | [Nueve bits](SMALL-CHANNEL.md), [máscaras](../formal/Mask16.lean) y [segunda cuenta](../review/ratecheck.py) |
| 29 y 30 | Juego de seis estados con movimiento y simulador de detecciones | [Preguntas](SIX-STATES.md) y [conteos](PHASE-COUNTS.md) |

El resto de la integración, los controles de mensajes, la comparación digital y las comprobaciones cruzadas se revisan en los programas y tablas correspondientes. Parte de las ideas y de los ejemplos de comprobación llegaron por una segunda línea de trabajo coordinada por Miguel. [La reproducción del 31,22 %](WAVE-KNOWN.md) lo señala explícitamente. El código recibió también aportes de otra línea de formalización en Lean. Los [archivos de conexión](../formal/conexiones/README.md) conservan su propia auditoría.

## Cómo leer los créditos de modelos y datos

- Black Forest Labs desarrolló FLUX.2 Klein y Hugging Face mantiene Diffusers. Los modelos de generación y edición sí producen candidatos cuando se pide expresamente una ejecución. El [registro de ejecuciones](RUNS.md) y las [versiones](FLUX.md) separan los pasos del modelo de los arreglos hechos con geometría y máscaras.
- El control de [Segmind Tiny-SD](THIRD-MODEL.md) usa una arquitectura diferente. Sus condiciones de uso y atribución no se confunden con las del código de Forge.
- Las pruebas fotográficas citan cada colección, el autor cuando está disponible, el archivo y las condiciones de uso. Los [datos de desarrollo](DATA.md), los [objetos del Smithsonian](../data/sequence-sources.json) y las [imágenes de Wikimedia Commons](../data/wave-commons.json) conservan sus licencias. Las personas e instituciones citadas no avalan por ello los resultados.
- La [licencia MIT](../LICENSE) corresponde al código y a los patrones propios. No otorga derechos nuevos sobre material de terceros. Las herramientas del navegador procesan archivos locales. Que se usara IA al programarlas no significa que envíen las fotos a un modelo.

## Fotos nuevas

Miguel propuso intentar refutar la reducción del error en fotografías que no se hubieran usado en el proyecto. El [contraste de 144 escenas](FOTOS-NUEVAS.md) emplea las mismas propuestas protegidas de FLUX por imagen para los dos filtros principales. Se utilizaron archivos públicos de Wikimedia Commons e iNaturalist. Cada autor y licencia figuran en el [catálogo de procedencia](../results/fresh39/sources.json). No distribuimos los originales ni los ajustes entrenados.

Codex implementó las comprobaciones locales del protocolo Fé y los controles numéricos. Un agente de Cursor con Grok 4.7 ayudó a preparar un lector estadístico a partir de una descripción del formato, sin acceso a fotos ni resultados. La comprobación, el recuento con fracciones y la nueva medición por píxel se ejecutaron en el equipo local. [Repetir los cálculos](REPETIR-FOTOS.md). Los controles distinguen la trazabilidad del procedimiento de una reproducción por un grupo ajeno.

## Canal

Miguel coordinó los retos sobre cuánto preguntar, qué proteger y cuándo enviar un aviso. En [los pilotos sobre 16 escenas](CANAL.md), Codex implementó y ejecutó los cálculos en CPU, volvió a calcular pérdidas desde tablas por escena y comprobó por separado el protocolo temporal. Las contribuciones de texto de modelos adicionales corresponden a tareas concretas.

- Claude Sonnet y Opus 5.5 ayudaron a plantear la protección desigual, los controles del reparto y las comparaciones bajo ruido. Opus propuso contemplar el coste relativo a la mejor decisión por estado y Sonnet ayudó a precisar controles y cambios de canal.
- En Google Antigravity, Gemini 4 Neon formuló hipótesis con un enunciado separado. Carbon ayudó a calcular la compatibilidad de las posiciones periódicas. Hydrogen propuso la vía de corrección residual. Los modelos de consulta trabajaron con texto, sin fotografías ni acceso a los archivos del examen.
- El cálculo del modelo, la generación de máscaras de canal, los contrastes, el visor y la preparación de la versión reproducible se ejecutaron localmente. El perfil fijo sin mensajes y el que repite la última lectura son controles del sistema completo. Se conservan las fotos que empeoraron y los objetivos no alcanzados.

Los ajustes se formaron por colección. G29 usó salidas históricas de FLUX.2 Klein Base. PyTorch sirvió para entrenar la red residual. NumPy permitió el cálculo y el remuestreo. Se conservan la [licencia del código](../LICENSE), los [avisos de G28](WINDOW-PROTOCOL.md) y los [términos de los modelos](FLUX.md). La participación técnica de herramientas de IA no implica una revisión editorial ni un aval de sus proveedores.

## Límites y recursos

Las fotos, la generación y el aprendizaje se procesaron en el equipo local. El puente inicial de Colab no llegó a conectar. Más tarde, por el cuaderno de Google Colab, una Tesla T4 ejecutó [dos censos de lecturas enteras](CENSO.md), sin fotografías ni pesos de modelos. Otras verificaciones se repitieron en CPU en un entorno Linux separado. Los entrenamientos de restauración y las adaptaciones experimentales no se ofrecen como pesos descargables. La [reproducción de G33](SEQUENCE-REPLAY.md) aclara la retirada de los coeficientes lineales del árbol público actual.

La evaluación de preferencia humana quedó como instrumento para futuros ensayos. No hay respuestas de participantes. No se han medido el consumo eléctrico del sistema completo, la señal de un dispositivo óptico construido para estas pruebas ni el efecto en la población general. Una consulta simulada o una corrección digital no demuestra que una cámara particular pueda hacerla físicamente.

## English

For [the 144-photo study](FOTOS-NUEVAS.md#english), Miguel requested an attempt to refute the pilot result. The [source catalog](../results/fresh39/sources.json) records attribution and licenses. A separate reader was prepared with Grok 4.7 through Cursor using the format specification without photographs or results. Codex ran the study and checked the measurements locally.

For [the channel pilots](CANAL.md#english), Miguel set the questions. Codex ran local implementations, numerical checks and the viewer. Sonnet and Opus 5.5 suggested protection policies, comparisons and regret controls. In Antigravity, Neon proposed hypotheses, Carbon assisted with residue classes and Hydrogen suggested residual refinement. These consultations were text only. PyTorch and NumPy supplied training and analysis tools. The earlier agent count above concerns its own assignments.

Miguel coordinated the project as an amateur. Codex and other AI models assisted with implementation, experiments, verification and documentation. Thirty distinct GPT-6.3 Astra subagents handled the tasks above in batches of at most three, apart from the technical coordinator. Reused sessions were counted once. These were internal software checks with shared model ancestry. No human preference results or external peer review are claimed. Image processing, generation and training ran locally. After the initial bridge failed, two [exhaustive integer tests](CENSO.md#english) ran on a Google Colab T4 through a notebook. They used no photographs or model weights. Selected checks also ran on a separate Linux CPU environment. The original MIT code and chart designs are separate from the licenses for third-party data, models and dependencies.
