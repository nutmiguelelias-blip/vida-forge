# ¿Qué peso hace falta cuando las dos lecturas tienen ruido?

[PDF en español](PESO-DOBLE.es.pdf) · [English PDF](PESO-DOBLE.en.pdf) · [Probar los empates](https://nutmiguelelias-blip.github.io/vida-forge/web/peso.html) · [Certificado numérico](../results/census/weights.json) · [Lemas en Lean](../formal/DualBand.lean) · [English](#english)

**Resultado del proyecto, con ayuda de cálculo finito.** Para cuatro intensidades de ocho bits, la suma y otra lectura lineal con pesos enteros no negativos, cada una con error independiente de hasta una unidad y sin saturación, el menor valor posible del peso más grande es **443 523**. La menor suma de los pesos es **446 979**. La única máscara ordenada que alcanza esta segunda marca es **(3, 1 146, 2 307, 443 523)**.

El [trabajo previo](RUIDO.md) ya tenía esa máscara y su inversor. Quedaba por comprobar si se podía mejorar. Aquí se combinan una reducción matemática, comprobaciones racionales y dos programas de enumeración. Las partes certificadas en Lean y las partes comprobadas por otros programas se detallan al final. Hace falta revisión externa para evaluar la prioridad y el argumento completo.

## Un ejemplo que se puede tocar

Al bajar el último peso a 443 522 se confunden dos bloques. Cada cifra de la última columna incluye las dos perturbaciones.

| Bloque en orden de lectura | Suma ideal | Lectura lineal ideal | Errores | Par recibido |
|---|---:|---:|---:|---:|
| 190, 0, 0, 1 | 191 | 444 092 | +1, −1 | (192, 444 091) |
| 0, 1, 192, 0 | 193 | 444 090 | −1, +1 | (192, 444 091) |

Con el peso 443 523, las lecturas lineales ideales se separan tres unidades. Ya no se tocan sus márgenes. Esto ilustra por qué importa una unidad en ese ejemplo. Demostrar el mínimo exige descartar también otras elecciones de los primeros tres pesos.

## 1. Qué significa poder distinguir

El dominio completo es $\{0,\ldots,255\}^4$. Las lecturas sin ruido son la suma y el producto escalar con la máscara. Permitimos todos los pares de errores enteros en $\{-1,0,1\}^2$. No asumimos probabilidades. Un empate es posible exactamente cuando hay una diferencia entera no nula $\Delta$ con

$$|\Delta_i|\le255,\qquad |\textstyle\sum_i\Delta_i|\le2,\qquad |(A,B,C,D)\cdot\Delta|\le2.$$

En efecto, las partes positiva y negativa de cualquier diferencia en esa caja son dos bloques legales. Los intervalos de longitud tres se intersecan en ambos ejes precisamente cuando las dos condiciones de distancia se cumplen. Para construir un testigo basta redondear hacia abajo el punto medio de cada par de lecturas ideales.

Podemos reordenar los píxeles junto con los pesos. Tomemos $0\le A\le B\le C\le D$ y escribamos $p=B-A,\ q=C-A,\ w=D-A$. Conservar $A$ es importante. La suma también tiene ruido. Restar un peso común puede cambiar la posibilidad de recuperación.

* Frente al bloque cero, una sola unidad en el primer píxel obliga a $A\ge3$. Intercambiar una unidad entre dos posiciones obliga a que cada salto sea al menos tres.
* Si solo los tres primeros píxeles varían y suman 255, hay $\binom{257}{2}=32\,896$ ternas. Sus lecturas deben quedar a distancia al menos tres en un intervalo de anchura $255q$. Así $q\ge387$. Con los tres últimos resulta $w-p\ge387$.
* La existencia de un diseño con $D=443\,523$ está [demostrada](../formal/conexiones/Rescate.lean) y cuenta con [inversor](../formal/conexiones/Inversor.lean). El [censo completo](CENSO.md) lo comprueba mediante otra implementación.

## 2. Lema de las tres capas

Sea $u=2b-255,\ v=2c-255$ para $0\le b,c\le255$. Las coordenadas centradas son impares. Elige un conjunto de ternas $(u,v,t)$ con $t\in\{-1,0,1\}$. Definimos

$$X=pu+qv+2At,\qquad Y=(w-p)u+(w-q)v-2Dt.$$

Si para cada terna $|X|,|Y|\le256w-3$ y la máscara distingue, el tamaño $m$ del conjunto cumple

$$\boxed{3m\le w}.$$

**Demostración.** Envía cada terna y cada entero $e=0,1,2$ al residuo de $pb+qc+At+e$ módulo $w$. Si dos residuos coinciden, llama $U,V,T,r$ a las diferencias de $b,c,t,e$. Entonces $h=(pU+qV+AT+r)/w$ es entero. Restando las dos expresiones de $X$ y dividiendo por dos obtenemos $|wh|\le256w-3+2=256w-1$. Con $Y$ resulta $|w(T-U-V+h)|\le256w-1$. Los enteros $h$ y $T-U-V+h$ están por tanto entre −255 y 255.

La diferencia $(T-U-V+h,U,V,-h)$ suma $T$ y su lectura lineal es $-r$. Las dos magnitudes son a lo sumo dos. La diferencia debe ser cero, lo que obliga a que también $r=0$. Todas las entradas coincidían. Quedan tres residuos distintos por terna en un círculo de $w$ posiciones. El [lema empaque](../formal/DualBand.lean) formaliza el argumento.

## 3. Cómo acotar la búsqueda del mayor peso

Supongamos $D=A+w\le443\,522$. Llamamos banda central a $|u+v|\le256$ con $u,v$ impares entre −255 y 255. Contiene 49 280 puntos. Comenzamos por $t=0$, para el que las proyecciones cumplen el lema por la separación mínima entre pesos. De ahí sale $w\ge147\,840$. Con las tres capas en el cuadrado $|u|,|v|\le249$ y la franja $|u+v|\le248$ sube a $420\,750$.

La banda central completa sirve para las tres capas si se satisfacen las dos condiciones siguientes. Se obtienen al maximizar las dos formas en los extremos de las filas.

$$X_{\rm ok}:\quad 255(w-q)+(w-p)\ge 2A+3,$$
$$Y_{\rm ok}:\quad 255p+q\ge 2D+3.$$

En ese caso $w\ge443\,520$. Como $A\ge3$ ya hay contradicción. Las filas de esta tabla son pasos sucesivos **dentro de la rama indicada**. Cada paso incorpora la cota obtenida en el anterior de su rama. Las cantidades se verifican de forma exacta en [dual_regions.py](../review/dual_regions.py).

| Rama y conjunto | Ternas | $3m$ |
|---|---:|---:|
| Inicial, central con $t=0$ | 49 280 | 147 840 |
| Inicial, cuadrado y franja reducidos | 140 250 | 420 750 |
| Ambas condiciones, banda central completa | 147 840 | 443 520 |
| Falla $X_{\rm ok}$, quitar $t(u+v)=256$ de la central | 147 584 | 442 752 |
| Falla $X_{\rm ok}$, quitar solo $tu=1,\ tv=255$ de la central | 147 838 | 443 514 |
| Falla $Y_{\rm ok}$ y $2q\ge w$, cuadrado $\lvert u\rvert,\lvert v\rvert\le249$ con $\lvert 2u+v\rvert\le500$ | 164 064 | 492 192 |
| Falla $Y_{\rm ok}$ y $2q<w$, banda desplazada sin las dos filas límite | 147 580 | 442 740 |
| Rama anterior, recuperar los puntos con $-tv\ge3$ | 147 834 | 443 502 |
| Rama anterior, recuperar los puntos con $-tv\ge1$ | 147 836 | 443 508 |
| Rama anterior si $q\ge3535$, añadir seis puntos | 147 842 | 443 526 |

La rama que falla en $X$ termina porque $w\ge443\,514$ implicaría $A\le8$, incompatible con $255(w-q)+(w-p)<2A+3$. En la otra rama, el cuadrado con $|2u+v|\le500$ ya excede toda la capacidad si $2q\ge w$.

Para $2q<w$ se usa $|u+v-2t|\le256$. Se quitan las filas $t(u+v)=-254$. En $t=-1$ la fila que regresa por partes es $u+v=254$. La otra se obtiene por reflexión de las tres coordenadas. Si $q\ge3535$, se añaden en $t=0$ los puntos $(3,255),(5,253),(7,251)$ y sus opuestos. El total vuelve a superar la capacidad.

**Cómo se validan los márgenes.** Las restricciones de una rama son desigualdades lineales en $(A,p,q,w)$. Una desigualdad entera estricta se convierte en no estricta con una unidad de margen antes de pasar a variables racionales. El dominio es acotado. Si no está vacío, toda forma lineal tiene su máximo en algún vértice. Se enumeran todas las intersecciones únicas de cuatro planos de frontera y se conservan las que cumplen cada desigualdad. La aritmética de fracciones evita decidir el borde con decimales. Para cada $u,t$ basta comprobar el menor y el mayor $v$ retenidos, porque $X$ e $Y$ son afines en $v$. El [registro](../results/census/weights.json) incluye vértices contados, margen mínimo por etapa y cardinalidades. El menor margen aceptado es exactamente tres.

## 4. Descarte finito

Tras las reducciones, basta cubrir una caja que incluso admite combinaciones descartadas antes.

$$3\le A\le14,\quad 443\,508\le w\le443\,522-A,\quad
387\le q\le3534,\quad 3\le p\le q-3.$$

Hay 78 parejas $(A,w)$ y 6 155 914 parejas $(p,q)$. Se representa una diferencia como

$$\Delta=(T+U+V-d,-U,-V,d),\qquad -2\le T\le2.$$

Para cada descarte basta encontrar una diferencia no nula en la caja de los píxeles que satisfaga $|pU+qV-wd-AT|\le2$. Las pruebas con $d=0,1,2$ bastan aquí porque al final no queda máscara. No se presupone que todos los empates tengan una de esas tres diferencias.

| Paso | Máscaras todavía sin descartar |
|---|---:|
| Caja inicial | 480 161 292 |
| Después de $d=0$ | 13 489 260 |
| Después de $d=1$ | 25 |
| Después de $d=2$ | 0 |

[NumPy](../review/dual_sieve.py) halla $V$ por división entera y usa indicadores de bits para descartar simultáneamente varias opciones de $A,w$. Para $U,d$ fijos, sustituir $w$ por 443 508 al calcular el cociente cambia el numerador como máximo en 22. Sumando el máximo $|AT|+2$ se llega a 52. Como $q\ge387$, el múltiplo más próximo de $q$ es único siempre que pueda haber colisión. La pertenencia se verifica con los valores efectivos de $A,w$.

[JavaScript](../review/dual_check.js) resuelve las congruencias mediante Euclides extendido. Si $q/\gcd(p,q)\le255$, la diferencia proporcional a $(q-p,-q,p,0)$ ya cabe al dividir por el máximo común divisor. En los otros casos resuelve $pU\equiv wd+AT+e\pmod q$ para $|e|\le2$ y comprueba las coordenadas. Los dos programas obtuvieron los mismos recuentos y la misma lista final de 25 máscaras. Cada una incluye un testigo concreto en el certificado. [Se pueden ver los dibujos y los empates](https://nutmiguelelias-blip.github.io/vida-forge/web/peso.html).

Esto descarta todo máximo menor que 443 523 bajo los supuestos indicados. La máscara de partida alcanza la cota.

## 5. Minimizar también la suma de los pesos

Una función lineal no negativa con suma de pesos $S=A+B+C+D$ ocupa un intervalo bruto de $255S+3$ niveles con los dos extremos del error incluidos. Puede haber huecos interiores sin uso. El intervalo es una restricción distinta del mayor coeficiente y del número de bits tras codificar.

La máscara conocida suma 446 979. Para igualarla o mejorarla imponemos $S\le446\,979$. Ya se ha demostrado $D\ge443\,523$. Por tanto $3A+p+q\le3456$. Como $q\ge387$ y $p\ge3$, resulta $A\le1022$.

### Otra proyección

Se deja en cero la diferencia del cuarto píxel. El [lema corto](../formal/DualBand.lean) empaqueta residuos de $pb+At+e$ módulo $q$. Para $u=2b-255$ basta verificar

$$|pu+2At|\le256q-3,\qquad |(q-p)u-2(q+A)t|\le256q-3.$$

La prueba repite la del apartado 2 con la diferencia $(T-U+h,U,-h,0)$. Cada punto $(u,t)$ consume tres posiciones.

* Para $|u|\le247$ en las tres capas, el miembro izquierdo más grande está acotado por $249q+2A\le256q-3$. Son 744 puntos. Así $q\ge2232$ y $A\le407$.
* Usamos ahora todos los impares de −255 a 255 y retiramos solo los dos puntos con $tu=-255$. Los dos miembros quedan por debajo o en $255q+2A\le256q-3$. Son 766 puntos. Así $q\ge2298$.

Estos pasos también se comprueban por proyecciones de vértices racionales. La zona restante es

$$2298\le q\le3444,\quad 3\le p\le3447-q,\quad
3\le A\le\left\lfloor\frac{3456-p-q}{3}\right\rfloor,$$

$$443\,523\le D\le446\,979-3A-p-q,\qquad w=D-A.$$

Aquí $A\le385$ y $255(p+q)+2A+2<2w$. Por tanto una diferencia con $|d|\ge2$ no puede satisfacer la condición de empate. Cambiar el signo de la diferencia permite considerar solo $d=0,1$.

| Etapa | Máscaras todavía sin descartar |
|---|---:|
| Zona de la suma de pesos | 24 249 415 200 |
| Después de $d=0$ | 230 177 438 |
| Después de $d=1$ | 1 |

Las 230 177 438 combinaciones intermedias corresponden a 1 037 628 ternas $(p,q,A)$ con varios valores posibles para $D$. Las cifras cuentan alternativas lógicas cubiertas por la comprobación. Se eliminan grupos enteros cuando el testigo es independiente del cuarto peso.

En [NumPy](../review/dual_span.py), para $d=0$ se calcula la diferencia con el múltiplo de $q$ más cercano a $-pU$. Es suficiente porque $2A+2<q/2$. Si $T\ne0$, el signo de $pU+qV$ debe coincidir con el de $T$, y se descartan los pesos $A$ que dejan los dos márgenes superpuestos. Para $d=1$ se usa una tabla de residuos alrededor de 443 523. El dato a comprobar es $D-443\,523+A(T-1)$, que está entre −1 155 y 1 149. Se añaden dos posiciones a cada lado. Como esa franja es más corta que $2q$, por cada $U$ basta probar dos valores consecutivos de $V$. Los indicadores permiten descartar muchos valores de $D$ de una vez.

La [segunda comprobación](../review/dual_span.js) usa las congruencias de la sección 4 para recorrer las máscaras que quedan. Ambas dan la misma lista unitaria. Ordenada de menor a mayor es

$$\boxed{(3,1146,2307,443523)}.$$

Por tanto, el menor intervalo lineal bruto con estos supuestos es **113 979 648 niveles**. La unicidad que acabamos de justificar corresponde a la **suma mínima**, salvo permutar los píxeles. No afirmamos que minimizar solo el máximo produzca una única máscara.

## 6. Qué significa y cómo refutarlo

Un dispositivo que use una suma y una segunda señal lineal con estas restricciones no puede rebajar el peso mayor por debajo de 443 523. Si solo importa el intervalo de valores y el instrumento puede calcular una función no lineal, el [índice circular](CENSO.md) requiere 100 662 528 niveles, un 11,68 % menos. Las dos opciones usan 27 bits para el segundo campo. La lectura exacta en 36 bits conjuntos se refiere al almacenamiento posterior a medir.

Para refutar cualquiera de los límites basta publicar una máscara entera no negativa con un máximo o una suma estrictamente menor, junto con un argumento verificable de que no existen empates. Una segunda máscara ordenada distinta con suma 446 979 y sin empates refutaría la unicidad. También se puede buscar un error en el paso de los residuos a una diferencia válida, en la cobertura por regiones o en las dos enumeraciones.

Afirmamos un resultado acotado al dominio indicado. Una máscara con signos, un sensor con saturación, errores probabilísticos no acotados, imágenes correlacionadas, mediciones adaptativas o una cámara real constituyen problemas diferentes. La prueba no valida un instrumento físico, no mide calidad visual y no usa los exámenes de fotografías.

### Comprobar cualquier máscara propuesta

El [buscador de empates](https://nutmiguelelias-blip.github.io/vida-forge/web/peso.html#probar) acepta cuatro pesos enteros no negativos de hasta $2^{32}-1$ en cualquier orden. Es un límite de la interfaz. Los límites óptimos del artículo se demuestran sin imponer ese máximo artificial. El programa ordena temporalmente los pesos y devuelve los píxeles en su posición inicial.

Tras excluir valores demasiado cercanos se tiene $q\ge6$. Al cambiar el orden de los dos bloques siempre podemos considerar $d\ge0$. Para cada $T=-2,\ldots,2$, $U=-255,\ldots,255$ y $d=0,\ldots,255$, el único candidato para la otra diferencia es

$V=\left\lfloor\frac{wd+AT-pU+2}{q}\right\rfloor.$

En efecto, el intervalo de cinco enteros alrededor de $wd+AT-pU$ admite como máximo un múltiplo de $q$. Si el múltiplo queda fuera, se descarta el candidato. El programa comprueba también que las cuatro diferencias están en rango, no son todas cero y permiten un empate. Para aprobar una máscara sin empates completa $5 \times 511 \times 256 = 654\,080$ ternas. Si halla una colisión puede detenerse y mostrar los dos bloques enseguida.

El [criterio aritmético](../formal/MaskWitness.lean) está probado en Lean. La [implementación de navegador](../web/peso-core.js) usa números enteros exactos dentro de los límites indicados. Se ha cotejado con la enumeración de las nueve observaciones por bloque en 600 máscaras de dominios pequeños, las 25 descartadas, permutaciones y los extremos de la interfaz. Estas pruebas no verifican formalmente el motor de JavaScript.

### Repetición

Desde la raíz del repositorio, con Python 3.11 o posterior, NumPy 2 y Node.js 22 o posterior, ejecuta los dos programas. La verificación rápida solo controla la geometría, el registro y los 25 testigos. Añade ambas opciones para volver a calcular las dos búsquedas con ambos métodos.

```bash
python -m review.dual_audit
python -m review.dual_audit --full --node
python -m pytest -q tests/test_double_bound.py
node review/dual_check.js
node review/dual_span.js
node --test tests/peso.test.js
```

Para reunir el código y las dos demostraciones interactivas sin depender de la web, ejecuta `python -m scripts.census_release --out ../vida-forge-peso.zip` desde una copia del repositorio. Extrae el ZIP completo y abre `01-peso.html` o `02-lecturas.html`.

Con Lean 4.36.0 se pueden reconstruir las dependencias en una carpeta temporal. El primer comando comprueba doce declaraciones básicas. El segundo examina el conjunto ampliado de 47, incluidas esas doce. El tercero comprueba las siete declaraciones adicionales del criterio del visor.

```bash
python formal/verify_archive.py lean --band
python formal/verify_boxes.py lean
python formal/verify_boxes.py lean --checker
```

* **Verificado en Lean.** El criterio necesario de diferencias, las separaciones unitarias, la cota triangular de 387, los dos lemas de empaquetado, las identidades auxiliares y el ejemplo que falla por una unidad. [Fuente](../formal/DualBand.lean) · [Axiomas](../formal/band-axioms.txt). La extensión [cuenta las filas y refleja las capas](../formal/BandTools.lean), [calcula las áreas discretas](../formal/BandRegions.lean), [prueba la reducción para el máximo](../formal/BandMaximum.lean) y [prueba la reducción para la suma](../formal/BandSum.lean). La [conclusión condicional](../formal/BandCertificate.lean) indica los dos resultados que faltaría certificar dentro de Lean, llamados PrimeraCriba y SegundaCriba. El [registro de 47 declaraciones](../formal/boxes-axioms.txt) no incluye axiomas de admisión. La construcción que alcanza el máximo usa las pruebas anteriores de [Rescate](../formal/conexiones/Rescate.lean) e [Inversor](../formal/conexiones/Inversor.lean).
* **Verificado por cálculo finito fuera de Lean.** Las dos enumeraciones que excluyen los pesos más baratos. La comprobación de vértices racionales proporciona además otro control de la misma reducción geométrica. Se ejecutaron en Windows los programas de [Python y Node](../review/dual_audit.py). La comprobación de Python se repitió en un entorno Linux de Codex Cloud. Los dos métodos de descarte comparten la reducción matemática. Una repetición en otra máquina comprueba la reproducción del cálculo y no sustituye una revisión científica independiente.

### Antecedentes

La relación entre códigos y conjuntos de Sidon está estudiada en [Kovačević, 2014](https://arxiv.org/abs/1409.5276). [Kovačević y Tan](https://arxiv.org/abs/1610.01341) usan empaquetados de símplices para obtener cotas sobre sumas. [Wei, Wang y Schwartz](https://arxiv.org/abs/2005.14519) estudian canales con errores de magnitud limitada. Estos antecedentes motivan comparaciones geométricas y modulares. Aquí se fija otra instancia concreta con cuatro bytes, una suma obligatoria y dos errores simétricos. No se establece prioridad mundial.

## English

[Interactive demonstration](https://nutmiguelelias-blip.github.io/vida-forge/web/peso.html#en) · [Reproducible data](../results/census/weights.json)

**Computer-assisted result.** The source is any ordered quadruple of 8-bit intensities. The first signal is their sum. The second is a linear form with nonnegative integer weights. Each signal receives its own additive integer error from −1 through +1, with no clipping. The minimum possible largest coefficient is **443,523**. The minimum sum of coefficients is **446,979**, attained only by the sorted mask **(3, 1146, 2307, 443523)** up to permutations. The latter claim concerns the sum objective. Its raw interval spans 113,979,648 levels including both extremes.

Reducing only the last weight by one makes blocks (190,0,0,1) and (0,1,192,0) indistinguishable at (192,444091). Ruling out other choices is the harder part. A valid mask excludes every nonzero difference with coordinates in [−255,255] whose ordinary and weighted sums are both within [−2,2]. Write the sorted mask as $(A,A+p,A+q,A+w)$. On a set of centered triples satisfying the two inequalities in Section 2, the residues $pb+qc+At+e$ modulo $w$ are all distinct. A collision would give a forbidden difference. Each triple therefore uses three positions. A second projection uses $pb+At+e$ modulo $q$ with the fourth difference set to zero.

The region checker evaluates exact rational vertices and layer endpoints. The first reduction leaves 480,161,292 masks. The difference tests leave 13,489,260, then 25, then zero. With the maximum bound in place, a separate search for a weight sum at most 446,979 covers 24,249,415,200 combinations, then 230,177,438, then one. NumPy processes groups of masks by offsets. JavaScript solves modular equations with the Euclidean algorithm. Both implement the same mathematical reduction. The published counts refer to logical candidates, including those rejected in groups.

The [interactive verifier](https://nutmiguelelias-blip.github.io/vida-forge/web/peso.html#en) accepts user-supplied nonnegative weights up to 4,294,967,295. After sorting and checking the gaps, it tests at most 654,080 triples. For each triple there is at most one possible remaining difference, since the gap of at least six exceeds the error window of five integers. A rejection includes both blocks and their additive errors. The [arithmetic criterion](../formal/MaskWitness.lean) is verified with `python formal/verify_boxes.py lean --checker`. The JavaScript implementation was also compared to direct enumeration on 600 smaller masks.

Run `python -m review.dual_audit --full --node` to repeat both searches. To build the two offline demos and verification kit run `python -m scripts.census_release --out ../vida-forge-peso.zip`. Lean also verifies both reductions to finite candidate regions. Run `python formal/verify_boxes.py lean` to check 47 declarations including the [conditional conclusion](../formal/BandCertificate.lean). The two residual searches are explicit hypotheses there. They are checked by the external programs. The rational vertex computation independently checks the geometric inequalities. This is a reproducible project result with no external peer review or priority claim. A distinct sorted mask with the same minimal sum and no collisions would refute uniqueness. A valid mask with a smaller largest coefficient or smaller sum would refute the corresponding minimum.
