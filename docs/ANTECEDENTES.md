# VIDA Forge · Antecedentes y pruebas pendientes

[English](RELATED_WORK.md) · Revisión dirigida de fuentes primarias, 15 de diciembre de 2026. Esta nota propone experimentos. No acredita ejecuciones, licencias de materiales externos ni resultados de Forge.

**¿Qué significa mejorar?** En restauración interesa el parecido con el original reservado. En edición importa cumplir el cambio y conservar lo demás. Al crear desde texto podemos comprobar requisitos explícitos, como la hora de un reloj. No hay un único reloj verdadero con el que comparar cada píxel.

## Dos originales, una misma observación

Imaginemos dos fichas con franjas blancas y negras en orden inverso. Si la cámara promedia cada pareja, ambas se ven grises. Elegir la ficha correcta una vez puede ser suerte. Una prueba útil pregunta también cuánta confianza merece la elección.

Sea B un bit equiprobable que elige entre dos imágenes distintas x₀ y x₁. Si D(x₀) = D(x₁) = y y el sistema solo recibe Y = y, entonces H(B | Y) = 1 bit e I(B; Y) = 0. Por tanto, cualquier decisión binaria, incluso con azar independiente, acierta en promedio la mitad de las veces. La probabilidad óptima de B = 1 bajo pérdida cuadrática es 1/2. Es una deducción elemental de la [teoría de información de Shannon](https://web.mit.edu/6.441/spring05/reading/shannon1948.pdf), válida para este diseño. Un contexto adicional correlacionado o una selección desigual cambia el problema.

- Comprobar igualdad exacta de la entrada completa, incluidos canales y metadatos visibles. Separar claves, nombres, orden y semillas del proceso que reconstruye. Congelar salidas antes de revelar originales.
- Evaluar las dos posibilidades y añadir controles donde la diferencia sí sobrevive. Medir acierto, fracción contestada y, si hay probabilidades, promedio de (p − B)² en todos los casos. Abstenerse siempre deja el acierto condicionado indefinido.
- Mantener separadas la incertidumbre de un detalle y la calidad global. Un fondo idéntico puede ocultar el fallo del único símbolo relevante.

## Qué puede medir una reconstrucción

El [teorema de muestreo de Shannon](https://fab.cba.mit.edu/classes/S62.12/docs/Shannon_noise.pdf) presupone una banda limitada. Al reducir resolución sin filtrar bien, una frecuencia alta puede aparecer como otra más baja. Usar franjas de fase y frecuencia conocidas, barrer orientaciones y medir amplitud y fase frente al original registrado. Dos señales desplazadas pueden compartir magnitud de Fourier. Medir también desplazamientos y cambios de contraste. Los [patrones de círculos superpuestos](https://library.imaging.org/admin/apis/public/api/ist/website/downloadArticle/ei/30/12/art00015) ya se usan para evaluar textura y ruido. Variar semillas reduce la posibilidad de memorizar la respuesta exacta, pero permite aprender la familia. Reservar también familias de patrones y degradaciones completas.

Para una medición lineal A, cualquier cambio v con Av = 0 deja intacta la observación. [DDNM](https://arxiv.org/abs/2212.00490) aprovecha esta separación para restaurar con difusión. [Bhadra y colaboradores](https://pubmed.ncbi.nlm.nih.gov/33950837/) estudiaron mapas de alucinaciones en tomografía. Conviene mostrar por separado el residuo de medición ‖Aẋ − y‖, el error frente al original y la incertidumbre estimada. Con ruido, considerar su magnitud esperada. Para JPEG o saturación, volver a aplicar el proceso real y evitar asumir linealidad. Sin original, un residuo pequeño deja abierta la identidad de los detalles perdidos.

[Blau y Michaeli](https://arxiv.org/abs/1711.06077) formalizaron la tensión entre realismo perceptual y distorsión. Informar por separado PSNR con rango fijado, [SSIM](https://ece.uwaterloo.ca/~z70wang/publications/ssim.html) para estructura y [LPIPS](https://arxiv.org/abs/1801.03924) para parecido perceptual cuando esté disponible. Ninguna certifica por sí sola un código impreso. Comparar caracteres con acentos incluidos y registrar también coincidencia exacta.

## Localizar errores y saber cuándo parar

[GenEval](https://arxiv.org/abs/2310.11513) evalúa recuento, posición, coexistencia y color mediante detectores. [SLD](https://arxiv.org/abs/2311.16090) ya propone evaluar el resultado y corregir errores de composición. [Type-R](https://arxiv.org/abs/2411.18159) localiza y repara texto defectuoso. Un detector puede omitir una taza tapada y un lector automático puede perder la tilde de CAFÉ. Revisar una muestra ciega de aciertos y fallos, también cuando el detector no responde.

**Hipótesis para Forge.** Añadir una prueba de conservación a la selección local podría reducir daños sin perder reparaciones útiles. Fijar de antemano unidades verificables, por ejemplo caracteres o celdas. En el examen, contar por separado las unidades incorrectas que pasan a correctas y las correctas que se estropean, cada tasa sobre su población inicial. Desglosar dentro y fuera de la máscara. Marcar denominadores vacíos como no aplicables. Si se exige conservar píxeles, comprobar igualdad exacta fuera de la máscara tras guardar y recargar.

Comparar con el mismo conjunto de propuestas la selección sin protección, con protección y sin cambios. El selector solo ve la información autorizada en uso real. El examinador usa respuestas reservadas. Si disminuye el daño porque se rechaza casi todo, informar la pérdida de reparaciones y la tasa de aceptación. Para comparar procesos que generan propuestas distintas, igualar presupuesto y registrar coste real.

[Geifman y El-Yaniv](https://arxiv.org/abs/1705.08500) estudian cómo cambia el riesgo al contestar menos casos. [Angelopoulos y colaboradores](https://proceedings.mlr.press/v162/angelopoulos22a.html) calibran intervalos para imágenes. Separar la fracción de respuestas emitidas de la fracción de valores verdaderos dentro de intervalos. Informar también anchura. Calibrar en escenas distintas, repetir con degradaciones nuevas y evitar atribuir garantías por píxel a un mapa heurístico.

## Aprender de las evaluaciones

[DDPM](https://arxiv.org/abs/2006.11239) aprende a invertir un proceso de ruido. [Flow matching](https://arxiv.org/abs/2210.02747) aprende un campo de velocidades para transportar muestras entre distribuciones. Ambos pueden producir propuestas. La fidelidad se comprueba aparte.

[Pick-a-Pic](https://arxiv.org/abs/2305.01569) recoge elecciones entre imágenes. [ImageReward](https://arxiv.org/abs/2304.05977) aprende preferencias y [Diffusion-DPO](https://arxiv.org/abs/2311.12908) ajusta un modelo de difusión mediante comparaciones. Una preferencia estética puede premiar letras nítidas pero falsas. Primero probar selección entre candidatos congelados. Después, si hay beneficio independiente, construir pares de entrenamiento con mejoras comprobadas y conservar empates como tales. Adaptar la pérdida a la parametrización del modelo antes de trasladarla a otro generador. [LoRA](https://arxiv.org/abs/2106.09685) entrena cambios matriciales de rango bajo. Facilita comparar un modelo con y sin adaptador, pero no define qué debe premiarse.

## Software y alcance de las licencias

| Recurso primario | Uso propuesto y alcance declarado |
| --- | --- |
| [Diffusers](https://github.com/huggingface/diffusers) y [Flux2KleinPipeline](https://huggingface.co/docs/diffusers/api/pipelines/flux2) | Biblioteca Apache-2.0 para ejecutar modelos. Fijar versión, parámetros y revisión de cada componente. |
| [BFL FLUX.2](https://github.com/black-forest-labs/flux2) | Código de inferencia Apache-2.0. La tabla del proyecto distingue licencias por variante. |
| [Klein 4B](https://huggingface.co/black-forest-labs/FLUX.2-klein-4B) y [Klein Base 4B](https://huggingface.co/black-forest-labs/FLUX.2-klein-base-4B) | Ambas fichas indican Apache-2.0 para esos pesos. Probar primero la versión destilada para generar y editar. Estudiar la base sin destilar para adaptación. |
| [GenEval](https://github.com/djghosh13/geneval), [SLD](https://github.com/tsunghan-wu/SLD), [Type-R](https://github.com/CyberAgentAILab/Type-R) | Código MIT, MIT y Apache-2.0 respectivamente. Type-R está archivado y SLD documenta incompatibilidades de versiones. Tratar como antecedentes hasta validar entornos separados. |

Revisar por separado pesos auxiliares, codificadores, datos de entrenamiento, imágenes de evaluación y permisos de redistribución. Un artículo enlazado no incorpora sus materiales al proyecto.

## Evaluación independiente

Congelar criterios, umbrales y presupuesto antes del examen. Separar fotografías originales, escenas, derivados y procedencias. Comparar diferencias pareadas y remuestrear escenas completas para obtener intervalos, sin contar recortes como escenas nuevas. Probar ruido, sobreenfoque, contraste, repetición y rechazo masivo. Registrar también retrocesos.

Como adaptación de [UIT-R BT.500](https://www.itu.int/rec/R-REC-BT.500-15-202305-I/en), aleatorizar lados, ocultar nombres de métodos y mantener condiciones de visualización comparables. Preguntar por separado qué imagen parece más natural y cuál conserva mejor el original mostrado. Permitir empate y duda. Es un diseño propuesto, sin participantes ni afirmación de conformidad con la norma.

La posible aportación está en comprobar conjuntamente qué se reparó, qué se dañó y qué era imposible distinguir. Esta revisión no demuestra prioridad científica ni una ventaja experimental.
