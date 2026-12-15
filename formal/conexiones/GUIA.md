# VIDA en Lean · ¿Cuánta información falta?

**Dos diagonales distintas producen las mismas tres lecturas.** Esta es la diferencia entre crear una imagen compatible y saber cuál fue el original.

```text
   A         B          suma    fila superior    columna izquierda
  1 0       0 1
  0 1       1 0           2           1                 1
```

Un programa puede dibujar siempre A cuando recibe (2, 1, 1). Cumple las tres mediciones. Si el original era B, acaba de inventar la diagonal. Para decidir de manera infalible entre estas dos posibilidades basta y hace falta un bit adicional. Es exactamente lo que demuestra [crear_no_invierte](Ficha.lean). Leer la diagonal principal también las separa, porque devuelve 2 o 0.

## El criterio general

Sea `c(s)` la cantidad de originales válidos que dan la primera lectura limpia `s`. La primera medición admite errores enteros entre −r y +r. La segunda admite errores enteros entre −e y +e, de forma independiente. Las lecturas se guardan sin saturar y se permite cambiar el origen de la escala.

1. Suma las cantidades de originales en cada ventana de **2r+1** valores consecutivos de la primera lectura.
2. Toma la mayor de esas sumas, llamada **W**, si el máximo es finito.
3. El **mínimo exacto de niveles de la segunda lectura**, incluidos sus extremos con ruido, es **(2e+1) × W** si la segunda medición puede ser cualquier función del original.

[ley_ventanas en Ley.lean](Ley.lean) demuestra las dos direcciones. Un campo de k niveles sirve si y solo si todas las ventanas caben al multiplicar su carga por 2e+1. La primera medición toma valores naturales y cada valor tiene una cantidad finita de originales. En el código se desplaza la escala para contar los errores desde cero. [trasladar y ley_foto](Sintesis.lean) conectan esa convención con los errores de signo positivo y negativo de la cámara.

**Por qué es necesario.** Todos los originales de una ventana pueden producir una primera lectura idéntica. Cada uno requiere 2e+1 valores crudos distintos en la segunda. Si dos de esos conjuntos se tocan, el receptor puede recibir exactamente el mismo par.

**Por qué alcanza.** Ordena los originales por primera lectura y numéralos dentro de cada grupo. Asigna los números 0 a W−1 en círculo, volviendo a cero cada vez que acabes. Una ventana ocupa como máximo una vuelta, por lo que dentro de ella ningún número se repite. Separa los centros 2e+1 unidades. La prueba de existencia elige una numeración válida, sin prometer un algoritmo rápido para hacerla en cualquier dominio.

