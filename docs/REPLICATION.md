# Segunda muestra externa · Smithsonian

El primer examen y las diez fotos externas ya se habían calificado. Para poner a prueba su conclusión principal, se congeló una segunda comparación en otras 20 fotografías. Esta réplica es exploratoria. La preparamos después de conocer la dirección del primer resultado.

## Qué queda fijo

- Cinco grupos con cuatro objetos CC0 distintos por grupo. Cestas, minerales, orquídeas, colchas y teteras. La unidad estadística es el objeto. Ninguna de estas imágenes sirve para entrenar.
- Ocho degradaciones por objeto, lado de 192 píxeles. La clave aleatoria queda comprometida con SHA-256. El predictor usa únicamente las mediciones opacas, los parámetros del operador y sus modelos. El aislamiento es lógico y auditable en el código. Los procesos comparten el equipo.
- Dos objetivos de entrenamiento, D0 y D. Se repiten con cinco inicializaciones, cada una emparejada en datos, orden y presupuesto. Se incluye la inicialización del piloto. El resto del código del primer examen se conserva. Se cerrarán todas las predicciones antes de puntuar.
- Hipótesis principal direccional. D disminuye el error absoluto medio (MAE) y la frecuencia de daño respecto a D0. Se publican también reparaciones y fracción de píxeles modificados, incluso si disminuyen. El daño cuenta píxeles que pasan de error RGB medio ≤ 0,025 con E a > 0,05. La reparación cuenta el paso inverso. Se divide entre **todos** los píxeles.
- Primero se promedian operadores e inicializaciones por objeto. Después se estima la diferencia pareada D menos D0. Los intervalos de percentiles 2,5 y 97,5 usan 10 000 remuestreos de cuatro objetos con reemplazo dentro de cada grupo. Semilla 184935. No se trata a los recortes, operadores, píxeles o inicializaciones como objetos adicionales. La incertidumbre por selección de temas y por nuevas semillas no está incluida.
- No se ajustan umbrales ni pesos con esta muestra. Medir la fidelidad numérica responde solo a una parte del problema. La percepción humana requiere un estudio adicional.

## Alcance

Los 20 registros tienen identificadores de objeto, imagen y hash diferentes. Se compara una huella de luminancia entre imágenes y se rechazan distancias de Hamming ≤ 6. Esta prueba puede omitir derivados. Revisa la [procedencia](../data/museum.json), el [compromiso](../results/museum/commitment.json) y las [huellas de las diez redes](../results/museum/seeds.json). Los originales se descargan desde Smithsonian y se verifican fuera de Git. Si el servidor cambia los bytes, el examen se interrumpe.
