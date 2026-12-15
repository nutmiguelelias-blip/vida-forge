# Ensayo de adaptación en la última capa · Last-layer adaptation

Este estudio exploratorio es independiente del examen 1. Se define después de sus resultados y antes de entrenar en el nuevo conjunto. El objetivo es comprobar si se puede dirigir una actualización pequeña del modelo Base y si generaliza en un paso de reconstrucción con información parcial.

## Diseño

Se usa [FLUX.2 Klein Base 4B](https://huggingface.co/black-forest-labs/FLUX.2-klein-base-4B) con revisión y huellas en [el manifiesto](../data/base-files.json). La salida de la última capa lineal es v = W h. En la versión adaptada se evalúa v' = W h + B A h. W queda congelada. A tiene 4 filas por 3072 columnas. B tiene 128 filas por 4 columnas. Se aprenden 12 800 parámetros. Los pesos originales y los dos adaptadores se mantienen separados. Se trata de LoRA en la proyección final, una ruta distinta al adaptador PEFT de atención del cuaderno 03. El ajuste directo de dos matrices está inspirado en [Hu y colaboradores](https://arxiv.org/abs/2106.09685).

La entrada del transformador se forma a partir de una representación comprimida z del original y ruido gaussiano ε. Para t en 0,25, 0,55 y 0,85 se construye z(t) = (1−t)z + tε. La velocidad objetivo es ε−z. Se usa una sola realización de ruido por escena en los tres niveles, con el mismo texto genérico para todas las cartas. La descripción omite el código, la matriz y la semilla. Los datos de entrenamiento comprenden 16 cartas de 256×256 con ruido propio, una distribución procedimental conocida. Los vectores h y las velocidades del modelo se calculan una vez por nivel y permanecen congelados. Cada uno de los 240 pasos en CPU toma una escena con sus tres niveles. Los dos adaptadores tienen idéntica inicialización y orden de lotes.

### Comparaciones

- Base mantiene la salida original.
- Simple optimiza MSE de la velocidad.
- Protección añade cuatro veces la media de los aumentos positivos en MSE respecto a Base, restringidos al cuartil de posiciones latentes con menor error inicial de cada ejemplo. Los ceros de las demás posiciones también forman parte del denominador.

El criterio principal es el cambio en error RGB medio entre Protección y Simple sobre doce cartas nuevas. También se informan el error respecto a Base, MSE de velocidad, SSIM, daño y reparación según los cortes del [primer ensayo](PROTOCOL.md), usando Base como ancla. Todos los resultados se informarán aun si son negativos. La incertidumbre se estima sobre doce escenas, con los tres niveles agrupados por carta. Los umbrales de fidelidad se calculan sobre píxeles y la penalización actúa en el espacio latente. Su equivalencia no está garantizada.

### Separación y límites

Después del ajuste se genera otra semilla aleatoria de 256 bits. Se guardan los objetivos del examen fuera del directorio de entrada y se cierran las predicciones por huella antes de calificar. La predicción recibe z(t), h, t y la velocidad inicial. Recupera una aproximación z estimada = z(t) − t v' y la decodifica con el autoencoder. El ruido y la referencia exacta quedan fuera del proceso de predicción. El programa que prepara z(t) sí debe ver la referencia. Los pesos se excluyen de la publicación.

Una estimación de un paso a partir de una entrada parcialmente observada tiene un alcance distinto a la generación desde ruido puro. Solo se justifica una prueba posterior de generación completa si alguna variante reduce MAE RGB respecto de Base sin señales de inestabilidad. Esa prueba, si se realiza, debe informarse por separado y sin emplear las cartas del examen para ajustar el modelo.

## English

This exploratory experiment was specified after the restoration pilot, before training on the new data. Freeze the Base 4B trunk. Train two independent rank-four adapters to its last linear projection on cached features from sixteen synthetic charts. The shared prompt never contains the key. Each chart is measured at three noise levels with coupled noise. One adapter minimizes velocity MSE. The second adds a penalty on regressions within the initially best quartile of latent positions. Both use 240 matched updates. Their outputs stay separate from the original weights.

After fitting, draw a fresh key for twelve unseen charts. Lock predictions before scoring them. The primary comparison is mean RGB MAE of protected minus plain adaptation. Report both relative to frozen Base, alongside velocity loss, SSIM, collateral damage and repair. Resample scenes, grouping all three levels. One-step reconstruction uses partial information about the actual image. It cannot establish text-to-image gains. A separate full run is justified only if an adapter improves RGB MAE over frozen Base and remains numerically stable.
