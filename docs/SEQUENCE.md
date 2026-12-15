# G33 · La pregunta siguiente depende de la respuesta anterior

**¿Sirve cambiar dónde mirar mientras llegan las respuestas?** En [el juego de cuatro casillas](SIX-STATES.md) podemos comprobarlo sin fotos. Aquí se fija cómo probarlo en imágenes nuevas. [Predicciones anteriores a la medida](../results/sequence/prediction.md) · [control cromático](../results/sequence/chroma.json) · [cuentas de luz](PHASE-COUNTS.md).

Imagina que cuatro casillas suman 100. Mover diez unidades de izquierda a derecha o al revés puede dar exactamente 100. Volver a leer ese 100 deja intacta la duda. Preguntar si hay más a la derecha la puede resolver. Solo es posible si alguien conserva el original o si hay un sensor que pueda dar otra lectura. Un archivo degradado por sí solo no ofrece nuevas observaciones.

## Qué se decide antes de consultar al emisor

Estudio exploratorio en CPU. Se fijan las nueve predicciones, luego estos programas y la huella de entrada, después las respuestas y las reconstrucciones, y por último se abre la evaluación. Se publican las huellas y al cierre se revela la semilla de simulación. La separación de procesos, rutas y tiempos facilita una auditoría. No equivale a un examen administrado por un tercero.

* Ajuste único con las [siete imágenes de desarrollo](../data/manifest.json) de scikit-image. Verificación previa en cuatro originales de GB82 ya usados, por identificador ascendente. [En esos cuatro](../results/sequence/validation.json) el plan adaptativo emparejado promedió 87,8232 frente a 87,9405 del mejor fijo emparejado. En pasto perdió. El control de compatibilidad tras redondear se añadió al registro sin cambiar la política. Las pruebas con material conocido no cuentan para las hipótesis P5 a P9.
* Veinte [recursos CC0 del Smithsonian](../data/sequence-sources.json), cuatro por búsqueda en cestas, minerales, cuencos, colchas y teteras. Las búsquedas agrupan registros, sin garantizar que todos representen exactamente el objeto buscado. El titular y la autoría se conservan por recurso. Se excluyen identificadores, imágenes y duplicados conocidos antes de ver los errores. Se comprueban las miniaturas frente a los anteriores exámenes reservados solo después de su apertura. Si entonces aparece una posible copia, se conserva el resultado completo, se recalcula sin ella y se informa el cambio.
* Un recorte central RGB de 256 × 256 por original, filtro Lanczos. La unidad de análisis es la foto. Para cada uno de los 16 384 bloques de 2 × 2 y cada canal, se transmite la suma más un error entero uniforme entre −1, 0 y 1, sin recorte. Cada primera lectura ocupa 10 bits, 491 520 bits en total. Es un sensor digital simulado. Cada estrategia recibe exactamente el mismo registro. Ningún modelo examina los originales para decidir qué preguntar.
* Cuatro brazos comparan el contexto del predictor con las mismas respuestas de los controles históricos. Solo el emisor de las pistas de G32 y el oráculo que calcula respuestas tienen acceso al original durante el intercambio. El receptor ejecuta su propia copia a partir del buzón y de los mensajes. Las huellas de pregunta, salida y varianza sirven exclusivamente para cotejar lo ya calculado. Se exige igualdad exacta.

## De una suma a una pregunta

Sean $x$ los 12 valores RGB de un bloque y $M$ las tres sumas. Con $Md=0$, las propuestas $p+d$ y $p-d$ son indistinguibles por suma si caben en la caja de color. Si la probabilidad de una lectura es idéntica bajo dos propuestas, su razón de probabilidades posteriores permanece igual. Eso vale también para repetir una medición con ruido fresco que tenga idéntica distribución bajo las dos hipótesis. En el experimento `same_sum` relee el registro digital existente, que ya conoce el receptor.

