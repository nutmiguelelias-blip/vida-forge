# De 9 a 1 bit · El medidor en tu navegador

**[Abrir la herramienta](https://nutmiguelelias-blip.github.io/vida-forge/medir.html#pistas)** · [Método del estudio](RATES.md) · [English](#english)

Mueve el control para ver cómo cambia el error. Pulsa **¿Cuántos bits reducen el error un 20 %?** para calcular los nueve presupuestos y selecciona una de las cifras para ver la imagen correspondiente. **Guardar tabla CSV** exporta los 39 casos válidos con coste y coincidencias, sin nombre de archivo ni píxeles. El CSV usa punto decimal. **Usar mi foto** admite JPEG, PNG o WebP de hasta 24 MB, toma un recorte cuadrado central y lo lleva a 256 × 256 píxeles sobre blanco. La foto se procesa localmente. La reproducción en otro navegador puede cambiar valores de decodificación, gestión de color o remuestreo.

El panel A mide de nuevo 1 638 bloques de 2 × 2 píxeles junto a los bordes. En B puedes elegir cómo invertir tus bits. Un patrón aproximado repartido entre muchos bloques a veces baja más el error medio que recuperar todos los píxeles de unos pocos. El coste inicial común es de 61 440 bytes. Los bytes extra ya incluyen cualquier máscara y relleno. El modo **Dónde medir** utiliza una regla de redondeo más sencilla y muestra el peor caso por separado. Sus cifras iniciales pueden diferir ligeramente.

## Qué comprobar

Este es un ejemplo didáctico individual. La carta usa la semilla 604681 y el ruido 870341. La forma de generar el ruido y desempatar prioridades del navegador es diferente de la del ensayo de las 16 imágenes. No se ejecuta un generador de IA. El sensor simulado ve el original al crear el mensaje. Las reglas de corrección con pistas usan los mismos 169 patrones y el mismo filtro que la rama de medias de [G32](RATES.md).

| Carta de ejemplo | Error cuadrático medio | Reducción frente a A | Bytes extra |
| --- | ---: | ---: | ---: |
| Sin pistas | 1 170,64 | −22,23 % | 0 |
| A, bordes fijos | 957,76 | 0,00 % | 18 633 |
| Dispersa, 1 bit medio | 1 054,55 | −10,11 % | 2 048 |
| Por grupos, 1 bit medio | 843,95 | +11,88 % | 2 048 |
| Paquete de 16 decisiones | 1 039,94 | −8,58 % | 2 048 |
| Una decisión sin ruido | 1 019,62 | −6,46 % | 2 048 |
| Por grupos, 2 bits medios | 623,43 | +34,91 % | 4 095 |
| Campo individual, 4 bits | 762,74 | +20,36 % | 8 192 |
| Campo individual, 9 bits | 89,55 | +90,65 % | 18 633 |

En esta carta el primer cruce del 20 % llega a los dos bits por grupos y a los cuatro en campos individuales o pistas dispersas. Con nueve bits, aunque el error medio baja mucho, solo 8 757 de 16 384 bloques coinciden por completo. El panel A logra 10 173 coincidencias exactas. Elegir la menor media y elegir la mayor cantidad de bloques perfectos puede llevar a decisiones distintas.

Pulsa **Dos diagonales**. Cuando se intercambian los colores, el total de cada canal sigue siendo 480. El catálogo de brillo devuelve la misma pista en ambos casos. Incluso el presupuesto máximo deja empate entre las diagonales. Con un campo de un bit y error de una unidad en ambos sentidos, ni siquiera cabe un intervalo de tres lecturas. Por eso la tabla dice «No cabe». Un paquete comparte una sola perturbación entre dieciséis decisiones. En el ejemplo se omiten 165 de las 1 312 correcciones binarias para mantener el código protegido.

## Comprobación técnica

```powershell
node --test tests/ask-core.test.js tests/rates-core.test.js
python -m scripts.rate_browser_check
python -m scripts.package_site --out ../dist-vida
```

El segundo comando compara 39 casos por cada una de cuatro entradas, incluida la carta. Se contrastan 156 imágenes RGB completas, su MSE, los recuentos de bloques y los costes en JavaScript y Python. El verificador toma del simulador las sumas y máscaras para mantener el ruido y los desempates. Recalcula la reconstrucción, incluido el efecto del paquete de 16, y verifica que el recuento de consultas sea correcto. No prueba la independencia del generador de ruido del navegador.

## English

[Open the browser lab](https://nutmiguelelias-blip.github.io/vida-forge/medir.html#pistas) and choose EN. Change the bits per block, open the 20% table, then select a number to view the reconstruction. The CSV contains 39 rows of metrics and costs. Uploaded pictures stay in the browser. This 256 × 256 teaching example has its own noise and tie-breaking sequence. It does not run a generative model or score any private exam.

On the built-in 72-pair chart the group strategy first cuts MSE by at least 20% at two average bits. Individual fields and sparse hints first cross at four. At nine bits the full strategy lowers MSE by 90.65% against fixed edges yet matches fewer complete RGB blocks. In **Two diagonals**, the distinct originals have identical sums and brightness hints. Try a local picture to see why these chart results cannot be generalized.

The Python cross-check above recomputes the output pixels and costs using the same sums and query masks as the JavaScript simulator. The separate packet test covers all 65,536 binary masks.
