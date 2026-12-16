# Qué se puede garantizar antes de conocer la foto

[Prueba dos respuestas a la misma lectura](https://nutmiguelelias-blip.github.io/vida-forge/web/lectura7.html) · [Estudio IV](REPARACION.md) · [English](#english)

Prueba la **opción B** en los ejemplos 1 y 2. En ambos se parte de cuatro ceros, con lectura de 7 y error de suma de hasta una unidad. Las dos correcciones son seguras frente al inicio. G29 reparte seis unidades entre las cuatro casillas y R38 lleva las cuatro a dos, con una suma de ocho. Ambas respetan el sensor.

| Original | Suma | Lectura | Error de A, filtro anterior | Error de B, regla prudente |
| --- | ---: | ---: | ---: | ---: |
| 3, 1, 1, 1 | 6 | 7 | 2 | 4 |
| 1, 3, 2, 2 | 8 | 7 | 4 | 2 |

Una reducción media del 9,55 % en una muestra no sería una garantía para un dibujo cualquiera. En el ejemplo 1 el segundo método duplica el error del primero. En el 2 lo reduce a la mitad. Dos originales compatibles con idéntica observación cambian el ganador.

## Una pregunta que sí distingue las alternativas

Sea b la suma de las dos casillas inferiores del original. El cambio de pérdida cuadrática al pasar de A a B es **6 − 2b**. Una pregunta binaria exacta basta para elegir una de las dos opciones con pérdida mínima. Pregunta si b llega a cuatro. Si llega, gana B. En caso contrario, A gana o empata. Cuando b es tres ocurre el empate.

Ese dato tendría que venir de alguien que aún conoce el original o de un instrumento capaz de responder la pregunta. Se cuenta un bit adicional exacto, sin ruido ni cabeceras. Se resuelve la elección entre las dos respuestas. La identidad del original puede seguir siendo desconocida. Este bit se usa solo en la demostración.

Hay 369 cuádruplas posibles. El [programa de enumeración](../scripts/fresh39/siete.py) encuentra 120 favorables a A, 189 a B y 60 empates. Son recuentos de soluciones enteras con sumas 6, 7 u 8. No asignan una probabilidad a las fotografías reales. Los recuentos son controles matemáticos conocidos y se mantienen fuera del examen fotográfico.

## Por qué otra pasada puede ser inútil

Considera el error de un grupo de cuatro enteros del mismo canal. La [regla prudente](REPARACION-REPLAY.md) solo exige que la respuesta coincida con la lectura cuando puede proteger todos los originales posibles. Si el resultado es compatible, él mismo podría ser la verdad. Cambiarlo perjudicaría al menos a esa posibilidad.

Cuando la regla se abstiene de imponer la lectura, tras reflejar la escala si hace falta, queda una unidad por debajo de la banda. Al menos tres posiciones admiten sumar una unidad. Existen por tanto tres posibles originales, cada uno con esa unidad agregada en un lugar distinto. Si e es un nuevo cambio entero y N la suma de sus cuadrados, para proteger al original con el incremento en la posición i haría falta N ≤ 2eᵢ. Como eᵢ es entero, eᵢ ≤ eᵢ². Imponer las tres restricciones exige 3N ≤ 2N. Por tanto, N = 0.

Así, **ya no hay otro cambio entero distinto que sea igual o mejor para todos los originales compatibles con la misma lectura**. Si un tratamiento posterior mejora alguna fotografía puede hacerlo a costa de otra posibilidad, con nueva información o bajo otros supuestos. El resultado protege la pérdida de grupo. Un píxel individual sí puede empeorar.

## Cómo conservar las correcciones del método anterior

G se refiere al filtro de proyección certificada. O conserva la entrada p, o devuelve una corrección compatible y segura. T es la salida prudente. La composición C(p) = T(G(p)) conserva las correcciones anteriores cuando G cambió la entrada. Cuando no la cambió, coincide con T(p). Por transitividad, C protege al mismo tiempo a G(p) y a p frente a todos los originales admisibles. Además respeta las mismas lecturas que la opción prudente directa y una segunda aplicación prudente ya no cambia la salida.

El código de [la prueba formal](../formal/SafeCascade.lean) distingue las condiciones de entrada, la corrección y la imposibilidad de una nueva modificación universalmente segura. Las condiciones de la regla se justifican en [RoundPlan](../formal/RoundPlan.lean). El programa de la [rama complementaria](../scripts/fresh39/sucesion.py) se conserva separado del método principal.

## Dos semillas y una sola verdad

El original x y la medición son los mismos para las dos semillas del modelo. Sea B(x) la suma de pérdidas del rival en las dos semillas y A(x) la de la alternativa. Para exigir una fracción de mejora n/d, con d positivo y 0 ≤ n ≤ d, hay que comprobar que el mínimo sobre las verdades admisibles de la siguiente expresión es no negativo.

> (d − n) B(x) − d A(x)

Si el denominador agregado es positivo, el signo decide el umbral. El término cuadrático es −2n por la suma de los cuadrados de x. Tras ordenar los cuatro coeficientes lineales en orden creciente, para una suma fija se llenan primero las casillas de menor coeficiente, hasta el máximo de la escala, y queda como mucho una casilla intermedia. Esto minimiza el término lineal y maximiza la suma de cuadrados. Se examinan las sumas válidas, como mucho tres, y se conserva el mínimo. Los grupos independientes admiten elegir esos mínimos simultáneamente.

El [módulo de Lean](../formal/RelativePair.lean) demuestra la reducción con las coordenadas en ese orden, así como la agregación y el criterio de igualdad. El código contrasta su ordenamiento con [un cálculo alternativo](../scripts/fresh39/antes.py) que prueba las cuatro posiciones de la casilla parcial. Para buscar el mejor umbral no negativo, el [programa](../scripts/fresh39/cotas.py) usa la idea de los [cocientes sucesivos de Dinkelbach](https://pubsonline.informs.org/doi/10.1287/mnsc.13.7.492). Cuando en el umbral cero se encuentra un caso peor, se presenta ese testigo. No se aplica sin justificación la regla de vértices para un umbral negativo.

Los extremos permiten dibujos que tendrían poca apariencia de una fotografía. Son una prueba de qué se puede deducir de la medición sin añadir un modelo previo de escenas. Para estimar el rendimiento en fotografías es necesario medirlo sobre los originales.

## Reproducción

Desde la raíz del repositorio, usa el entorno de Forge y Lean Core 4.36.0. El último comando necesita los seis comprobadores disponibles en la distribución utilizada y reproduce además un control deliberadamente incorrecto sobre una copia temporal.

```powershell
python -m scripts.fresh39.siete
python -m scripts.fresh39.ejemplo
python -m pytest -q tests/test_fresh39.py
python formal/verify_cascade.py --pair
python formal/verify_cascade.py --pair --kernels --negative
```

[Revisión de estabilidad](../formal/cascade-axioms.txt) · [Revisión ampliada](../formal/paired-axioms.txt) · [Control de escala reducida](../results/fresh39/small-domains.json)

## English

[Try a reading of seven](https://nutmiguelelias-blip.github.io/vida-forge/web/lectura7.html?lang=en) with the two proposed corrections. The previous filter gives (2,2,1,1), the cautious rule gives (2,2,2,2), and the initial proposal contains four zeroes. Both improve on that proposal for every admissible original. The winner changes with the hidden original. Among 369 possible integer drawings, 120 favour A, 189 favour B and 60 tie. The difference in total squared error, B minus A, is 6 − 2b where b is the sum of the bottom row. One additional noiseless bit specifying whether b reaches four selects a minimiser. It does not identify the original. The photo experiment gets no such bit.

The cautious output is terminal under the same four-integer sum model. If compatible, the output itself is an admissible truth. If it misses after orienting for an increase, it is one unit short with at least three positions that can be raised. Comparing an integer modification to those three possible truths forces three times its squared norm to be at most twice that norm. Only zero remains. Applying the cautious rule after a filter that either retained the proposal or made a safe matching change preserves the earlier accepted edits. It protects both the earlier output and the initial input. The guarantee concerns group loss only.

For two seeds the same hidden original must account for both. Let B and A denote the two summed squared losses, with B the baseline. A nonnegative threshold n/d reduces to minimising (d − n) B − d A over a single feasible truth per group. The quadratic coefficient is −2n. For each allowed sum the minimum occurs by filling coordinates in increasing linear coefficient order. The code checks the integer arithmetic and that order separately. The Lean proofs, including the assumptions required for this reduction, are linked above. The numerical distribution on fresh photographs has to be tested separately.
