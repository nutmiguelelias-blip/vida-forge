# Cuatro casillas, dos pistas y un problema de redondeo

[Prueba en Lean](../formal/IntegerCut.lean) · [Dependencias lógicas](../formal/integer-cut-axioms.txt) · [Comprobación por enumeración](../results/sequence/rounding/integer.json) · [English](#english)

**Corregir un dibujo para que cumpla lo medido puede aumentar el error.** Este ejemplo explica un mecanismo posible. Se construyó después de observar contradicciones en las imágenes de práctica de [G33](SEQUENCE.md). Es un contraejemplo matemático, sin alegación de prioridad. No depende de los resultados de las veinte fotos reservadas.

## Las dos pistas

Una cámara de juguete tiene cuatro casillas con valores enteros de 0 a 255. La suma observada es 4 y admite un error de una unidad. Un comparador exacto dice que la fila superior suma menos que la inferior. Imagina que la cámara te entrega estos dos datos y te pide reconstruir el cuadro.

Entre las 51 respuestas enteras posibles hay cuatro que bastan para ver el problema. Leemos las casillas por filas. En los cuatro casos el error se mide sumando los cuadrados de las diferencias en las cuatro casillas, sin dividir por cuatro.

| Original posible | Suma real | Arriba menos abajo | Error con cuatro unos | Error con decimales | Error si elegimos A |
| --- | ---: | ---: | ---: | ---: | ---: |
| A · 0 1 / 1 1 | 3 | −1 | 1 | 0,75 | 0 |
| B · 1 0 / 1 1 | 3 | −1 | 1 | 0,75 | 2 |
| C · 1 1 / 2 1 | 5 | −1 | 1 | 0,75 | 2 |
| D · 1 1 / 1 2 | 5 | −1 | 1 | 0,75 | 2 |

El dibujo inicial con cuatro unos empata ambas filas, así que incumple la segunda pista. El dibujo decimal usa 0,75 arriba y 1,25 abajo. Respeta las pistas y reduce el error para los cuatro originales. Incluso mejora para las otras 47 posibilidades. Redondear al entero más próximo nos lleva de vuelta a cuatro unos.

Si exigimos enteros y elegimos A, ganamos cuando el original era A y perdemos para B, C y D. Es natural preguntar si existe una elección entera más cuidadosa que evite todas las pérdidas. El siguiente argumento descarta **cualquier** elección entera que cumpla la pista de las filas.

## Demostración

Sea $p=(1,1,1,1)$, $h=(1,1,-1,-1)$ y $L(z,x)=\lVert z-x\rVert^2$. Todo original entero admisible satisface $h\cdot x\leq -1$. El punto $q=p-h/4$ tiene suma 4 y diferencia −1. Desarrollando el cuadrado,

$$L(q,x)-L(p,x)=\tfrac14+\tfrac12h\cdot x\leq-\tfrac14.$$

Para una salida entera $z=p+d$ se tiene

$$\sum_{x\in\{A,B,C,D\}}L(z,x)=4+4\lVert d\rVert^2+2h\cdot d.$$

Cada coordenada entera $u$ aporta $4u^2\pm2u\geq 2|u|$. Si la salida satisface el corte, $d$ no puede ser cero. Por ello la suma de los cuatro errores es al menos 6. Al menos un error es 2 o mayor, porque los errores son enteros. Antes valían 1. La salida A alcanza tanto 6 en la suma como 2 en el máximo. Esos dos óptimos se refieren **solo a los cuatro testigos**, aunque la imposibilidad de protegerlos se extiende a cualquier conjunto que los contenga.

Si se sortean salidas enteras que siempre cumplen el corte sin acceso al original, promediar la desigualdad anterior da un error esperado de al menos 1,5 para al menos un testigo. Sortear A, B, C y D uniformemente da 1,5 a cada uno. Esta consecuencia usa linealidad de la esperanza. Las siete declaraciones auditadas en Lean cubren el caso determinista y el cálculo decimal mediante enteros escalados.

La cuenta de 51 se puede comprobar a mano. Para suma total $s\in\{3,4,5\}$ y suma superior $t < s/2$ hay $(t+1)(s-t+1)$ maneras. Las cantidades son 10, 13 y 28. Todas caben en la caja de 8 bits. El programa [integer_cut.py](../scripts/integer_cut.py) recorre los $6^4$ bloques con valores de 0 a 5. Un número mayor ya excedería la mayor suma admisible.

## Qué haríamos al guardar una foto

Conservar la estimación decimal mientras se calcula. Al producir el archivo entero, revisar de nuevo la primera lectura y los cortes que ya se pagaron. Si la salida corregida cumple esas reglas, se puede declarar **compatible**. Para declarar **exacta** hace falta identificar la solución o contrastarla con una referencia. El contraejemplo explica por qué estas etiquetas tienen significados diferentes. No predice el tamaño del efecto en fotos.

## Cómo repetirlo

Desde la raíz del repositorio, con Lean 4.36.0 y Python 3.11.

```powershell
lean -j1 formal/IntegerCut.lean
python -m scripts.integer_cut --out ../integer.json
python -m pytest -q tests/test_integer_cut.py tests/test_sequence_rounding.py
```

## English

Four 8-bit pixels give a sum of 4 with integer error at most 1. An exact comparison says the top row sums to less than the bottom row. There are 51 feasible integer blocks. The all-ones estimate violates the comparison and has squared error 1 on each of the four witnesses above. The fractional estimate (0.75, 0.75, 1.25, 1.25) respects the measurements and improves squared error by at least 0.25 for every compatible integer original. Any integer output respecting the comparison must have squared error at least 2 on one witness, and summed error at least 6 over those four. Each witness is itself an output attaining both bounds on the four-point set. This is a toy counterexample, not a guarantee of real-image performance. The Lean file proves the deterministic statements and the exact fractional inequality with scaled integers.