1. Un predictor lineal obtiene el detalle de las diferencias entre ocho sumas vecinas y la central por canal. Se ajusta por mínimos cuadrados con penalización $0,001\,\mathrm{tr}(X^TX)/24$, mínimo 1. Se redondean los coeficientes a pasos de $2^{-16}$. Se proyecta la predicción entera al conjunto compatible con las sumas.
2. El catálogo guarda las discrepancias con los originales de desarrollo. Se eligen los 16 vecinos más próximos con ocho gradientes de intensidad y cuatro contrastes cromáticos. La última coordenada desempata por índice de forma determinista. Se recorta cada residuo para que ambas direcciones sean admisibles con suma cero. Con pareja se usan los ocho próximos y sus opuestos. Sin pareja se usan los dieciséis próximos. Los dos métodos asignan peso inicial 1/16 a cada entrada, incluidas repeticiones. Cambia también la cantidad de vecinos diferentes. Esto no aísla por completo el efecto de la simetría.
3. Una consulta binaria compara $\langle a,x\rangle$ con un entero. Se prueban los productos de cuatro contrastes espaciales y cuatro direcciones RGB. Se enumeran los puntos medios entre valores distintos de los candidatos vivos, redondeados hacia arriba. La comparación física simulada es exacta. El ruido afecta al entero que transporta el resultado.
4. Para una pregunta con respuestas de tamaños $k$ y $n-k$, y medias condicionales $m_1,m_0$, la reducción esperada del error cuadrático sumado es

$$G=\frac{k(n-k)}{n^2}\lVert m_1-m_0\rVert^2.$$

Se deduce descomponiendo la variación total en variación dentro de cada respuesta y variación entre sus medias. Se escoge el máximo de $G$ por coste. Todos los lugares dentro de un paquete tienen el mismo coste. Se actualiza el soporte tras el paquete según la verosimilitud binaria 0 o 1. Si ninguna pregunta separa, el lugar queda sin consultar. El orden del índice resuelve empates. La media de lo que queda se proyecta a RGB entero compatible con la primera suma.

5. El indicador de ambigüedad es la variación cuadrática interna antes del redondeo. Cero puede significar que se agotó una biblioteca equivocada. Se cuentan los bloques que dicen cero y se equivocan, los bits incompatibles tras redondear y los casos en que dos respuestas fijas no dejan ningún candidato común. En ese último caso se guarda la primera respuesta y se declara el conflicto. El error principal incluye todas las posiciones, incluso al abstenerse. La curva de cobertura ordena por dispersión creciente y desempata por posición.

## Qué cuesta

Cada política dispone de su propio canal. No se suman preguntas de dos métodos ni se elige el resultado por foto a posteriori. Aquí «un bit» es el **promedio adicional por bloque de cuatro píxeles**, sobre la misma primera lectura de 30 bits por bloque.

| Método | Envío adicional | Qué recibe |
| --- | ---: | --- |
| `mean`, `prior`, `plain_prior` | 0 | Media compatible, contexto o media del catálogo sin pareja |
| `same_sum`, `repeat` | 2 048 B | Paridad ya conocida o repetición de la misma pregunta más valiosa |
| `random` | 2 048 B | Posiciones informativas en orden aleatorio, con su mejor corte |
| `fixed_one`, `plain_one` | 2 048 B | Mejores cortes, máximo uno por posición |
| `fixed_two`, `plain_two` | 2 048 B | Primer corte y mejor segundo corte planeado antes de la primera respuesta, según el reparto de presupuesto |
| **`adaptive`**, `plain_adaptive` | 2 048 B | Actualiza la siguiente tanda con lo que aprendió en las anteriores |
| `paid` | 2 030 B | Mismo método con retorno explícito, 462 preguntas |
| `group`, `sparse`, `packet` | 2 048 B | Tres [canales G32](RATES.md) protegidos con un bit medio |
| `ideal` | 2 048 B | Etiquetas individuales sin ruido, otra hipótesis de canal |
| `edge` | 18 633 B | 1 638 posiciones exactas mediante máscara y tres enteros de 27 bits |
| `ctx_…` | Igual a su control | Misma recepción histórica, con el predictor de contexto en el receptor |

El plan de dos preguntas optimiza globalmente cuántos lugares reciben cero, una o dos dentro del menú descrito. Primero optimiza un corte y luego su continuación fija. No busca todas las parejas de cortes ni todas las políticas posibles. Se contrasta el reparto con enumeración exhaustiva en menús pequeños.

El canal compartido permite 1 024 enteros de 16 bits. El índice de 14 respuestas $j$ se envía como $3j+1+\epsilon$, donde $\epsilon\in\{-1,0,1\}$ por entero. Dividir entre tres y tomar el suelo recupera $j$. Los rellenos son cero. Quedan hasta 14 336 comparaciones y 1 024 rondas adaptativas. El receptor y el emisor deducen las preguntas del mismo buzón, catálogo, reglas e historial ya recuperado. Es una hipótesis de sincronización y cálculo en ambos lados. Se registran tiempos de simulación y reproducción. No se miden energía, red, latencia del hardware ni fotos en movimiento. El primer dato ya existe en ambos extremos.

