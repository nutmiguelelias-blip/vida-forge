# Dos mediciones de cuatro píxeles enteros

**Nota matemática de VIDA Forge** · 15 de diciembre de 2026 · [Código](../vida_forge/coded.py) · [Controles](../tests/test_probes.py) · [English](MEASUREMENTS.md)

## 1. Pregunta y resultado

Una cámara ideal lee la suma exacta $s=a+b+c+d$ de un bloque. Queremos que otra lectura distinga todos los originales compatibles. Cada píxel es un entero de 0 a $M$, con $M≥1$. Se eligen cuatro pesos enteros no negativos **antes** de recibir el bloque. Solo la lectura adicional tiene error entero $η$ con $|η|≤e$. No hay saturación. El coste $W$ es el mayor peso. El instrumento devuelve

$$ (s, y) = (a+b+c+d, w_1a+w_2b+w_3c+w_4d+η). $$

Se exige reconstrucción correcta para todos los originales y perturbaciones permitidas. Restar a cada peso el mínimo solo traslada la segunda lectura por un múltiplo conocido de $s$. Podemos permutar píxeles. Dos pesos iguales confunden dos bloques con un solo 1, así que escribiremos los pesos normalizados como $(0,p,q,W)$ con $0<p<q<W$.

**Teorema.** Escribamos $n=M+1$, $g=2e+1$ y $L=n^2-\lfloor M^2/4\rfloor$. Denotemos por $F(M,e)$ el mínimo coste. Entonces

$$F(M,0)=L+2\,\mathbf{1}_{M≥5,\ M\equiv1\pmod 4},\qquad
gL\le F(M,e)\le gF(M,0).$$

Si $M$ es par, $M=1$ o $M+1$ es múltiplo de cuatro, los dos extremos de la segunda desigualdad coinciden. La fórmula exacta con ruido en la clase restante no queda establecida por este argumento.

| Máximo por píxel | Suma exacta y sin otro ruido | Pesos suficientes en orden de lectura |
|---:|---:|---|
| 1 | 4 | 0, 1, 2, 4 |
| 2 | 8 | 0, 1, 3, 8 |
| 3 | 14 | 0, 1, 4, 14 |
| 4 | 21 | 0, 2, 5, 21 |
| 5 | 32 | 0, 1, 6, 32 |
| 6 | 40 | 0, 3, 7, 40 |
| 7 | 52 | 0, 3, 8, 52 |
| 255 | **49 280** | **0, 127, 256, 49 280** |

Al permitir $e=1$ en la segunda lectura de ocho bits se multiplican los pesos por tres y el coste óptimo es **147 840**. Es una medida de rango de coeficientes. En el caso sin ruido la segunda lectura puede alcanzar 12 664 065, que necesita 24 bits, y la suma requiere 10 bits. Juntas ocupan hasta 34 bits de ancho fijo para un bloque de 32. No se obtiene compresión universal.

## 2. La separación necesaria

Los valores centrales de la segunda lectura de dos originales distintos con la misma suma deben distar al menos $g$. En caso contrario sus intervalos enteros de radio $e$ se cortan. Esto también basta para distinguirlos. En particular, las cuatro entradas unitarias exigen distancias de al menos $g$ entre pesos.

Consideremos dos posiciones $b,c$ y una diferencia entera $B,C$ entre dos pares. Si existe un entero $t$ con

$$ |pB+qC-Wt|<g,\quad |B|,|C|,|t|,|B+C-t|\le M, $$

una diferencia de bloques es $(t-B-C,B,C,-t)$. Sus partes positiva y negativa son originales admisibles con la misma suma. Si la diferencia es no nula, sus intervalos se solapan. Esta observación permite producir un contraejemplo concreto sin buscar por las cuatro coordenadas.

**Lema de la banda.** Si los dos pares difieren en no más de $M$ por coordenada y $|B+C|≤M+1$, los residuos $pb+qc$ módulo $W$ de pares distintos deben estar separados al menos $g$ en el círculo de longitud $W$.

*Prueba.* En caso de separación menor, tomemos $t$ como arriba. Si $|B+C|≤M$, tanto $(pB+qC)/W$ como $B+C-(pB+qC)/W$ están entre los extremos de $0,B,C,B+C$. En efecto, son funciones lineales en dos coeficientes de $[0,1]$ y esos cuatro números son los valores en los vértices. Ambos números están en $[-M,M]$. Como $g≤W$, el entero cercano en cada caso dista estrictamente menos de 1 y también está dentro del intervalo.

Queda la capa adicional. Cambiando los signos si hace falta se tiene $B+C=M+1=n$. Luego $B,C≥1$. Los pesos interiores están entre $g$ y $W-g$, así que $gn≤pB+qC≤(W-g)n$. Por tanto $1≤t≤n-1$ y $1≤n-t≤n-1$. En ambos casos están satisfechas todas las cotas para producir la colisión. Esto contradice la identificación. □

