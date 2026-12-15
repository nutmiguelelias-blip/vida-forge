# Cuánta información falta después de medir

[Programa](../vida_forge/ticket.py) · [Prueba en Lean 4](../formal/MeasuredBlock.lean) · [Axiomas](../formal/audit.txt) · [Mediciones](../results/blocks.json) · [English](#english)

Piensa en cuatro luces dispuestas en un cuadrado. El medidor dice «hay dos encendidas». Podrían ser las dos de arriba, las dos de abajo, las dos de la izquierda, las dos de la derecha o cualquiera de las dos diagonales. Para decidir entre esas seis respuestas hace falta información adicional. Dibujar una de ellas con mucho detalle no nos dice cuál ocurrió.

## El problema exacto

Sea un bloque ordenado de números enteros $(a,b,c,d)$ en $[0,M]$, leído por filas. Definimos $s=a+b+c+d$, $r=a+b$, $t=a+c$ y $u=a+d$. Para una lectura $y$ llamamos **fibra** al conjunto de bloques que podrían producirla. Para lecturas imposibles, el programa devuelve un error.

| Canal | Lectura pública | Mayor número de originales, M=1 | Mayor número, M=255 |
|---|---|---:|---:|
| S | $(s)$ | 6 | 11 184 896 |
| R | $(s,r)$ | 4 | 65 536 |
| C | $(s,r,t)$ | 2 | 256 |
| D | $(s,r,t,u)$ | 1 | 1 |
| Q | $⌊s/4⌋$ | 15 | 44 738 051 |

Para S, la multiplicidad es el coeficiente de $z^s$ en $(1+z+…+z^M)^4$. Se calcula mediante sumas acumuladas y se verifica de otra forma por inclusión y exclusión. Q suma los coeficientes de $4q$ a $4q+3$. En R se multiplican las posibilidades de dos parejas con sumas $r$ y $s-r$. Una pareja de suma $v$ tiene $max(0,M+1-|v-M|)$ opciones.

En C, cada valor de $a$ produce un único bloque $(a,r-a,t-a,s-r-t+a)$. Las desigualdades de los cuatro canales se reducen al intervalo entero

$$L = max(0,r-M,t-M,r+t-s), \quad U = min(M,r,t,M+r+t-s).$$

La ficha guarda el índice $a-L$. Hay $U-L+1$ posibilidades si $L≤U$. La lectura $(2M,M,M)$ alcanza las $M+1$ opciones. En D, $2a=r+t+u-s$ deja como máximo un original. Una paridad imposible o un valor fuera del intervalo provocan un rechazo.

## Longitud mínima de la ficha

Con el vector de lecturas fijado, si cada bloque tiene $f_i$ alternativas y **toda combinación es admisible**, quedan $N=∏_i f_i$ originales. El número mínimo de bits de **longitud fija, sin error y dada la lectura** es $B(N)=⌈\log_2 N⌉$. Un mensaje de $k$ bits solo puede señalar $2^k$ opciones. Si hay menos mensajes que originales, dos compartirían mensaje y el decodificador fallaría para al menos uno.

El mínimo se alcanza con numeración en base mixta. Desde cero, actualizar $z ← z f_i+j_i$, donde $j_i$ es el índice local. Para recuperar cada dígito en sentido inverso tomar cociente y resto de la división por $f_i$. Se cobran $B(N)$ bits, frente a $∑_i B(f_i)$ al redondear cada dígito por separado. Para una posibilidad basta la cadena vacía. El transporte en bytes redondea el tamaño al siguiente byte. El índice por sí solo carece de anticorrupción y no lleva las lecturas ni sus parámetros.

### Caso exacto y control que lo limita

Con 64 bloques binarios y suma 2 conocida en cada uno, $2^{165}<6^{64}≤2^{166}$. La ficha conjunta cuesta 166 bits de información, 21 bytes con relleno. Redondear cada bloque costaría 192 bits. Las dos disposiciones diagonales también explican por qué fila, columna y suma pueden seguir siendo insuficientes.

En el peor caso de S para 64 bloques de ocho bits por píxel se requieren 1 499 bits de índice conjunto más 640 de mediciones si cada suma ocupa diez bits. Q requiere 1 627 más 512. Ambos totalizan **2 139 bits**, frente a los 2 048 de los originales sin comprimir. Se evita confundir un ahorro condicionado con compresión universal. Ninguna de estas cuentas incluye la cabecera de un archivo.

### Qué se comprobó

- Lean 4.36.0 con la biblioteca estándar demostró las identidades de C y D, la imposibilidad para dos bloques, los pasos de base mixta y el principio del palomar. En `exactMinimum`, listas de 64 bloques binarios de suma 2 se traducen de ida y vuelta y se prueba la necesidad y suficiencia de 166 bits. El orden de los dígitos en esa prueba se invierte respecto a Python, lo que conserva la cardinalidad. El programa y el contenedor de archivos no están verificados formalmente.
- Enumeración exhaustiva de los bloques para M igual a 1, 2, 3 y 7 en los cinco canales. Se comparó por separado con un diccionario directo de preimágenes. Se comprobaron las 1 021 sumas y los 256 promedios truncados de ocho bits con una segunda fórmula. Se ensayaron bordes e índices inválidos.
- Para C se generaron 1 024 lotes de 64 bloques independientes con `Random(4751001).randrange(256)`. Longitudes medias separada y conjunta de 443,711914 y 412,545898 bits. Ahorro medio 31,166016 bits por lote, error estándar descriptivo 0,073218 bits. Cero discrepancias en 65 536 bloques. El recálculo coincidió con una comprobación ciega anterior realizada por otro agente sobre definiciones matemáticas. No hubo revisión humana independiente.

```powershell
python -m scripts.block_study --out ../blocks.json
python -m pytest -q tests/test_ticket.py
lean -j1 formal/MeasuredBlock.lean
```

El principio de numerar un conjunto finito es clásico. Véase T. M. Cover, [Enumerative Source Encoding](https://isl.stanford.edu/~cover/papers/transIT/0073cove.pdf), 1973. Este desarrollo ofrece una implementación, un examen y las pruebas indicadas. No reivindica el principio general como descubrimiento. El límite es de peor caso con longitud fija. Una distribución no uniforme puede reducir la longitud esperada de un código variable. Si hay probabilidad uniforme dentro de cada fibra, su entropía condicional puntual es $\log_2 f_i$. Sin esa hipótesis el tamaño de la fibra por sí solo no determina la entropía.

## English

Four binary pixels with known sum two have six possible arrangements. For a fixed vector of known measurements, let $f_i$ count compatible originals for each block. When every combination is allowed, the minimum fixed-length zero-error side information is $⌈\log_2 ∏_i f_i⌉$ bits. Counting gives the lower bound and mixed-radix numbering attains it. For 64 such binary blocks this means 166 bits, or 21 bytes after padding, compared with 192 bits if rounding each index separately. Lean proves both directions on actual lists of blocks. It does not certify the Python implementation.

For 8-bit pixels, including the public measurements at the stated fixed widths gives a worst case of 2,139 bits for S and Q versus 2,048 raw bits. The benefit depends on already having the measurement. For C, with total plus first row and first column available, the remaining integer interval is given above. Across 1,024 seeded random batches, the mean saving over individual index rounding was 31.166016 bits per batch. No round-trip error was observed. This is an application of classical enumerative coding to a restricted sensor model. The [reversible file prototype](TICKET.md) solves a separate engineering problem.
