# ¿Cuándo es seguro aceptar una corrección?

**G29 · Suplemento de [G28](WINDOW-PROTOCOL.md).** Supón que proponemos cuatro valores $p=(4,4,4,4)$. El instrumento recibe 18 con error entero de hasta una unidad, así que el original suma entre 17 y 19. La corrección entera $q=(5,4,4,4)$ ya cumple la lectura. Sin embargo, si el original era $(4,5,4,4)$, el error cuadrático total pasó de 1 a 2. La posición que recibió el incremento importa.

En este ensayo el instrumento entrega una suma por cada bloque de 2 × 2 y canal. Los límites por intensidad son 0 y $M=255$. El conjunto compatible con una lectura $y$ es

$$X(y)=\{x\in\{0,\ldots,M\}^{4}: L\le\sum_i x_i\le U\},\qquad L=\max(0,y-1),\quad U=\min(4M,y+1).$$

### Comprobar el daño sin conocer la respuesta

Para decidir entre dos propuestas en una cuádrupla calculamos el mayor daño que podría producir el cambio ante cualquier original admisible.

$$D(p,q)=\max_{x\in X(y)} \left(\|q-x\|_2^2-\|p-x\|_2^2\right)
=\|q\|_2^2-\|p\|_2^2+2\max_{x\in X(y)}(p-q)^\top x.$$

El máximo lineal se obtiene al llenar primero las posiciones con mayor coeficiente de $p-q$. La suma óptima es $M$ por el número de coeficientes positivos, restringida al intervalo $[L,U]$. Pasar una unidad de una posición con coeficiente menor a otra con coeficiente mayor que aún admita ese valor nunca reduce la función. Si la suma puede crecer, se añaden unidades con coeficiente positivo. Si puede bajar, se quitan las de coeficiente negativo.

Se acepta la propuesta redondeada en una cuádrupla solo si $D\le 0$. El método puede conservar errores de medición. Se informará de ellos junto al porcentaje de cambios aceptados. La garantía cubre la suma de errores cuadrados de las cuatro intensidades. Alguna intensidad individual podría empeorar. Si $p$ ya era compatible, elegir $x=p$ prueba que ningún cambio distinto es seguro para todos los originales. Cuando esto ocurra, abstenerse tiene una razón matemática.

### Prueba de la decisión

[CertifiedChange.lean](../formal/CertifiedChange.lean) prueba que un testigo $z$ válido alcanza el máximo si existe un umbral $t$ con las siguientes propiedades. Cuando $p_i-q_i>t$ se fija $z_i=M$. Cuando $p_i-q_i<t$ se fija $z_i=0$. Si $t$ es positivo, la suma es $U$, y si es negativo, la suma es $L$. El testigo permite decidir sin consultar el original. La prueba incluye el contraejemplo de redondeo y la imposibilidad de cambiar una propuesta ya compatible manteniendo una garantía universal.

[CutWitness.lean](../formal/CutWitness.lean) construye el testigo para cualquiera de los órdenes de los cuatro pesos, incluidos empates, con $1\le M$ y $0\le L\le U\le4M$. Ordena por cinco comparaciones y devuelve el bloque en su orden original. La [implementación de contraste](../vida_forge/cut.py) usa ordenación de NumPy y comprueba directamente las condiciones del umbral. Puede elegir otro testigo al empatar. [El control de decisiones](../scripts/window_cut_audit.py) recalcula el daño sobre ese testigo y exige que la aceptación almacenada coincida. El código de coma flotante y la aritmética de máquina de Python no quedan formalmente verificados por la prueba en Lean.

[Registro de axiomas y huellas](../formal/decisions-axioms.txt) · [Verificador secuencial](../formal/verify_decisions.py). Trece comprobaciones de dependencias del núcleo de Lean 4.36.0 para las tres unidades. Las demostraciones usan un subconjunto de `propext`, `Classical.choice` y `Quot.sound`. No se detectaron pruebas incompletas.

### Elegir una pregunta

Para dos propuestas proyectadas $a,b$ que comparten el mismo original, el coste de una posición RGB es

$$R_j=\frac{1}{24}\sum_{c=1}^{3}\max_{x\in X(y_{jc})}
  \left(\|a_{jc}-x\|_2^2+\|b_{jc}-x\|_2^2\right).$$

El denominador cuenta dos propuestas, tres canales y cuatro muestras. Para cada canal se evalúan ambos errores sobre el **mismo** $x$. Separar los dos máximos permitiría cambiar la respuesta verdadera según la propuesta.

Al fijar la suma, la función es convexa y alcanza un máximo en un vértice. Si dos coordenadas estuvieran estrictamente entre los límites se podría mover una unidad entre ellas en ambos sentidos. Uno de los dos extremos del segmento conserva o mejora el máximo. Repitiendo esto solo queda una coordenada parcialmente llena. Las intensidades mayores se colocan donde $a_i+b_i$ es menor, por intercambio. Entre múltiplos consecutivos de $M$ la expresión es convexa en la suma restante. Basta comprobar $L,U$ y los múltiplos de $M$ que caigan entre ambos. Todos son enteros.

