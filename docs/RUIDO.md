# Cómo proteger también la primera lectura

[Prueba interactiva](https://nutmiguelelias-blip.github.io/vida-forge/medir.html) · [Modelo inicial](MEDICIONES.md) · [Datos](../results/dual.json) · [Implementación](../vida_forge/dual_reading.py) · [English](#english)

## Qué cambia

En la prueba original se conocía perfectamente la suma. Cambiarla en una sola unidad puede alterar el primer píxel sin hacer imposible la observación. Ahora la primera lectura es $s'=s+\delta$ con $|\delta|\le r$. La segunda sufre un error entero $\eta$ con $|\eta|\le e$. Los pesos de ambas lecturas y sus cotas se fijan antes de recibir el bloque. No se permite saturación.

El [trabajo formal incorporado a este proyecto](../formal/conexiones/Rescate.lean) incluye una construcción que separa los dos errores. Sea $v$ la lectura ponderada sin ruido de la máscara inicial. Con $h=2r+1$ y $g=2e+1$ se envía

$$ y=g(hv+s)+\eta. $$

El receptor calcula en este orden

$$ u=\lfloor(y+e)/g\rfloor,\qquad v=\lfloor(u-s'+r)/h\rfloor,\qquad s=u-hv. $$

El primer redondeo recupera $hv+s$, pues $0\le\eta+e<g$. El segundo recupera $v$, pues $0\le r-\delta<h$. La última resta da la suma correcta. El [inversor final](../formal/conexiones/Inversor.lean) devuelve los cuatro píxeles.

## Prueba de ocho bits

Con $M=255$ y $r=e=1$ la máscara suficiente es $(3,1146,2307,443523)$. Los dos campos fijos con el desplazamiento correspondiente a los errores ocupan 10 y 27 bits. El resultado sobre [anchos](../formal/conexiones/Anchura.lean) se refiere a la suma de los dos anchos enteros por separado. La [demostración de recuperación](../formal/conexiones/Inversor.lean) y el ensayo en Python son dos verificaciones distintas. La primera se refiere a las definiciones de Lean. La segunda ejercita el programa que se entrega aquí.

- Un millón de bloques de ocho bits, semilla 2644201. Perturbaciones de las dos lecturas entre −1 y +1 en nueve pares cíclicos. Hubo cero fallos de recuperación en esta prueba.
- Con $M=1$ y error de radio 1 en ambas lecturas, se puede hacer mejor que la construcción general de peso máximo 39. Se descartaron todas las máscaras de máximo inferior a **21** y se validó $(9,15,18,21)$ por comparación de todos los pares. La posición cero y las cuatro entradas unitarias exigen el primer peso ≥3 y huecos ≥3. Restar un peso común sin conocer la suma verdadera cambiaría este problema.
- El [estudio posterior del peso máximo y de la suma de los pesos](PESO-DOBLE.md) combina una cota geométrica con enumeración entera para $M=255$ y dos errores de radio uno. La corrección sin pérdidas exige recibir esas dos señales reales. Si el ruido supera las cotas, puede aparecer una respuesta plausible y equivocada.

### Verificación completa posterior

Dos [censos en una T4](CENSO.md) recorrieron todos los bloques y las nueve perturbaciones en el diseño lineal y en el circular. El segundo también comprobó que se conservan las dos lecturas al archivarlas juntas en 36 bits. La medición independiente en dos campos fijos mantiene su coste de 37 bits.

### Controles con suma exacta

También se ensayaron algunas instancias de la clase excepcional $M\equiv1\bmod4$, $M\ge5$, con $r=0$. La cota de la banda descarta todo máximo inferior a $gL$. Entre $gL$ y la construcción suficiente se probaron todas las máscaras normalizadas, con el descarte por distancias unitarias y el criterio de diferencias.

| M | e | Máximo óptimo | Un testigo |
|---:|---:|---:|---|
| 5 | 0 | 32 | 0, 1, 6, 32 |
| 5 | 1 | 96 | 0, 3, 18, 96 |
| 5 | 2 | 160 | 0, 5, 30, 160 |
| 9 | 1 | 246 | 0, 6, 51, 246 |

Seis previsiones locales de seguimiento, incluido el control sin ruido, quedaron respaldadas en estos casos. [Registro del ensayo](../scripts/dual_study.py). Testigo de la previsión anterior a esas mediciones, SHA-256 `acd8f98483bd0c7881eafedd205334b57bcdeb3ad8cfb0533e8ec14106dc4c97`. El diseño para dos errores ya constaba en las pruebas de Lean antes de este ensayo. No se ensayó una cámara física.

```powershell
python -m scripts.dual_study --out ../dual.json
python -m pytest -q tests/test_dual.py
python formal/conexiones/verify.py
```

## English

The first reading may now contain an integer error up to r as well. If v is the noiseless second measurement for a known sum, transmit $g(hv+s)$ with $h=2r+1$ and $g=2e+1$. Two successive rounding operations recover v and the true sum as above. The implementation follows the formal construction already included in the project. With two one-unit error bounds and 8-bit samples the sufficient mask is (3,1146,2307,443523). All nine error combinations were exercised across one million random blocks with no observed failures. The stored readings use 37 bits in two fixed-width fields. A [separate computer-assisted argument](PESO-DOBLE.md#english) establishes the minimum possible maximum coefficient and total weight.

For four binary pixels and the same two error bounds, exhaustive search gives the smaller optimum 21 with weights (9,15,18,21). Removing a common weight requires knowing the true sum, which cannot be assumed in this version. The preceding table with exact sum records four separate finite searches. A failure outside the declared error bounds may be silent.
