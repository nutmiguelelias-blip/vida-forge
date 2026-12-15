# G33 · ¿Cuándo conviene cambiar la siguiente pregunta?

Imagina cuatro casillas en un cuadrado. Dos están encendidas. Puedes mirar una casilla por turno, pero a veces la respuesta sale al revés. En el juego estático con cuatro turnos y error de 1/6, pregunta por las dos casillas de arriba. Si ambas respuestas coinciden, vuelve a mirar arriba a la izquierda. Si difieren, mira abajo a la izquierda. Esa es la tercera jugada de una estrategia óptima.

**La ventaja depende del presupuesto.** Con hasta tres preguntas en ese juego hay empate con el mejor plan fijo. Con cuatro, adaptar las preguntas reduce el error esperado un 2,437 %. Incluso la regla de buscar la mayor mejora inmediata igualó al árbol óptimo en los nueve casos. Es una igualdad comprobada aquí, sin garantía para otros juegos.

## Resultados exactos redondeados / Rounded exact results

T cuenta respuestas. e es la probabilidad de invertir cada lectura. Entre turnos, con probabilidad c se sortea de nuevo el dibujo completo, que puede coincidir con el anterior. Si eso no ocurre, con probabilidad g gira 90° en sentido horario. El cambio concreto permanece oculto. Fijo y adaptativo conocen la misma distribución. La última columna es 100 × (1 − adaptativo/fijo).

| T | e | c | g | Fijo / Fixed | Adaptativo / Adaptive | Reducción / Drop % |
|---|---|---|---|---|---|---|
|1|1/6|0|0|0.21296296|0.21296296|0|
|2|1/6|0|0|0.17800374|0.17800374|0|
|3|1/6|0|0|0.14419886|0.14419886|0|
|4|1/6|0|0|0.11805114|0.11517417|2.43706|
|4|1/10|0|0|0.07034953|0.06686066|4.95933|
|3|1/6|1/10|0|0.16257821|0.16164100|0.57647|
|3|1/6|1|0|0.21296296|0.21296296|0|
|4|1/6|0|1|0.11805114|0.11517417|2.43706|
|4|1/6|1/10|1/2|0.20058165|0.19815362|1.21049|

El giro seguro trae las cuatro esquinas a una misma posición. Repetir la pregunta en esa posición alcanza el mejor plan fijo. Ignorar el giro con el plan fijo seleccionado sube el error a 0,28168454, peor que responder siempre 0,5 y obtener 0,25. Si hay un sorteo nuevo en cada turno, el historial pierde todo su valor.

## Cálculo y coste

Los seis dibujos tienen probabilidad inicial 1/6. Para cada pregunta j y respuesta y multiplicamos el peso de cada dibujo por 1−e si su casilla coincide con y o por e en caso contrario. Normalizamos para obtener la distribución posterior u. La respuesta reconstruida en cada casilla es su probabilidad p de estar encendida. Su error cuadrático medio esperado es p(1−p). Promediamos las cuatro varianzas para obtener L(u) respecto al dibujo final.

Para una distribución w antes de preguntar, B₁(w) es el mínimo sobre j del promedio de L(u) ponderado por la probabilidad de cada respuesta. Para t mayor que uno sustituimos L(u) por Bₜ₋₁(Ku), donde K aplica el cambio entre turnos. Esta recursión de Bellman compara las consecuencias de cada pregunta hasta el final. La regla miope usa solo el mínimo a un paso para elegir y después continúa. Se desempata por primer índice en orden de lectura desde cero.

Recorremos los 4^T planes fijos ordenados con repetición. Su promedio equivale a elegir cada vez una esquina uniforme independiente. Otros controles repiten la primera esquina, ignoran los cambios o reinician la distribución en cada turno. Los dos últimos usan las mismas preguntas del primer plan fijo óptimo en orden lexicográfico y se evalúan bajo la dinámica verdadera.

Solo se sigue una rama por partida. Son T mediciones secuenciales, T pasos de latencia y T bits de respuesta si ambas partes conocen la regla y las mismas respuestas ya perturbadas. El azar compartido requiere una secuencia acordada. Si se indican todas las direcciones, hay que añadir 2T bits de retorno por las cuatro posiciones. En cuatro pasos son 4 o 12 bits por bloque. Un bit por cuadro durante cuatro cuadros cuesta cuatro bits, incluso si solo se califica el último. Se presupone comunicación posterior a la medición sin errores, sin cabeceras y con reglas preinstaladas. Un plan fijo podría ejecutarse en paralelo con otro hardware.

Es un cálculo sobre un modelo artificial sin luz, vídeo, fotos ni coste físico de captura. La enumeración completa elimina el error de muestreo dentro del modelo. Queda por medir si sus supuestos sirven fuera de él.

## English

Six equally likely binary grids contain two ones each. Each query reads one pixel with independent flip probability e. Between queries redraw the grid uniformly with probability c, otherwise rotate clockwise by 90 degrees with probability g or leave it unchanged. Both policies know the transition law and observe only answers. Score the final grid using the posterior pixel means and expected squared error averaged over four pixels.

Exact Bellman recursion minimizes expected terminal loss over all answer branches. Compare with all 4^T ordered fixed plans including repeats, their uniform average, repeating pixel zero and one-step greedy selection. Break ties by lowest index. Motion controls reuse the first optimal fixed plan while ignoring transitions or discarding history. Greedy matched optimal risk in all nine cases. Always redrawing removed the benefit of adaptation. These results concern this synthetic distribution only, with no physical photons, video or sampling uncertainty.

Each path takes T sequential steps and T response bits with shared policies and common noisy observations. Random selection assumes shared randomness. Explicit addressing costs another 2T bits. One bit per frame for four frames costs four bits per block before addressing. Assume reliable communication after measurement and preinstalled protocols with no headers. Parallel fixed acquisition could have different latency.

## Reproducción / Reproduction

Python 3.11.9, pytest 9.0.2. Desde la raíz del repositorio / From the repository root

~~~powershell
python -B -X utf8 scripts/six_states.py
python -B -X utf8 -m pytest tests/test_six_states.py -p no:cacheprovider
~~~

[Resultados y árboles completos / Full results and trees](../results/sequence/six.json) · [Simulador / Simulator](../scripts/six_states.py) · [Pruebas / Tests](../tests/test_six_states.py)
