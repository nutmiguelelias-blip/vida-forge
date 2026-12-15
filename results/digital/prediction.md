# Predicción sellada G35 · El lugar de cada cambio también cuesta

15/12/2026. Suplemento digital separado de G34. El examen de medición sigue su guion original. Para preguntar si la mejora se puede explicar en parte por cómo se comprimen las pistas se crea una comparación que admite acceso directo del emisor al RGB de referencia. No se usa el detector de conteo ni se pretende equivalencia de presupuesto de luz. No se modifica el criterio ni el conjunto de rivales de las predicciones anteriores.

## Qué se sabe

Los cuatro ejemplos de práctica conocidos son bulb, dog, flowers y grass de GB82. El primer intento P35, con una tabla de niveles comprimida con DEFLATE, dio MSE medio 79,02983 frente a 91,49704 para las 1 638 observaciones de bordes, una mejora del 13,62581 %. Se exploraron órdenes y umbrales en esas cuatro fotos. La receta final, en vida_forge/digital.py antes de este registro, dio MSE 53,320105 y 41,72478 % de reducción. Se conocen los resultados de los otros métodos en el piloto de 20 y su ejemplo histórico. No se ha ejecutado todavía la nueva receta en los otros 16 ni en Earthrise. No se han consultado las puntuaciones de las 80 imágenes nuevas de G34. Se conocen solo el catálogo y las fases de trabajo del emisor. No se utilizarán las referencias de G28 a G33.

## Qué se está midiendo

Se pregunta si un código digital de un bit adicional por bloque en promedio mantiene la meta del 20 % frente a las consultas exactas. Se usa la misma y por foto, ruido de la primera suma, RGB de referencia, importe, filtro de duplicados, unidades, grupos y remuestreo que en G34. El emisor recibe x e y. Al receptor solo le llegan la lectura inicial y los 2 048 bytes. No hay píxeles, información de ubicaciones o metadatos laterales gratuitos. Se comparte una biblioteca ajustada antes sobre las siete fotografías públicas. La clave para aplicar la regla general es que el número de un subconjunto de k posiciones entre n puede codificarse en techo(log2 C(n,k)) bits, además de comunicar k. Esto es codificación enumerativa, técnica conocida.

## Predicciones

| Clave | Predicción |
| :--- | :--- |
| P1 | Control. Las cuatro fotos de práctica reproducirán la reducción de 41,72478 % redondeada a cinco decimales con el método full, 2 048 bytes de cada paquete y cero diferencias en RGB entre dos decodificaciones. |
| P2 | En las imágenes admisibles de G34, R(full,edge) será al menos 20 % y su límite inferior del intervalo emparejado del 95 % llegará al 20 %. |
| P3 | R(full,wave) y R(full,oracle) serán positivas y la primera alcanzará al menos 5 %. Se comparan presupuestos de mensajes, no de medición física. |
| P4 | R(full,ctx_edge) será de al menos 10 %. En al menos una de las imágenes el MSE de full será mayor que el de edge. |
| P5 | La diferencia absoluta relativa entre full y el plan sencillo one será menor del 5 % respecto a one. El plan one usa el desplazamiento 0,06 y sin otro ajuste de dirección. |
| P6 | Las variantes de orden por amplitud con desplazamiento 0,06 e índice explícito superarán en MSE medio a la versión en orden de posición sin desplazamiento y al control inicial P35. |
| P7 | El total de bloques RGB exactos con full será inferior al del control de 1 638 consultas exactas aunque pueda bajar el MSE global. |
| P8 | En las tres rotaciones del ejemplo cromático de G33 se obtendrá al menos 20 % de mejora frente al control por bordes usando la pérdida de la familia equilibrada, cobrando ahora también el eje y la amplitud, y conservando un solo bit físico medio. |
| P9 | En el lote nuevo, el MSE medio será menor que el de codificar la diferencia de luminancia con JPEG o WebP al mismo precio. |

## Receta fijada

El método candidato es full. Se calculan discrepancias de Haar respecto al mismo predictor previo de contexto. Para ignorar cambios demasiado pequeños se ensayan los valores predeterminados 0, 0,03, 0,06, 0,10, 0,17, 0,25 y 0,40. Los topes son 1, 3, 7 y 255. Hay tres direcciones de diferencias cromáticas y una dirección común de brillo. Se admite un canal de signos sobre la esquina con amplitud global y 14 272 posiciones prefijadas. Se estiman los costes exactos y se conservan hasta las tres mejores propuestas distintas por ganancia de error antes del recorte. El emisor compara sus errores reales tras decodificarlas y elige la mejor, incluyendo enviar el contexto intacto. Se transmiten eje, modo y paso. La regla de selección no puede usarse para mejorar retroactivamente los resultados del detector de dos rondas. El control por signos y la codificación general emplean 32 bits de cabecera, 32 de comprobación, 14 272 para el cuerpo y 2 048 de redundancia. Cada entero de 16 bits sufre una perturbación independiente de −1, 0 o 1. Se desglosan el coste real, el relleno y el tiempo.

Se añadirán los controles del piloto inicial, raster, sort, one y gray. Como referencias clásicas se codificará la diferencia promedio de los canales respecto a la predicción con desplazamiento 128 y factor de contraste elegido entre 0,5, 1, 2 y 4, probando calidad entera de 1 a 100 en JPEG y de 0 a 100 en WebP. Elegir la menor pérdida de RGB completo entre archivos que quepan, con alternativa del contexto sin cambios y cobro de la variante, factor, longitud y comprobación. Se excluye el coste de distribuir el algoritmo común para todos los casos y se informa el coste de búsqueda. Las hipótesis G34 quedan sin alterar.

## Criterios

R(A,B) es 100 veces uno menos el cociente entre los MSE medios de A y de B. El caso principal es P2. Indicar cruce puntual, sostenido si el límite inferior llega al umbral, evidencia contraria si el superior está por debajo, o inconcluso. Las demás son pruebas secundarias. Se vuelve a seleccionar el menor error medio en cada una de las 100 000 réplicas emparejadas de G34 dentro de categorías, con semilla 34261215, al comparar familias. Se informará el límite simultáneo para los comparadores digitales, el detector y los otros rivales del mismo tamaño. Se publican códigos y huellas de salidas antes de abrir la calificación. No se atribuirá este resultado a la generación de detalles de un JPG sin otra fuente, a la física cuántica ni a un modelo de aprendizaje sin información adicional.
