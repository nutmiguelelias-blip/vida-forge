# ¿Cuándo ayuda protegerse ante varios futuros?

[Probar el canal](https://nutmiguelelias-blip.github.io/vida-forge/web/canal.html) · [Pérdidas por escena](../results/channel/pilots.csv) · [Ensayo de futuros](../results/channel/futures.json) · [Repetir los cálculos](#repetir) · [English](#english)

En el simulador, cambia **Con red auxiliar** por **Sin red auxiliar**. Después conserva la red y elige **Perfil fijo**. Así puedes separar el valor de reconstruir una foto del valor de anticipar el ruido.

**La red ayudó a reducir el error medio.** En el piloto FE-FUTUROS-01, añadirla al mismo sistema de protección bajó el error en 12 de las 16 escenas. Al mantener la red, el perfil fijo sin intercambio de avisos quedó ligeramente por delante. Hacer frente a varios futuros sí redujo el peor de tres errores medios en otra prueba. El peor caso individual se mantuvo.

## Qué se compara

Son experimentos de desarrollo sobre 16 escenas ya conocidas de [G28](WINDOW-PROTOCOL.md). Se ajustó una vez con las ocho de GB82 para probar en las ocho del Smithsonian y una vez a la inversa. El diseño evolucionó al observar estos pilotos. La repetición del ruido sobre una misma foto no añade escenas. Ninguna de estas tablas es una validación con fotos inéditas.

Para cada foto RGB de 256 × 256, el receptor parte de 16 384 bloques de 2 × 2. La suma de los cuatro valores por color se altera con un entero uniforme de −1 a 1, sin recorte. Esto ocupa 30 bits por bloque, **61 440 bytes de partida**. Los métodos que preguntan pagan como máximo otros **2 048 bytes** por foto. Es un bit adicional por bloque RGB en promedio. Los programas y ajustes comunes están disponibles de antemano. Enviar un modelo por primera vez tendría un coste adicional.

El emisor tiene acceso simulado a la escena y contesta preguntas de sí o no. Las decisiones se calculan a partir de la lectura previa y del historial permitido. El receptor necesita esos datos y los bits recibidos. Un archivo aislado sin emisor no da acceso a ese canal.

**R = 100 × (1 − MSE medio del método / MSE medio de G29)**. El MSE promedia los errores al cuadrado entre intensidades correspondientes. G29 es la [salida certificada](ROBUST.md) de propuestas protegidas de FLUX.2 Klein Base, con dos semillas. R mayor significa menor error. R no mide el porcentaje de píxeles exactos, de detalle real ni de preferencia humana. Nunca se suman las mejoras de distintas filas.

## Ruido constante del 1 %

FE-FUTUROS-01 usa 30 máscaras por foto, índices 901 a 930, pareadas entre estrategias. Se simularon 480 transmisiones por estrategia. El canal invierte independientemente cada bit de la trama adicional, incluidos los avisos. La política recibe la respuesta anterior con una demora de un turno.

| Regla | R sin red | R con red |
|---|---:|---:|
| Proteger ante los futuros compatibles | 58,92009 % | 60,04772 % |
| Repetir el último nivel estimado | 59,01766 % | 60,12082 % |
| Perfil medio fijo, sin cabecera ni retorno | 59,02064 % | 60,12934 % |
| Proteger ante los tres niveles siempre | 57,30649 % | Sin contraste principal |

La red residual aprende ajustes de detalle con 30 924 parámetros por pliegue y 320 actualizaciones en CPU. Se conserva la suma reconstruida de cada bloque y canal. En la misma política compatible aporta **+1,12763 puntos** respecto a G29. El intervalo pareado del 95 % va de +0,53991 a +1,48883. Equivale a un 2,74497 % menos de error respecto a la misma política sin red. Empeoraron `si-bowl-08`, `si-bowl-19`, `gb-haze` y `si-bowl-00`.

La marca de 59,01 % se superó en el promedio observado. El intervalo del 97,5 % para 60,04772 % abarca de 54,84127 a 65,49526 %. Con la red, el método compatible quedó 0,07309 puntos por debajo de repetir la última lectura y 0,08161 puntos por debajo del fijo. Los intervalos del 95 % incluyen cero en ambos contrastes. Los resultados no permiten atribuirle la mejora global al pronóstico.

## Cómo se elige la protección

Con el historial `0100` se permiten hasta un error de etiqueta y un patrón de periodo 1 a 8 que ya haya completado al menos dos ciclos. El patrón `0000…` discrepa en la segunda posición. El patrón `0101…` discrepa en la cuarta. El siguiente estado vale 0 en ambos casos. Dos turnos después podría valer 0 o 1. Prueba esas demoras en la [última sección del simulador](https://nutmiguelelias-blip.github.io/vida-forge/web/canal.html#history).

Para cada periodo se agrupan las posiciones que deberían repetir un mismo estado. En el grupo del turno futuro se fuerza la etiqueta que se quiere poner a prueba. En los demás se elige la más frecuente. Se cuentan las discrepancias en las últimas 16 observaciones. Si ningún patrón encaja se anotan el vacío y el respaldo con los tres estados. La variante minimax elige la fila de la tabla de costes de entrenamiento cuyo peor error en los estados considerados sea menor. Un empate favorece primero la menor media de la fila y después el menor índice.

El modelo de incertidumbre es una hipótesis. La ambigüedad de un historial no determina cómo actuará un canal físico. La tolerancia de una etiqueta incorrecta es distinta de un error de una unidad en la suma y de una inversión de bit.

Con retorno se cobran 16 bits de cabecera, 16 de respuesta y 16 352 entre datos y paridad. Según el perfil, se usan 512, 1 024 o 2 816 paridades. Con perfil medio se transmiten 15 328 respuestas a preguntas. El fijo medio sin avisos emplea esas 32 posiciones en información útil. El retorno de la última foto también se cobra y la señal del turno actual solo gobierna un turno posterior.

## El peor promedio y la peor foto

Se conservaron las mismas historias del pronóstico puntual y se evaluaron las tres tasas sobre la decisión que llegaría dos turnos después. Las historias se generaron con estados temporales independientes. Son 704 decisiones tras el arranque. Esta comparación usa el receptor sin la red adicional.

| Decisión | MSE al 0,2 % | MSE al 1 % | MSE al 3 % | Mayor media | Máximo individual |
|---|---:|---:|---:|---:|---:|
| Una predicción | 31,268 | 32,686 | 37,385 | 37,385 | 168,192 |
| Estados compatibles | 32,210 | 32,823 | 36,097 | 36,097 | 168,192 |
| Los tres estados | 32,437 | 32,858 | 35,746 | 35,746 | 168,192 |

El mayor de los tres promedios cayó 3,44 % con el conjunto compatible y 4,38 % con los tres estados. El precio se ve en la columna de ruido bajo. Protegerse ante todos los estados equivalió a elegir el perfil alto tras el arranque. La reducción absoluta de 1,63820 unidades de MSE para ese contraste tiene un intervalo del 97,5 % de 1,57372 a 1,70818. El peor error individual sigue en 168,192. Estos máximos abarcan las condiciones simuladas y las realizaciones examinadas.

## El aviso llega tarde

Cada régimen y demora usa 32 series de 24 imágenes. Al remuestrear se conservaron juntos los dos pliegues y sentidos de cambio dentro de ocho grupos temporales. La [tabla completa](../results/channel/futures.json) incluye las 16 combinaciones. Aquí la demora es de dos turnos.

| Régimen | R compatible | R puntual | R mejor fijo | Cobertura al incluir el respaldo | Vacíos |
|---|---:|---:|---:|---:|---:|
| Cuatro imágenes por nivel | 55,832 % | 55,683 % | 55,608 % | 632/704 | 372 |
| Alternancia por imagen | 56,795 % | 56,897 % | 55,608 % | 704/704 | 32 |
| Estados independientes | 55,455 % | 55,370 % | 55,608 % | 628/704 | 520 |

En el ciclo de cuatro falló la meta de cobertura del 90 %. Se alcanzó 89,77 % contando todas las opciones al quedar sin patrón. Al excluir esos 372 vacíos, solo 260 de los 332 conjuntos restantes contenían el estado real. Con estados independientes se acertó en incluirlo en 108 de los 184 conjuntos no vacíos. Cubrir un estado tampoco equivale a identificarlo en solitario.

El contraste compatible frente al puntual fue de +0,14877 puntos en el ciclo y −0,10134 en la alternancia. El mejor fijo de cada escenario se identifica a posteriori entre tres perfiles. Los intervalos temporales describen esas secuencias y fotos reutilizadas.

## De dónde salió la pregunta

Cada renglón resume un piloto distinto con escenas de desarrollo. Los rivales dentro de una comparación de ruido sí comparten máscaras. Las series de otros renglones pueden usar índices o tramas diferentes.

| Piloto y condición | Resultado observado y control importante |
|---|---|
| FE-BIT-2992-3494, una pregunta por bloque | La opción prudente de [R38](REPARACION.md) sin preguntas obtuvo 9,5543 % con propuestas de FLUX y 17,2465 % con interpolación cúbica. Con una respuesta por bloque dieron 29,9206 % y 34,9350 %. Sobre las respectivas bases sin bit, el error bajó 22,5177 % y 21,3749 %. El eje aprendido añadió 2,9354 y 2,5889 puntos frente a su eje fijo. |
| FE-BIT-6124-6052, reparto por árbol | Con una pregunta adicional en promedio, el flujo continuo dio 61,2378 % y los paquetes 60,5215 %. Invertir el primer bit de cada foto dejó 17,0444 % y 60,3854 %. Con una máscara al 1 % por escena, el continuo empeoró frente a G29 con R de −20,9175 % y los paquetes quedaron en +53,8233 %. Encapsular limita la propagación del error. |
| FE-BIT-6177-5668, longitudes variables | La rama grande obtuvo 61,7659 % en limpio. La de grupos cortos obtuvo 56,6787 % al 1 %, promedio de 20 máscaras por escena. El paquete anterior dio 54,3069 % con esos mismos cambios. |
| FE-BIT-FEC-5812, paridad selectiva | A 1 % informado, la protección subió de 56,6787 % a 58,1241 %. Ganó en 15 de 16. El modo 11 fijo sin cabecera dio 58,1477 % y proteger al azar dio 57,0333 %. El modo escogido coincide en los dos ajustes. El reparto se beneficia de conocer el ruido. |
| FE-RUIDO-5858, tasa estimada | El sistema ciego dio 58,5833 % y el anterior informado dio 58,0981 % con las mismas máscaras. El mismo receptor nuevo con una tasa fija del 1 % dio 58,5857 %. No se detecta una ventaja del estimador al 1 %. La media de seis regímenes dio 56,431 % en el ciego y 57,636 % en el informado anterior. |
| FE-RETORNO-5899, feedback con coste | A 1 % estable se obtuvo 58,9939 %. Ignorar el mensaje y mantener su coste dio la misma suma de errores. Un fijo sin ese gasto obtuvo 59,0078 %. Con cuatro imágenes por nivel y una demora, responder alcanzó 56,3414 % frente a 55,6615 % del mejor fijo. Con cambios independientes perdió frente al fijo. |
| FE-SILENCIO-01, 16 máscaras por escena | El calendario aprendido dio 58,96442 % frente a 59,02490 % del fijo al 1 %. Cuatro avisos en ocho turnos liberaron 8 bytes por serie. Con cambios lentos la diferencia frente a ocho avisos fue +0,01584 puntos con intervalo del 95 % de −0,00342 a +0,03151. No se fijó una tolerancia de equivalencia. |
| FE-LLEGADA-01, 30 máscaras por escena | A 1 % el pronóstico con ajuste auxiliar llegó a 58,96422 % frente a 59,02674 % del fijo sin ajuste. Con dos turnos de demora y cuatro imágenes por nivel ganó 0,49686 puntos a repetir el estado anterior. Falló el mínimo fijado de 0,50. Con estados independientes perdió 0,31132 puntos frente al mejor fijo. |

En la primera prueba una respuesta selecciona entre dos propuestas compartidas por ambas semillas. La decisión conjunta puede aumentar el error de una semilla en un bloque aunque mejore la suma conjunta. Se observaron 5 947 bloques de semilla perjudicados en la rama conjunta con FLUX. La variante estricta comprobó los canales por separado y evitó aumentos por grupo y semilla con respuestas exactas. Un píxel todavía puede empeorar. En el árbol continuo se omitieron 188 442 de 262 144 bloques y uno llegó a 15 preguntas. Los mapas de gasto son deducibles por emisor y receptor. El conocimiento del presupuesto no es una medición de tiempo, energía o viabilidad de un sensor.

## Repetir

Con Python 3.11 desde la raíz del proyecto, la primera orden usa la biblioteca estándar. La segunda añade NumPy para 50 000 remuestreos pareados con semilla 417 por foto dentro de GB82, cuencos y conchas.

```powershell
python scripts/channel/comprobar.py --todos
python scripts/channel/comprobar.py --intervalos
python -m unittest discover -s tests -p test_channel_public.py
```

Los dos contrastes principales de FE-FUTUROS-01 usan intervalos individuales de 97,5 % con corrección de Bonferroni. Los demás son descriptivos. No se corrigió en conjunto la exploración de los pilotos. La [guía de reproducción](CANAL-REPLAY.md) describe la tabla por foto, las máscaras, cómo recalibrar desde las entradas históricas y qué evidencia solo se conserva como resumen. Los métodos de reparto variable y protección se diseñaron usando estas mismas colecciones.

## Atribuciones

Miguel coordinó el trabajo como aficionado y eligió los retos. Codex preparó código, ejecutó pruebas locales y contrastó los resultados. En los ensayos de canal, Claude Opus y Sonnet 5.5 contribuyeron con propuestas de protección y controles de comparación. Google Antigravity permitió consultas de texto a Gemini 4. Neon propuso hipótesis, Carbon ayudó con las clases de residuos e Hydrogen sugirió una corrección residual. No se les enviaron fotos. Ver [créditos completos](CONTRIBUTIONS.md), [procedencia de G28](WINDOW-REPLAY.md) y [licencias de modelos](FLUX.md). El código propio conserva la [licencia MIT](../LICENSE). Las bibliotecas, los datos y modelos mantienen sus condiciones. No se distribuyen fotografías ni parámetros entrenados.

## English

[Try the signal experiment](https://nutmiguelelias-blip.github.io/vida-forge/web/canal.html?lang=en) · [Numerical replay](CANAL-REPLAY.md#english)

**The auxiliary network helped on the development scenes.** With 1% simulated bit flips, the compatible-futures policy scored 58.92009% without the network and 60.04772% with it. Scores measure MSE reduction against the earlier certified G29 filter on protected FLUX proposals. They do not estimate the fraction of true detail recovered. Each method that asks for extra information gets 2,048 bytes per 256 × 256 RGB image in addition to 61,440 bytes of noisy block sums. The feedback design counts 16 header and 16 return bits, including the final reply. Pre-shared software and calibration cost extra to distribute.

These exploratory studies reuse eight GB82 and eight Smithsonian scenes. Each collection was used to fit the model for testing on the other. Thirty matched channel realizations per picture yield 480 transmissions per strategy. The network gained 1.12763 percentage points, paired 95% interval 0.53991 to 1.48883, improving 12 of the 16 scenes. The 97.5% interval for the full 60.04772% estimate runs from 54.84127 to 65.49526%. The observed mean passed the 59.01% target. Its lower bound did not.

With the same network, simply retaining the last estimate reached 60.12082% and a fixed profile without feedback reached 60.12934%. Neither matched comparison supports a mean gain from the compatible-futures rule. In a different experiment with a two-turn delay and three imposed noise levels, protecting against all three lowered the largest mean MSE by 4.38%. The worst individual outcome was unchanged. The coverage goal of 90% failed on four-picture cycles at 89.77%, including 372 empty sets out of 704. Empty sets trigger full coverage, which can inflate that figure.

These are simulations. Testing new scenes and changed channel dynamics against the same network with the strongest fixed control remains necessary. Miguel coordinated this work as an amateur. [Contributions](CONTRIBUTIONS.md) distinguish coding, design and verification. The original code is [MIT licensed](../LICENSE). Source photographs, third-party models and trained parameters are excluded.