Este criterio tiene antecedentes en la [asignación de recursos a intervalos que se superponen](https://www.cs.princeton.edu/courses/archive/spr05/cos423/lectures/04greed.pdf#page=6) y la [codificación sin error con información lateral](https://ieeexplore.ieee.org/document/1228155/). El aporte de este cuaderno es la demostración en Lean y su aplicación al modelo de VIDA. La prioridad histórica de la fórmula queda sin establecer.

## Resultado para cuatro píxeles de ocho bits

Se permiten todas las combinaciones de cuatro enteros de 0 a 255. La primera lectura limpia es la suma. Los campos crudos se guardan por separado con anchos fijos.

| Error en suma | Error en segunda | Originales que se pueden confundir | Niveles mínimos de la segunda | Bits de suma y segunda | Total |
|---|---|---:|---:|---:|---:|
| 0 | 0 | 11 184 896 | 11 184 896 | 10 + 24 | 34 |
| 0 | ±1 | 11 184 896 | 33 554 688 | 10 + 26 | 36 |
| ±1 | ±1 | 33 554 176 | 100 662 528 | 10 + 27 | 37 |

La ventana de sumas 509, 510 y 511 contiene 11 184 640 + 11 184 896 + 11 184 640 originales. Los tres grupos pueden llegar como 510. [peor_ventana](Sintesis.lean) certifica que ninguna ventana de tres sumas contiene más. [foto_minimo](Ficha.lean) da el coste para cualquier radio de error entero no negativo en la segunda lectura cuando r=1.

Con suma exacta y segundo error ±1, 25 bits ofrecen 33 554 432 posiciones. Faltan solo 256, lo que obliga a pasar a 26 bits. Añadir ±1 en la suma requiere un bit más. El bloque de entrada ocupa 32 bits. La tabla cuenta redundancia para estas lecturas crudas y deja abierta la codificación conjunta de formas diferentes.

### Dos problemas distintos de optimización

- **Menor peso máximo para una lectura lineal con suma exacta.** [sin_ruido](Sintesis.lean) y [ochoBits](Optimo.lean) dan 49 280 sin error y 147 840 si la segunda lectura tiene error ±1. El primer caso usa los pesos 0, 127, 256 y 49 280. El segundo los triplica.
- **Menor cantidad de niveles cuando también falla la suma.** [Niveles.lean](Niveles.lean) demuestra que 100 662 528 niveles son posibles con una función libre. [Anchura.lean](Anchura.lean) demuestra el mínimo de 27 bits y lo alcanza con una fórmula lineal que requiere 113 979 648 posiciones de rango, incluidos los dos extremos de error. El menor peso máximo lineal con ambos errores sigue abierto aquí.

### Qué quedó refutado

Multiplicar la máscara original por cualquier factor mantiene su primer peso en cero. Los bloques (0,0,0,0) con error +1 en la suma y (1,0,0,0) con error cero llegan como (1,0). [escalar_no_basta](Sintesis.lean) vale para cualquier multiplicador entero.

La corrección usa **3, 1146, 2307, 443523**. El primer peso ya distingue esos bloques. Para la suma recibida s y la lectura recibida y, [recuperar](Inversor.lean) calcula primero u = ⌊(y+1)/3⌋ y z = ⌊(u−s+1)/3⌋. La suma limpia es u−3z. Con ella y z, el algoritmo prueba como máximo dos valores para el cuarto píxel. [recuperar_todo](Inversor.lean) garantiza la vuelta para los 4 294 967 296 bloques y cada combinación de los dos errores admitidos. El algoritmo acepta una señal fuera de esos límites si resulta compatible con otra entrada. No sirve como detector infalible de errores más grandes.

## Cómo se unen las otras pruebas

| Tema | Archivo y resultado |
|---|---|
| Fichas y número de opciones | [Indice](Indice.lean), [Sumas](Sumas.lean), [Costes](Costes.lean) y [Picos](Picos.lean). Un lote independiente de 64 sumas binarias de valor dos necesita 166 bits frente a 192 por separado. Para los costes de peor caso con suma exacta o dividida por cuatro, el primer desempate llega a los 200 bloques, 6684 frente a 6683 bits. |
| Canales S, R, C, D, Q | [Canales](Canales.lean) y [Sintesis](Sintesis.lean). En binario, S, R, C y D distinguen 5, 9, 15 y 16 firmas. Para C se cuenta el intervalo completo y para D se comprueban paridad y rango. Q agrupa las sumas por cociente entero entre cuatro. |
| Preguntas sobre cuatro luces | [Consultas](Consultas.lean). Dada la suma, tres consultas de subconjuntos bastan. Dos no alcanzan. Si se permite parar pronto, el promedio óptimo uniforme es 28/16. |
| Pesos enteros y prueba excepcional | [Pesos](Pesos.lean), [Banda](Banda.lean), [Limite](Limite.lean), [Optimo](Optimo.lean), [Rectangulo](Rectangulo.lean), [Det](Det.lean) y [Excepcion](Excepcion.lean). Para M ≥ 1 sin ruido el óptimo es (M+1)² − ⌊M²/4⌋, más 2 cuando M ≥ 5 y M deja resto 1 al dividir por 4. Queda abierta aquí la fórmula general con ruido para esa clase excepcional. |
| Dos lecturas con ruido | [Rescate](Rescate.lean), [Anchura](Anchura.lean), [Niveles](Niveles.lean) e [Inversor](Inversor.lean). La protección general convierte un peso w en (2e+1)·((2r+1)·w+1). |
| Edición reversible | [Ficha](Ficha.lean). Se demuestran las identidades de XOR, empalme de extremos comunes y diferencias de octetos. Esto cubre esas operaciones matemáticas. El formato completo, los compresores, las huellas, el código Python y el navegador quedan fuera de estas pruebas. |

## Repetir la comprobación

Este directorio público incluye los módulos que se pueden compilar con la biblioteca estándar y [MeasuredBlock.lean](../MeasuredBlock.lean). Las dependencias de estudios independientes quedaron fuera. La síntesis importa directamente el módulo de consultas y se comprobó de nuevo sin esas dependencias.

Desde la raíz del repositorio, ejecuta `python formal/conexiones/verify.py`. El [índice](INDICE.md) enlaza las 161 declaraciones adicionales. Consulta la [auditoría de axiomas](axioms.txt) y compara los [ejemplos ejecutables](Ejemplos.lean) con [su salida](ejemplos.txt).

Los experimentos de cámara y las evaluaciones de los modelos son pruebas separadas. Las conclusiones matemáticas se limitan a las hipótesis de cada declaración.
