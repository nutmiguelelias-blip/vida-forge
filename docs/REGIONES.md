# Certificados para cualquier margen de ruido en cuatro alfabetos

[Teorema previo](MEDICIONES.md) · [Generador](../scripts/continuous.py) · [Comprobador con fracciones](../review/regions.py) · [Árboles](../results/continuous.json) · [English](#english)

## Qué se añadió

La nota previa dejó una diferencia entre las cotas cuando $M\equiv1\bmod4$ y $M\ge5$. Para cuatro de estos valores resolvemos ahora el problema para todo entero $e\ge0$ mediante certificados finitos. La suma sigue siendo exacta y solo la segunda lectura lleva ruido acotado por e.

| M | Niveles | T | Coste mínimo para cualquier e | Nodos de exclusión |
|---:|---:|---:|---:|---:|
| 5 | 6 | 32 | $32(2e+1)$ | 558 |
| 9 | 10 | 82 | $82(2e+1)$ | 9 452 |
| 13 | 14 | 156 | $156(2e+1)$ | 64 843 |
| 17 | 18 | 254 | $254(2e+1)$ | 282 075 |

El cálculo fija M y cubre todos los radios e. Para otros valores de esta clase no afirmamos aquí la misma igualdad.

## Reducción a un triángulo

Sea $g=2e+1$. Si una máscara ordenada $(0,p,q,W)$ con máximo $W<gT$ sirviera, al multiplicar los pesos por $T/W$ tendríamos una máscara **real** $(0,X,Y,T)$ con distancias estrictamente mayores que uno entre centros de bloques distintos de igual suma.

Tenemos $0<X<Y<T$. Podemos exigir $X+Y<T$ por reflexión y reordenación. La igualdad ya confundiría los pares interior y exterior. Basta examinar el triángulo cerrado de vértices $(0,0)$, $(T/2,T/2)$ y $(0,T)$.

Para toda diferencia no nula $(-b-c-d,b,c,d)$ de magnitudes ≤ M exigimos

$$ |bX+cY+dT|>1. $$

Las partes positiva y negativa son dos bloques válidos. Elegir una diferencia descarta una banda cerrada del triángulo y deja como máximo dos regiones convexas. Cualquier respuesta admisible debe estar en una de esas dos regiones.

## Qué demuestra un árbol vacío

El generador escoge un punto interior con coordenadas racionales y encuentra una banda que lo contiene. Repite en los dos lados. Guarda únicamente los tres coeficientes de la diferencia de cada nodo, en recorrido prefijo con el lado positivo primero. Las coordenadas se calculan con enteros homogéneos. La búsqueda puede reducir a diferencias primitivas, porque un múltiplo entero no nulo de un valor de magnitud mayor que uno vuelve a cumplir la desigualdad.

El programa de revisión usa `fractions.Fraction`, sin importar código del generador. Comienza con el triángulo íntegro. Cada nodo se valida como diferencia legal, con los cuatro módulos comprobados. Se interseca el polígono con ambos semiplanos. Un lado se descarta únicamente si ningún vértice tiene valor estrictamente positivo en la desigualdad correspondiente. Una función afín alcanza su máximo sobre un polígono convexo en algún vértice. Si un lado tiene interior, conservar su cierre puede incluir puntos de la frontera, pero nunca elimina una solución estricta. Al agotar el registro no debe quedar ningún polígono pendiente. Se comprueban además integridad de bytes, longitud y profundidad.

Así, un certificado que agota el árbol excluye la máscara real normalizada y, por tanto, toda mejora sobre $gT$. La [construcción explícita](MEDICIONES.md#3-construcción-y-decodificación) alcanza $gT$. El argumento incluye las dos direcciones.

## Controles y repetición

- Para M=1, T=4 se agotaron tres nodos. Con T=5 hay una opción estricta en $(5/4,10/4)$.
- Para M=5, T=33 existe una opción estricta en $(33/32,198/32)$. El comprobador prueba directamente todas sus diferencias. Esto detecta un verificador que siempre rechace.
- Huella de las seis predicciones locales, incluidas las de control, antes de calcular los árboles. `be328048901268146f8c0ce96111704c171584e6b8cc569a8331bab1841bd9ae`. Los resultados previos con unos pocos valores de e ya se conocían.

```powershell
python review/regions.py results/continuous.json
python -m scripts.continuous --out ../regiones.json
python review/regions.py ../regiones.json
```

La comprobación es un cálculo con aritmética exacta, separado de las pruebas en Lean. Los dos programas fueron escritos en la misma sesión. Hace falta revisión externa de los argumentos y de la implementación. El margen de error aquí es sobre enteros, sin saturación y con una primera suma perfecta.

## English

For each listed alphabet, the minimum largest weight is T times $2e+1$ for **every nonnegative integer radius e on the second reading**. This is a finite computational certificate over a real two-dimensional relaxation. It does not extrapolate to all larger exceptional alphabets.

A smaller maximum W would yield weights $(0,X,Y,T)$ after rescaling by $T/W$, with every same-sum difference separated by strictly more than one. Reflection and reordering reduce the search to the triangle above. Each certified difference removes a closed strip where $|bX+cY+dT|\le1$. The independent code path validates all four difference coordinates and clips the polygon by both possible half-planes using rational arithmetic. A side is discarded only if the affine constraint is nonpositive at every vertex. When no region remains there is no strict solution. The scaled coprime construction attains the matching bound.

The verifier uses the Python standard library. The search and checker share authorship. They are separate implementations, not independent peer review or a Lean proof of the larger claim. The T=5 and T=33 controls retain feasible open regions.
