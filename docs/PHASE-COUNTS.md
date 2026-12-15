# G33 · ¿Cuánta luz basta para una pista binaria?

Simulación artificial de conteos, sin hardware ni fotografías. Un sensor hipotético indica si la primera esquina es A o B. Las seis disposiciones de dos A = (200,40,120) y dos B = (40,200,120) tienen idéntica media 120. RGB o un JPG no proporcionan por sí mismos una fase óptica. El modelo admite una explicación clásica.

En 14 de cada 16 bloques sumamos a la media el patrón (81,−27,−27,−27) multiplicado por (1,−1,0) si estimamos A, o su negativo para B. Los dos restantes conservan la media. Sin abstención. El error cuadrático sumado sobre 12 valores es 51 200 en la media, 34 136 con signo correcto y 103 256 con signo erróneo, para cualquier disposición. El control conoce 1 638 bloques exactos y usa la media en los demás. Su MSE es 3840,10417. Es una referencia de error, sin presupuesto óptico especificado.

Para una probabilidad de error q, el objetivo en esperanza es

```
2048 × 51200 + 14336 × (34136 + 69120 q) ≤ 0.8 × 14746 × 51200
q ≤ 149/15120 ≈ 0.98545 %
```

Los dos contadores independientes tienen medias de Poisson [ηλ(1 ± V cos Δ) + B]/2. λ es la media incidente por consulta, η la eficiencia, B el fondo total y V el contraste. Gana el mayor conteo y los empates se sortean. La tabla da el primer λ entero que cumple el objetivo con η = 1, Δ = 0 y B = 0. El total esperado cubre 14 336 consultas.

| Contraste V | λ | Fotones totales | Empate | Error de signo | Reducción MSE |
|---|---:|---:|---:|---:|---:|
| 1 | 4 | 57 344 | 1,832 % | 0,916 % | 20,091 % |
| 0,8 | 8 | 114 688 | 0,765 % | 0,675 % | 20,408 % |
| 0,5 | 21 | 301 056 | 0,565 % | 0,923 % | 20,082 % |
| R/G clásico 2/3 | 11 | 157 696 | 0,860 % | 0,983 % | 20,003 % |

El control directo supone intensidades lineales R/G en razón 5 a 1 o 1 a 5, contando únicamente esos canales. A igual λ = 11, V = 1 obtiene 21,292 % frente al 20,003 % clásico. Cambia el contraste supuesto. Esto no demuestra ventaja cuántica. Para V = 0,8, por separado, perder la mitad de la luz exige λ = 15, un desfase de 60° exige 33 y dos cuentas de fondo en media exigen 10. Sin luz, con V = 0 o con fase oculta sorteada entre 0 y π por consulta, q = 1/2 y el MSE empeora 44,33 %. El empate sin luz es seguro. La fase oculta puede producir conteos muy desiguales y aun así no dar pista alguna.

Posiciones y orden públicos fijos. Cada grupo empaqueta 14 signos en un índice j de 0 a 16 383. Se envía 3j+1 con error entero de hasta ±1 una vez por campo de 16 bits y se divide por tres redondeando hacia abajo. Los 1024 paquetes usan 14 336 bits útiles y 2048 bits adicionales de protección y espacio sobrante, 2048 bytes en total. Sin cabeceras ni peticiones. La protección conserva el signo medido, incluso si el sensor se equivocó.

Se suman probabilidades condicionando al total y usando una binomial, y también multiplicando las dos distribuciones independientes. Ambas truncaciones omiten como máximo la probabilidad de total ≥ 129. Para media ≤ 40, la cota de Chernoff exp(−40)(40e/129)^129 es menor que 1,13 × 10⁻²⁷, sin contar redondeo. La discrepancia máxima observada en los barridos fue 1,12 × 10⁻¹⁶ o menos. Son esperanzas del modelo, sin garantía para una realización ni para fotos reales.

## English

This synthetic test asks how often a sensor may misidentify the first corner of a two-colour block. The expected MSE falls by at least 20% against 1,638 exact blocks when sign error stays at or below 149/15120. The table shows contrast, minimum integer mean incident photons per query, expected total photons, tie probability, sign error and MSE reduction. Independent Poisson counters use random tie breaking. Two probability sums cross-check the result. The direct classical red/green control assumes linear 5-to-1 intensities. At equal mean 11, it reaches 20.003% versus 21.292% for hypothetical perfect contrast. An unknown fair phase flip destroys all sign information. A protected 16-bit integer carries 14 decisions with one bounded ±1 error per packet, totalling 2048 bytes. No real optics, phase recovery from JPEG, quantum advantage or natural-image improvement is established.

## Reproducción / Reproduction

```sh
python -B -X utf8 scripts/phase_counts.py
python -B -X utf8 tests/test_phase_counts.py
```

[Resultados completos / Full results](../results/sequence/phase.json)

## Referencias del modelo

La [guía de IBM sobre observables](https://quantum.cloud.ibm.com/docs/en/qiskit/specify-observables-pauli) explica el papel de la base elegida. [Hamamatsu](https://camera.hamamatsu.com/us/en/learn/technical_information/thechnical_guide/photon_shot_noise.html) describe las fluctuaciones de conteo. Las dos salidas con visibilidad y desfase aquí son un supuesto del simulador. Las fuentes no validan este experimento ni lo convierten en medición cuántica.
