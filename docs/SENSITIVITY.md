# ¿Y si dos fotos del mismo autor se parecen?

[Ensayo registrado](WAVE-TEST.md) · [80 imágenes y sus licencias](../data/wave-commons.json) · [Tabla por foto](../results/digital/photos.csv) · [English](#english)

**Comprobación exploratoria posterior al examen.** La simulación de dos rondas superó el objetivo del 20 % según el procedimiento previsto. Al remuestrear créditos completos en lugar de fotos por categoría, el límite inferior quedó apenas por debajo de 20 %. El método digital conservó un margen mayor en ambas lecturas.

| Variante frente a bordes | Reducción | Intervalo por fotos, registrado | Intervalo por crédito, adicional |
|---|---:|---:|---:|
| Dos rondas simuladas | 23,076 % | 20,454 a 25,750 % | 19,994 a 26,255 % |
| Mensaje digital | 43,448 % | 39,482 a 48,252 % | 38,761 a 49,227 % |

El punto estimado siempre usa la misma tabla de fotos. La reducción es cien veces uno menos el cociente de los MSE medios. Son intervalos percentiles emparejados del 95 %. No son probabilidades de que el sistema funcione en la próxima foto.

## Qué cambia

El registro de G34 prescribe 100 000 sorteos de escenas con reemplazo dentro de ocho grupos de diez imágenes. Se mantienen juntos los errores de todos los métodos en una foto. G35 repite el conjunto y mantiene sus propias comparaciones. Ninguna de las 80 escenas activó la exclusión por similitud con los conjuntos anteriores. Una huella perceptual puede pasar por alto parentescos.

Los créditos normalizados de las imágenes forman 63 grupos. Cuarenta y seis aparecen una vez y diecisiete aparecen dos. El diagnóstico adicional toma 63 créditos con reemplazo y por cada uno repite juntas todas sus imágenes. El número de fotos por remuestra puede variar. Se suman los errores de cada procedimiento y se comparan sus totales en la misma remuestra. No se equiparan los pesos finales de autores con una y dos imágenes. Cambian a la vez la unidad de selección y la obligación de conservar diez escenas por categoría. Tampoco se presupone que una firma bibliográfica identifique de forma perfecta a una persona.

El primer cálculo alternativo usó 100 000 remuestras y dio un límite inferior de 19,978 % para dos rondas. La [repetición con otro algoritmo](../review/credit_recheck.py) utilizó dos millones y dio 19,99394 %. La variación del límite entre 20 bloques de simulación indica un error de Monte Carlo aproximado de 0,003 puntos en este último cálculo. Para decidir de qué lado del umbral queda la distribución discreta se hizo además un recuento acotado por enteros.

Como prueba adicional, remuestrear ocho categorías completas dio 18,73 a 27,41 % para la simulación y 36,59 a 50,94 % para la variante digital. Con solo ocho categorías este cálculo es descriptivo. Retirar una foto cada vez dejó los puntos estimados entre 22,03 y 23,93 % para dos rondas y entre 41,14 y 44,34 % para el mensaje digital.

## ¿Cambia por azar el último decimal?

Para cada imagen, $E$ es la suma de errores al cuadrado de bordes, $D$ la del código digital y $W_1,W_2,W_3$ las de las tres repeticiones de la simulación. Al comparar métodos se cancela el denominador común de 196 608 componentes por foto. Para que una remuestra reduzca el error **menos del 20 %** se necesita una suma estrictamente positiva de las marcas siguientes.

$$m_{\rm ondas}=5(W_1+W_2+W_3)-12E,\qquad m_{\rm digital}=5D-4E.$$

Se suman las marcas por crédito. Se quieren 63 extracciones independientes de crédito con reemplazo. Para limitar el tamaño del cálculo se sustituye cada marca entera $m$ por $q=\lfloor m/h\rfloor$. Si $Q$ es la suma de las 63 marcas reducidas, la suma real pertenece a $[hQ,h(Q+63))$. Por tanto, $Q>0$ garantiza el suceso, y $Q\le-63$ lo excluye.

[El verificador](../review/credit_bounds.py) inicia toda la masa en cero con $2^{56}$ unidades. En cada paso desplaza el histograma una vez por crédito y divide los acumulados entre 63 redondeando hacia abajo. Las celdas quedan por debajo o en la probabilidad verdadera por inducción. El acumulador es seguro porque $63\cdot2^{56}<2^{64}$. Toda masa descartada se suma al extremo superior. Las comparaciones finales usan enteros. Los decimales de la tabla solo presentan el resultado.

| Variante | Paso h | Cota inferior de la fracción bajo 20 % | Cota superior |
|---|---:|---:|---:|
| Dos rondas | 16 384 | 2,51925 % | 2,53165 % |
| Mensaje digital | 524 288 | 0 % | 0,000000000422 % |

El límite inferior de la primera fila es mayor que 2,5 %. Esto sitúa el percentil 2,5 de las dos rondas por debajo de la meta para este esquema de remuestreo. La cota de la segunda fila solo indica que la fracción es diminuta. No muestra que sea exactamente cero. Se trata de probabilidades **dentro del remuestreo por crédito de esta colección**, sin extrapolarlas a la naturaleza.

## Repetirlo sin fotos

```bash
python -m review.cluster_sensitivity
python -m review.credit_recheck
python -m review.credit_bounds
python -m pytest -q tests/test_credit_bounds.py
```

[Análisis inicial](../results/wave/sensitivity/clusters.json) · [Dos millones](../results/wave/sensitivity/replication.json) · [Cotas, incluidos numeradores y denominador](../results/wave/sensitivity/bounds.json)

## English

This exploratory analysis was added after opening the exam. The primary registered 95% paired percentile interval resamples 80 photos within eight categories. Two rounds reduce the ratio-of-means MSE by 23.076% against edges, with a registered interval of 20.454–25.750%. The digital method gives 43.448% with an interval of 39.482–48.252%.

As a sensitivity analysis, resample 63 normalized credits with replacement, carrying along every photo by each sampled credit. Forty-six credits have one image and seventeen have two. The photo count may vary. This analysis also drops the original fixed-category allocation. It does not isolate the cause of the difference or establish that a credit is an independent author. Two million draws yield 19.994–26.255% for the simulation and 38.761–49.227% for digital.

The integer check bounds the mass of credit resamples with a reduction strictly below 20%. For each credit, sum the appropriate integer scores in the equations above. Replace every score by its floor after division by a step h. The original sum lies in $[hQ,h(Q+63))$ for rounded sum Q. The verifier updates the discrete probability mass using integer arithmetic, rounding down after each draw and charging all discarded mass to the upper bound. It brackets the below-target mass between 2.51925% and 2.53165% for the simulation. The lower bound exceeds 2.5%, so this sensitivity result is genuinely below the target at the lower endpoint. This describes the specified resampling distribution, not a population-level failure probability. The original registered decision remains unchanged.
