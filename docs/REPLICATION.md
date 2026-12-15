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

## Resultados

Se publicaron el [protocolo con las huellas de entrada](https://github.com/nutmiguelelias-blip/vida-forge/commit/c3a2e20df024df35724c94286418a7dc8e2610f5) y el [cierre de las respuestas](https://github.com/nutmiguelelias-blip/vida-forge/commit/4f88706483ded5da6f64f8dbb71bc6caece0c2cd) antes de la calificación. Los [datos por caso](../results/museum/rows.csv) y el [resumen con la clave revelada](../results/museum/report.json) incluyen las 160 observaciones y las 1 600 evaluaciones.

| Medida | D0 | D | Diferencia pareada D−D0, IC 95 % |
|---|---:|---:|---:|
| Error absoluto medio | 0,019323 | 0,018484 | −0,000839 [−0,001009, −0,000674] |
| Daño | 1,2976 % | 1,0281 % | −0,2695 [−0,3701, −0,1777] puntos |
| Reparaciones | 1,3031 % | 0,8123 % | −0,4909 [−0,5510, −0,4316] puntos |
| Cambios | 82,0665 % | 82,0115 % | −0,0549 [−0,1529, +0,0060] puntos |

La reducción relativa de error fue del 4,34 %. Disminuyó en 19 de 20 objetos y en cuatro de cinco inicializaciones. La semilla 845210 empeoró el error promedio en 0,000156. También empeoró la exposición al promediar semillas (+0,000306). El daño se redujo en los 20 objetos. La protección redujo las reparaciones en los 20. Las hipótesis numéricas sobre error y daño reciben apoyo en la media de esta muestra. Escoger una sola semilla favorable habría exagerado el resultado.

## Repetición

```powershell
python -m pip install -r requirements.txt
python -m scripts.repeat_fit --models ../lab/museum-models
python -m scripts.replication prepare --run ../lab/museum-exam --data ../lab/museum-images --download --replay 8953f65da854ca29a8b8d2c0e7ec11ec4fa5e2ab90d171e046b0d23ec2dfb9de
python -m scripts.replication predict --inbox ../lab/museum-exam/inbox --models ../lab/museum-models --out ../lab/museum-exam/predictions
python -m scripts.replication grade --run ../lab/museum-exam --data ../lab/museum-images --out ../lab/museum-exam/public
```

La opción `--replay` reproduce un examen ya revelado. Omítela y elige una carpeta de ejecución nueva para cambiar la semilla. El conjunto de objetos seguirá siendo el mismo. Los tiempos del equipo cambian las huellas que incorporan duraciones. Compara también las matrices, los parámetros de las redes y las filas de métricas. El suministro de las imágenes a 768 píxeles depende del [Smithsonian](https://www.si.edu/openaccess/faq).

## English

This exploratory follow-up used 20 external CC0 object images from Smithsonian Open Access. Four distinct objects per category were tested with eight degradations and five matched training initializations per objective. We averaged over degradations and initializations before resampling objects within categories. The protected network reduced mean absolute error by 4.34% and pixel damage by 20.77% relative to the unprotected network. Repairs also fell by 37.67%. One training seed and the exposure condition had worse mean absolute error. These intervals condition on the five categories and the five trained pairs. They do not estimate all uncertainty about training or future sources.