Tomemos el cuadrado de pares $0≤b,c<n$ y la banda $h≤b+c≤h+n$, con $h=\lfloor(M-1)/2\rfloor$. Se eliminan dos triángulos de lados discretos $h$ y $M-1-h$. Sus tamaños suman $\lfloor M^2/4\rfloor$, como se comprueba separando las paridades de $M$. Quedan exactamente $L$ puntos. Por el lema, al recorrer sus residuos en orden circular, cada salto es al menos $g$. La suma de saltos es $W$, luego $W≥gL$.

## 3. Construcción y decodificación

Elijamos el mayor $p≤n/2$ coprimo con $n$, y usemos $(0,p,n,Q)$ con $Q=n^2-p(M-p)$. Al multiplicar todos los pesos por $g$, la lectura sin ruido en unidades originales se obtiene por división entera, $z=\lfloor(y+e)/g\rfloor$.

Demostremos que la construcción sin ruido identifica cada bloque. El caso $n=2$ se ve en los seis pares, de valores 1 a 6, las cuatro posiciones individuales y sus complementos. Para $n>2$ tenemos $p≤M/2$. Si dos bloques comparten ambas lecturas, llamemos $A,B,C,D$ a las diferencias de sus píxeles. Si $D=0$, $pB+nC=0$ implica que $n$ divide a $B$. Su magnitud es menor que $n$, por lo que $B=C=A=0$.

Si $D$ no es cero, tomemos el signo que lo hace positivo. Sea $r=-B$, $t=-C$. Se cumple $QD=pr+nt$, $r+t≤M+D$, $|r|,|t|≤M$. Por tanto

$$ QD \le p(M+D)+(n-p)M = nM+pD. $$

Dado que $Q-p=n^2-p(n-p)≥3n^2/4$, se excluye $D≥2$. Si $D=1$, reducir módulo $n$ y cancelar $p$ obliga a $r\equiv p+1\pmod n$. Si $r≥p+1$, usando $r+t≤n$, se obtiene $pr+nt≤n^2-(n-p)(p+1)=Q-n$. Si $r≤p+1-n$, usando $t≤n-1$ se obtiene la misma cota. Ambas contradicen $pr+nt=Q$. □

Para $n$ impar, $p=(n-1)/2$. Para $n=2k$ con $k$ par, $p=k-1$. Para $k$ impar mayor que uno, $p=k-2$ pues $\gcd(k-2,2k)=\gcd(k-2,4)=1$, mientras $k-1$ es par. Para $n=2$, $p=1$. Sustituir da $Q=L$ salvo cuando $k≥3$ es impar, donde $Q=L+2$.

**Inversor.** La desigualdad

$$ -pM ≤ z-ps-(Q-p)d ≤ (n-p)M $$

deja como máximo dos enteros posibles para $d$ porque $2(Q-p)>nM$. Para cada uno se toma $b=p^{-1}(z-Qd)\bmod n$, $c=(z-Qd-pb)/n$ y $a=s-b-c-d$. Se devuelve el único bloque en rango o un error si ninguno lo está. Con el inverso modular precalculado, el número de operaciones aritméticas por bloque está acotado por una constante. El coste de operar sobre enteros de longitud creciente sí depende de $M$.

## 4. Por qué faltan dos unidades en la clase excepcional sin ruido

Sea $n=2k$, con $k≥3$ impar, y $L=3k^2+k$. Supongamos que hay una máscara admisible sin ruido con $W≤L+1$. La cota anterior obliga a $W$ igual a $L$ o $L+1$. Podemos suponer $\gcd(p,q,W)=1$, pues de lo contrario dividir los tres enteros daría un coste menor que $L$ manteniendo la identificación.

Ampliemos el cuadrado a un rectángulo de pares $0≤b≤n$, $0≤c<n$, con $k-1≤b+c≤k-1+n$. Contiene $n(n+1)-k^2=L+k$ puntos, al quitar triángulos de tamaños $k(k-1)/2$ y $k(k+1)/2$. Hay más puntos que residuos. Una pareja con el mismo residuo debe diferir en exactamente $n$ en la primera coordenada, pues de otro modo el lema de la banda daría una colisión entre bloques. Eligiendo el signo, su diferencia es $(n,-u)$ con $0≤u≤n-1$. Invertir los ejes produce también $(-v,n)$ con $0≤v≤n-1$. En consecuencia

$$np-uq=\alpha W,\qquad nq-vp=\beta W$$

para enteros $\alpha,\beta$. Por eliminación, $W$ divide a $p(n^2-uv)$ y a $q(n^2-uv)$. Por coprimalidad conjunta divide a $n^2-uv$. Este entero es positivo y menor que $2W$, así que $W=n^2-uv$.

Luego $uv$ vale $k^2-k$ o $k^2-k-1$, y $u,v$ son positivos. La suma de las dos diferencias, $(n-v,n-u)$, tiene coordenadas entre 1 y $n-1$ y residuo cero. El lema obliga a $2n-u-v≥n+1$, o sea $u+v≤2k-1$. Si $u+v≤2k-2$, $uv≤(k-1)^2≤k^2-k-2$. Si la suma es $2k-1$, el producto máximo es $k(k-1)$ y el siguiente es $(k-2)(k+1)=k^2-k-2$. Solo es posible $\{u,v\}=\{k-1,k\}$ y $W=L$.

