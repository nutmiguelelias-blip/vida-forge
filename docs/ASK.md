# Una pregunta más / One more measurement

[Abre el simulador](https://nutmiguelelias-blip.github.io/vida-forge/medir.html#preguntar) y deja el deslizador en el 10 %. Alterna entre **Más opciones**, **Bordes** y **Peor caso**. Pulsa **Consultas** para ver en amarillo qué posiciones se enviaron al sensor. Pulsa **Error** para comprobar dónde quedan diferencias con el original.

La imagen de prueba es un [dibujo de 72 pares y cruz](../vida_forge/window_chart.py) de 256 × 256, con semilla 604681. Es un ejemplo público de calibración. La simulación usa la semilla 870341. La interfaz abre un JPEG, PNG o WebP local de hasta 24 MB, toma el cuadrado central, lo lleva a 256 × 256 y coloca el fondo blanco si hay transparencia. Se compara con esos píxeles en el navegador. Los metadatos, el resto de la foto y los bytes del archivo no se reconstruyen.

### Cómo leer los números

En cada bloque de 2 × 2 se suman los cuatro valores por color y se introduce un error entero de −1, 0 o +1 sin saturación. La imagen inicial repite la media redondeada de cada canal, con empates hacia arriba. La segunda lectura de una posición entrega tres índices circulares protegidos contra otro error de hasta una unidad. [Fundamento y supuestos](WINDOW-PROTOCOL.md).

- **Error real** es la media de las diferencias al cuadrado entre lo mostrado y la referencia interna, en intensidades de 0 a 255. Un promedio pequeño puede ocultar una letra equivocada.
- **Cota** es el mayor error posible de esa propuesta ante todos los originales admitidos por las lecturas. Coincide con el riesgo de [G29](ROBUST.md) cuando las dos propuestas son iguales.
- El mapa de **Ambigüedad** muestra la suma de logaritmos en base dos de las cantidades de originales posibles. Un gris medio perfectamente liso y un damero contrastado pueden producir el mismo tono en el mapa.
- **Bloques idénticos** incluye coincidencias fortuitas. Las garantías se refieren a los bloques que recibieron una segunda lectura correcta dentro del modelo.

En la carta precargada con presupuesto de 1 638 bloques de 16 384 se observaron estos valores. La estimación inicial dio 1 170,75.

| Estrategia | Error real | Cota |
| --- | ---: | ---: |
| Al azar | 1 059,53 | 1 881,69 |
| Reparto regular | 1 051,57 | 1 873,90 |
| Más opciones | 424,01 | 740,26 |
| Bordes | 958,04 | 1 790,19 |
| Bordes y opciones | 783,74 | 1 487,86 |
| Peor caso | 454,10 | 731,24 |

Aquí el ganador por error real y el ganador por cota son distintos. Son observaciones de una escena pública, elegida para enseñar el mecanismo. El [cuaderno 04](../notebooks/04_ventanas.ipynb) contiene una escena diferente en la que elegir por bordes resulta mucho más útil que elegir por recuento. Para comprobar las conclusiones en otras imágenes se necesita un examen separado.

### Coste

Cada estrategia paga 30 bits por posición para tres sumas. Cuando se solicita algún bloque, añade una máscara de un bit por posición y 81 bits por respuesta. En el ejemplo son 491 520 + 16 384 + 132 678 = **640 582 bits**, sin cabeceras ni relleno. Al 100 % el total supera el coste de guardar la imagen RGB sin ruido. Se estudia la información adquirida, sin pretensión de competir con códecs fotográficos. El original se usa para producir las mediciones y para calificar. El selector recibe sumas, posición y semilla.

[Motor en JavaScript](../web/ask-core.js) · [Pruebas de Node](../tests/ask-core.test.js) · [Recrear el ejemplo](../scripts/make_ask_example.py). Para reproducir la interfaz se usan las semillas y la aritmética de JavaScript. El ensayo de generadores usa su propio flujo pseudoaleatorio con NumPy, dos propuestas y una proyección separada. Los resultados no se mezclan.

## English

[Open the simulator](https://nutmiguelelias-blip.github.io/vida-forge/medir.html#preguntar), press EN and keep the budget at 10%. Try **Most options**, **Edges** and **Worst case**. **Queries** shows which blocks get a second reading. **Error** shows the remaining discrepancies. Your inputs stay on your device. The reference is the center square resized to 256 × 256 RGB, with transparency composited over white. The first estimate repeats each rounded channel average.

Each policy sees only noisy integer sums, positions and the seed. Queries use a protected circular index with separate bounded error. The table compares actual MSE with worst-case MSE over the feasible set. With 1,638 queries all policies cost 640,582 bits, including the mask and excluding headers and padding. The chart has a different actual-error winner and worst-case winner. An exact pixel match can occur by chance. The simulation does not establish camera performance, archive authenticity or generative model quality. The notebook uses a second synthetic example to show why the ranking can change.