Sea $n$ el número de posiciones. Se entregan respuestas exactas para una máscara $Q$ de $k$ posiciones y se mantienen intactas las otras. Bajo independencia de las **restricciones** por posición y canal, pueden coexistir todos los máximos locales. Por tanto, el mayor MSE medio que aún se puede sufrir es

$$B(Q)=\frac{1}{n}\sum_{j\notin Q}R_j.$$

Cada consulta cuesta la misma cantidad. Si se ha elegido una posición de menor riesgo que otra omitida, intercambiarlas reduce o conserva $B$. Elegir los $k$ riesgos más altos minimiza esa cota. La demostración de [Lean 4.36.0](../formal/AskLargest.lean) cubre la suma de máximos alcanzables y la selección por umbral para numeradores naturales. Los tres teoremas se verificaron con `propext` y `Quot.sound`. El cálculo de los máximos locales, la ordenación de NumPy y el código de generación quedan fuera de esa formalización.

Es una decisión para el peor caso posible. El promedio de errores en fotografías depende de cuáles sean frecuentes. Una región uniforme de gris medio puede tener una cota grande y error observado muy pequeño. El modelo permite patrones extremos que son poco habituales en esas regiones. [Antecedentes y bibliografía](ROBUST-PRIOR.md).

### Controles antes del examen

- Para $M=1,2,3$ se enumeraron todas las parejas ordenadas de propuestas, todas las lecturas legales y todos sus originales compatibles. En **1 057 003** casos de pareja y lectura coincidieron el máximo de pérdida y el máximo de daño con [la implementación](../vida_forge/window_robust.py). Los dos contadores de discrepancias dieron cero.
- Sobre 200 escenas de ocho posiciones se probaron todas las **6 648** selecciones con el presupuesto elegido en cada escena. Ninguna consiguió una cota inferior a la selección por máximos. [Datos](../results/windows/finite-checks.json) · [Enumerador](../scripts/window_bruteforce.py).
- Una primera versión de la ordenación fallaba ante mapas externos de enteros sin signo al negar las puntuaciones. El ejemplo mínimo es `[0,1]` en ocho bits. Se corrigió el orden y se [añadió una prueba](../tests/test_window_robust.py). El cálculo de riesgo devuelve valores de coma flotante.

### Predicciones y costes

Se conserva la evaluación inicial G28 íntegra. El suplemento usa los mismos originales y propuestas, sin ajuste sobre el examen. Su predicción se selló antes de los controles nuevos y de consultar las generaciones. SHA-256 `546e4e2ca91d33454ca9fc7cfeb5e1bd780574f8d9e80c48c08dcbc2fb6b77e3`. La comparación principal corresponde a las 16 referencias fotográficas de Base protegida con dos semillas por referencia. Las cuatro cartas se informan aparte.

| Clave | Previsión |
| --- | --- |
| P1 | Coincidencia completa de la cota cuadrática con enumeración para $M=1,2,3$. |
| P2 | Ninguna selección con menor peor error en ≥100 escenas pequeñas por fuerza bruta. |
| P3 | La selección minimax igualará o reducirá la cota de cada alternativa primaria, pero preveo mayor MSE observado medio que al elegir por variación local. |
| P4 | Ninguna cuádrupla empeorará bajo la regla de daño certificado y al menos una empeorará al redondear sin ella. |
| P5 | La búsqueda adicional confirmará ≥36/40 estrellas desplazadas y como máximo una de 40 estrellas con 71 o 73 pares. |
| P6 | El filtro de simetría rechazará ≥38/40 copias giradas y aceptará ≥38/40 matrices independientes centradas. |

La política minimax se registra aparte. Utiliza las mismas 1 638 consultas por escena y **149 062 bits extra** que las seis políticas iniciales. Cada evaluación recibe solamente sus propias respuestas. No se toma la unión de las máscaras. Las comparaciones de P3 separan el error observado de la cota del error. Una cota menor no demuestra por sí sola que el generador haya mejorado.

```powershell
python -m scripts.window_bruteforce --out ../lab/finite-checks.json
python -m pytest -q tests/test_window_robust.py
python formal/verify_decisions.py
```

## English

The supplement certifies a proposed integer correction by maximizing the difference in squared error over every compatible four-sample original. The difference is affine. A nonpositive maximum certifies aggregate safety for one channel and block. Rejecting an update may leave the original estimate inconsistent with the measured sum.

For active acquisition we maximize the average squared error of two candidates against one shared original. At fixed sum a maximizer can be chosen with at most one nonsaturated coordinate. Order by increasing candidate sum and test the endpoints and the interior multiples of the intensity cap. With independent feasible sets, exact replacement and unit query cost, revealing the largest local risks minimizes the remaining worst-case error. The Lean files verify the additive selection theorem, the damage bound under a threshold witness and an explicit construction for all four-coordinate orders. Separate Python checks compare actual decisions with the witness conditions. Finite enumeration tests the numerical implementation. Realized photographic error may rank policies differently. The primary comparison is the protected Base model, averaged over two seeds per scene and sixteen external references. All policies pay for the same number of answers and mask bits.