Intercambiando las dos coordenadas interiores si hace falta, fijemos $u=k-1$, $v=k$. Sea $t=\alpha+\beta$. La diferencia sumada tiene coordenadas $k,k+1$ y centro $tW$. Como los dos pesos interiores están estrictamente entre 0 y $W$, $1≤t≤n$. Si $2≤t≤n-1$, el vector $(t-n-1,k,k+1,-t)$ sería una diferencia admisible de originales con lecturas idénticas. Entonces $t=1$ o $t=n$. Reemplazar los dos pesos interiores por $W-p,W-q$, manteniendo los extremos 0 y $W$, preserva la identificación por reflexión de todos los pesos y permutación de extremos. Cambia $t$ por $n+1-t$, de modo que podemos tomar $t=1$.

Resolver el sistema usando $n^2-uv=W$ da $p=u+(n-u)\alpha$ y $q=n-(n-v)\alpha$. La positividad exige $\alpha=0$ o $1$. Quedan $(p,q)=(k-1,2k)$ o $(2k,k)$. En ambos casos $r=\gcd(p,q)≥2$, porque $k$ es impar. Las diferencias interiores $(q/r,-p/r)$ y la diferencia final cero tienen centro cero. La primera diferencia $-(q-p)/r$ hace que la suma también sea cero. Todos los módulos son a lo sumo $k$, una contradicción. Esto excluye $L$ y $L+1$ y termina la demostración. □

## 5. Verificación y límites

- [Controles pequeños](../results/probes.json). Se agotaron todas las máscaras ordenadas hasta el óptimo para $M=1,…,7$ sin ruido y para $M=1$ con $e=0,…,3$. Se cotejaron las diferencias admisibles con los centros de cada original. Dos agentes del mismo tipo en sesiones separadas y un recálculo propio coincidieron en los diez valores.
- [Certificados y muestra](../results/critical-probe.json). Para cada par de diferencias $(B,C)$ en $[-M,M]^2$ se intersectan los intervalos enteros de $D$ dados por el rango, la suma y $|pB+qC+WD|≤2e$. Las 261 121 parejas para $M=255$ cubren todas las diferencias de los 4 294 967 296 bloques originales. No se enumeraron uno a uno los cuatro mil millones. Se verificaron 210 combinaciones de máximo y ruido.
- Un millón de bloques de 8 bits generados con semilla 2435107, con ruido entero uniforme entre −1 y +1, tuvieron cero errores de vuelta. Es un ensayo del programa. La garantía matemática se deriva de los supuestos anteriores.
- Si se cambia 49 280 por 49 279 conservando los demás pesos, $(0,1,192,0)$ y $(192,0,0,1)$ dan suma 193 y lectura 49 279. Con los pesos correctos, un error en la suma también puede pasar inadvertido. Para $(0,1,192,0)$, si llega 194 en vez de 193 y la segunda lectura no cambia, se recupera $(1,1,192,0)$.
- Para un sensor de subconjuntos binarios que solo mide sumas sin ruido, tres consultas fijas bastan y son necesarias además de la suma total. Una política adaptativa reduce el promedio a 28/16 consultas en los 16 originales equiprobables, con peor caso 3. [Árboles y recurrencia](../vida_forge/probes.py). Se exploran las siete consultas no triviales módulo complementación. Para cada grupo de candidatos se suma su tamaño y el coste de cada rama para minimizar el coste total. Para la profundidad se minimiza uno más el máximo de las ramas. Una hoja de un solo bloque cuesta cero.

### Procedencia intelectual

La pregunta enlaza con los [problemas de pesaje con balanza de resorte](https://www.cs.mcgill.ca/~colt2009/papers/004.pdf), las [sucesiones de Sidon y empaquetamientos de retículas](https://arxiv.org/abs/1610.01341) y los códigos de separación. Las restricciones concretas son importantes. Se presupone una suma perfecta y se optimiza el peso máximo de otra lectura. Estos antecedentes no se citan como demostración del teorema aquí formulado.

Dos comprobaciones ciegas propusieron la construcción coprima y una primera cota inferior $\lceil3n^2/4\rceil$ en ausencia de ruido. Tras recibirlas desarrollamos el argumento de la capa adicional, la separación circular, el rectángulo y el inversor de dos candidatos. La atribución describe el proceso de esta investigación. No equivale a una reivindicación de prioridad ni a revisión por pares. [Registro de hipótesis y controles](FE.md).

**Aplicación posible.** Es útil para instrumentación simulada o para decidir qué dato adicional conservar en un sistema propio. Un JPEG, una foto RAW corriente o una imagen de un generador carecen de esta segunda lectura salvo que se haya diseñado y registrado de antemano. No se puede fabricarla a partir de la suma ni recuperar con ella una foto arbitraria ya perdida.

```powershell
python -m scripts.probe_study --out ../probes.json
python -m scripts.critical_probe --out ../critical-probe.json
python -m pytest -q tests/test_probes.py
```
