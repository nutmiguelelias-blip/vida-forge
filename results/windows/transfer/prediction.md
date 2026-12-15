# Predicción sellada G32R · Repetición del barrido en otros objetos

15/12/2026. Todavía no conozco ninguna imagen generada ni puntuación del examen G28 a G32. Conozco los controles artificiales, la demostración de las máscaras y la calibración G32 en siete imágenes de desarrollo. El piloto del Smithsonian utilizó otros objetos de las mismas cinco categorías con otras degradaciones.

## Pregunta y coste

¿El cruce del 20 % y el comportamiento de las estrategias de un bit de G32 se mantienen al cambiar la muestra? Para evitar decidir qué repetir después de mirar un resultado se repetirá desde ahora el barrido completo de la rama de media, sin inferencias de FLUX ni entrenamiento nuevo. Esta repetición no modifica ni añade imágenes a las dieciséis de la prueba principal. Se conservarán ambos resultados.

## Predicciones

| Clave | Predicción |
| :--- | :--- |
| P1 | Con el campo de nueve bits y filtro de G31, la reducción media de MSE en los veinte objetos frente a las 1 638 lecturas por bordes será al menos del 20 %. |
| P2 | A un bit medio, ni la estrategia dispersa ni el paquete de dieciséis decisiones alcanzarán el 20 % frente al control fijo en los veinte objetos. |
| P3 | A un bit medio, la selección de posición y forma dentro de cada grupo tendrá menor MSE medio que la estrategia dispersa de nueve bits en posiciones fijas. |
| P4 | Los tres barridos ruidosos a nueve bits producirán resultados idénticos. El campo de tres bits coincidirá con el bit binario sin ruido. El filtro evitará elevar el error cuadrático de cada bloque RGB contra su media proyectada en todas las variantes de la prueba. |
| P5 | En el campo por bloque, la diferencia entre los mínimos b de cruce puntual del 20 % de G32 y G32R será como máximo de dos bits. Si no cruza uno de los dos se registrará NO. |

## Plan y reglas

Tomaremos cuatro objetos por cada tema, cestas, minerales, orquídeas, colchas y teteras, de los listados públicos recuperados del Smithsonian, en el orden ya almacenado. Se elegirá la primera fotografía marcada CC0 por registro. Se excluyen los identificadores y las huellas ya usados, recursos no disponibles, menores de 256 píxeles por lado, mayores de 3 MB, coincidencias cercanas con distancia perceptual hasta nueve bits respecto a imágenes en la selección o en catálogos anteriores accesibles fuera del examen. Antes de informar el resultado se verificará también la separación con las 16 imágenes G28, sin acceder a estas antes de abrir su examen. Si aparece un duplicado se informará y se excluirá en una sensibilidad separada, sin reponerlo a criterio del resultado. Si faltan materiales para completar una categoría se informará, sin relajar los filtros.

Se usarán el mismo recorte, sensores, orden preacordado de 169 palabras, filtro y definiciones de G32 sin elegir ningún parámetro. Se fijarán el manifiesto y las huellas antes de las reconstrucciones. El receptor leerá únicamente las sumas y el mensaje de su rama. Se cerrarán por huella las predicciones antes de comparar con los originales. La puntuación se reservará hasta el cierre de las respuestas del ensayo principal y este suplemento. Semilla raíz de simulación derivada de una clave aleatoria independiente, que se divulgará para repetir al final. Se registrará la huella de la clave sin publicar fotos ni modelos.

Se calcula 100 × (1 − media MSE del candidato / media MSE del control fijo). El control fijo pide con máscara de retorno 1 638 posiciones exactas por variación local. Se mantienen el control secundario de coste reducido, la tabla completa, 20 000 remuestreos emparejados dentro de las cinco categorías, bandas simultáneas aproximadas sobre 28 opciones, semilla del remuestreo 321589 y las reglas de G32. Se informarán las divergencias, incluidas aquellas que podrían deberse a la selección de temas. El propósito es comprobar la transferencia a objetos diferentes. No se aumenta el tamaño declarado de la muestra principal ni se pretende una validación por un equipo externo.