En `paid` cada pregunta ocupa 14 bits de posición, 4 de eje y 14 de umbral. Su protección ante error entero requiere 34 bits. Cada ronda cuesta $14\times34+16=492$ bits. Caben 33 rondas completas. Las 462 direcciones consumen 15 708 bits más cuatro de alineación. Las respuestas ocupan 528. Se usan 16 240 bits físicos, sobran 144. El receptor limitado reproduce la misma salida que el prefijo correspondiente sin leer el resto de respuestas. Esta es una codificación explícita concreta. Puede haber otras más económicas.

## Regla de decisión

Se compara el MSE de RGB8 por foto completa. Para $A$ frente a $B$ se publica $100(1-\bar A/\bar B)$ junto con la diferencia de medias, los fallos y las victorias. El candidato registrado sigue siendo `adaptive` incluso si otra variante es mejor. Se toma el mínimo de las medias de los controles por familia, nunca el promedio de los mejores por foto. Se repite la selección dentro de cada una de las 20 000 remuestras pareadas por foto dentro de grupo, semilla 331921. Se muestran los percentiles 2,5 y 97,5. Es una aproximación con solo cuatro escenas por grupo.

Se calcula además una banda simultánea aproximada para todas las comparaciones al mismo techo, incluyendo los controles que gastan menos, con el percentil 95 del máximo de desviaciones absolutas de las reducciones remuestreadas. Se excluyen los dos controles caros de bordes y la vía sin ruido. Solo se admite una mejor marca interna si la menor reducción individual menos esa anchura supera cero. El contraste del 20 % frente a bordes es distinto. Ni el modelo óptico ni [el juego con transiciones](SIX-STATES.md) se agregan a las fotos.

## Reproducción

Desde la raíz de Forge, con las dependencias del estudio y las fuentes fuera de Git. Para una reproducción idéntica, añade `--replay` con la semilla de `results/sequence/audit.json` al comando de preparación. Sin ella empieza otro ensayo. Los identificadores de la escena son opacos y las sumas se verifican al leerlas. Las versiones de Python, NumPy, SciPy y Pillow quedan en los costes. Usa un hilo BLAS.

```powershell
$env:OPENBLAS_NUM_THREADS="1"
$env:MKL_NUM_THREADS="1"
$env:OMP_NUM_THREADS="1"
python -m scripts.fetch_data --dest ../lab/data --split all
python -m scripts.seq_validation --training ../lab/data --out ../lab/validation.json
python -m scripts.seq_exam --data ../lab/sequence-input --download --exam ../lab/seq-exam
$h = (Get-FileHash ../lab/seq-exam/commitment.json).Hash.ToLowerInvariant()
python -m scripts.seq_run send --training ../lab/data --exam ../lab/seq-exam --messages ../lab/seq-messages --commitment $h
$h = (Get-FileHash ../lab/seq-messages/messages.json).Hash.ToLowerInvariant()
python -m scripts.seq_run receive --training ../lab/data --inbox ../lab/seq-exam/inbox --messages ../lab/seq-messages --out ../lab/seq-output --receipt $h
$h = (Get-FileHash ../lab/seq-output/predictions.json).Hash.ToLowerInvariant()
python -m scripts.seq_score --exam ../lab/seq-exam --messages ../lab/seq-messages --predictions ../lab/seq-output --out ../lab/seq-scores --lock $h
```

## Antecedentes y alcance

La selección de mediciones por incertidumbre y el diseño experimental tienen antecedentes. Véanse [diseño bayesiano óptimo](https://arxiv.org/abs/1408.6323), [muestreo activo de resonancia magnética](https://arxiv.org/abs/2007.10469) y [recuperación con error de observación](https://arxiv.org/abs/2004.00192). Aquí se investiga una combinación reproducible de preguntas discretas, presupuestos y controles de daño. No se reclama prioridad ni una ventaja cuántica.

**English.** G33 tests a paired local hypothesis bank against fixed and adaptive sensing, including policies without sign pairing and prior one-bit methods. Each image is a separate sampling unit. The test uses twenty different CC0 museum records, a common 30-bit noisy sum per RGB quad and at most one extra physical bit per quad on average for the main comparisons. The principal policy makes up to 14,336 binary comparisons in 1,024 rounds, assuming a shared digital history. Explicit reverse communication reduces that count to 462. Lower dispersion in the catalogue does not certify correctness. The registered endpoint compares mean squared RGB errors with a stratified paired bootstrap and simultaneous sensitivity analysis. No physical sensor, quantum hardware or generative training is involved.
