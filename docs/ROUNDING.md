# G30 · ¿Qué aporta guardar las sumas completas?

En [G28](WINDOW-PROTOCOL.md) todos pagan por tres sumas enteras de 10 bits. La representación visual común que recibe el codificador se prepara con medias de ocho bits. Las ganancias basadas en el volumen local de originales posibles se calculan con más precisión, pues conservan la suma completa. Compararlas con la ganancia uniforme estudia la intervención entera, incluida esa información residual. La permutación de las ganancias controla su distribución y deshace su localización.

Este suplemento pregunta qué cambia al calcular la guía con las mismas medias redondeadas que entran en el codificador. Se conservan los contrastes de G28. No se inspeccionaron imágenes generadas ni referencias reservadas para decidir este ensayo.

## Controles

Se mantienen el ancla visual, la semilla de ruido, los adaptadores, el plan de seis pasos y el coste de adquisición. Se agregan tres trayectorias con la primera semilla nominal 708093 en cada escena. La función de ganancia y los rangos con empates coinciden con G28, con media de 0,25. Para cada posición se usa una de tres señales.

- **Volumen redondeado.** $H(y')$ con $y'=4\,\mathrm{clip}(\mathrm{round}(y/4),0,255)$ y empates al entero par. Aprovecha la misma precisión de entrada que la imagen antes de interpolar.
- **Cercanía al gris.** Media entre canales de $-(y/4-127{,}5)^2$. Es una aproximación sencilla que ordena tonos medios por encima de los extremos sin contar originales.
- **Energía local.** Media de diferencias cuadráticas respecto de los cuatro vecinos, con extensión del borde. Este tercer contraste es exploratorio.

Las tres señales se promedian en las regiones correspondientes a una cuadrícula de 16 × 16. Rangos altos reciben menor ganancia. Se comparan los errores nativos y los de la proyección en cada par de la primera semilla. Se comprueba la igualdad de las huellas del ancla, el ruido, los adaptadores, el texto y el calendario. Este suplemento usa un lote aparte. No se atribuye su coste al cálculo inicial.

Con independencia de la guía durante la generación, se añade una política de consultas basada en $H(y')$ a las de G28 y [G29](ROBUST.md). La política consulta 1 638 bloques de los 16 384 y paga su propia máscara y respuestas en cada prueba. No hay intercambio de respuestas entre estrategias.

## Predicción registrada

SHA-256 `a380e6f981809b553d03ff25af193865f0366992550dbe049e20f8c8ab34e447`. Los dos primeros controles usan solo las lecturas. Los otros esperan el examen, con 16 escenas externas y las cuatro cartas informadas aparte.

| Clave | Criterio |
|---|---|
| P1 | Media absoluta de la diferencia de ganancia entre volumen completo y redondeado <0,01 sobre las 20 escenas. |
| P2 | Al menos el 80 % de las consultas de volumen coinciden en promedio al redondear. |
| P3 | En la rama Base protegida con las dos semillas, la diferencia absoluta entre MSE medios de adquisición por volumen completo y redondeado es menor al 1 % del MSE medio proyectado sin nuevas consultas. |
| P4 | Para la primera semilla, la diferencia absoluta entre los MSE medios nativos con guía completa y redondeada es menor que el 1 % del MSE medio con guía completa. |
| P5 | Frente a la cercanía al gris con la misma semilla, el volumen completo no reduce el MSE nativo medio un 5 % o más. |

### Solo las lecturas

Al comparar [los mapas de las 20 entradas](../results/windows/map-probe.json), la diferencia absoluta media entre las ganancias calculadas con volumen completo y redondeado fue 0,001577. La cercanía al gris difirió en 0,006894 y la energía local en 0,073739. El solapamiento medio entre máscaras de volumen completo y redondeado fue del 99,07 %. Estas son comparaciones de entradas. Falta medir por separado el efecto sobre la imagen resultante.

[Señales](../vida_forge/window_round.py) · [Comprobación de las entradas](../scripts/window_probe.py) · [Ejecutor](../scripts/window_condition.py).

## English

This supplement tests a precision difference identified in review. The shared visual anchor is built from rounded averages, whereas the original log-count guidance can use the entire noisy sum. The additional protected trajectories use rounded log-count, a simple mid-gray proximity ranking and local variation. They share the first seed of the primary comparison, with independent checks of schedule, anchor and noise. A separate equal-cost acquisition strategy also uses rounded log-count. The 99.07% query overlap is an input statistic. The output contrasts must be measured separately.
