# Verificación ciega del modelo discreto

[Matemática y limitaciones](MEDICIONES.md) · [Mathematics and limitations](MEASUREMENTS.md) · [Comprobaciones](../results/probes.json) · [Certificados](../results/critical-probe.json)

## Qué se aisló

El 15 de diciembre de 2026, se fijaron siete previsiones fuera de los directorios de dos resolutores. Se entregó un mismo enunciado matemático que solo contenía el dominio, el criterio de éxito, restricciones y entregables. Los dos agentes, del mismo modelo, ya habían trabajado en otras partes del proyecto. Se reutilizaron sus sesiones sin trasladarles el historial de la nueva hipótesis. Dentro de cada carpeta se exigieron hipótesis propias selladas y una entrega estructurada. El orquestador conservó los paquetes cerrados, redactó un recálculo y luego cotejó las entregas permitidas. No se publican paquetes de trabajo, conversaciones ni datos personales.

Las huellas de entrada y las hipótesis internas coincidieron en ambos casos. Ambos registros de hipótesis precedían a sus informes. Los dos paquetes quedaron cerrados antes de revisar soluciones. Los diez mínimos finitos, las máscaras testigo y los costes de las consultas adaptativas coincidieron con el cálculo del repositorio. Dos agentes con entrenamiento compartido pueden repetir los mismos errores. Estos controles sirven frente a cambios accidentales o indicios de filtración. La fecha local y un resumen criptográfico por sí solos no certifican aislamiento, ausencia de manipulación ni evaluación humana.

## Predicciones previas M24

Huella de la previsión privada contrastada con el testigo dejado por separado en la conversación antes de lanzar las dos tareas.

`3c356c269006dbd3040ce2f8d10569902ed6a38071dda6afdc7072fbcb6563fd`

| Condición | Resultado |
|---|---|
| Control binario con suma sola, 5 firmas y hasta 6 entradas | Sí |
| Peso máximo mínimo binario con error e de 4(2e+1) | Sí, prueba por separación |
| Tres consultas fijas de subconjuntos | Sí |
| Profundidad mínima 3 y media adaptativa mínima 28/16 | Sí |
| M=2 sin ruido, mínimo 8 | Sí |
| Máscara (0,1,M+1,M²+M+2) suficiente para todo M positivo | Sí, inversa directa |
| M=7 sin ruido, existe una máscara con máximo ≤54 | Sí, mínimo 52 |

El sexto punto admite una demostración muy breve. Con $v=b+(M+1)c+(M^2+M+2)d$ resulta $v-s+M=(M^2+M+1)d+(Mc+M-a)$. El último término está entre 0 y $M^2+M$. El cociente identifica d. Se descuenta su aporte a v y se divide por $M+1$ para obtener c y b. La suma identifica a. Este fue el primer diseño de [probes.py](../vida_forge/probes.py). Las dos soluciones recibidas proporcionaron una familia mejor.

## Ampliación H25

Se redactó una segunda previsión después de conocer los resultados anteriores, antes de medir los casos grandes. Se verificó su huella contra el testigo externo.

`a6e939c72b27b7f3894f2930553d12e11b943a7190109f145a9138fdc04a74a9`

La nueva nota argumenta el control de 52, la cota por separación circular, la igualdad fuera de la clase excepcional, el resultado de ocho bits y las dos unidades adicionales de la clase excepcional sin ruido. El programa recuperó un millón de bloques aleatorios con ruido en la segunda medida, sin un fallo. El análisis matemático posterior no fue parte de las dos cajas. Los seis criterios están respaldados en el modelo por el argumento escrito o la prueba indicada. Un estudio de prioridad y la revisión científica independiente siguen pendientes.

## English

Two separate sessions of the same model received a sanitized problem statement without the coordinator's predictions. Inputs and each solver's own hypotheses were hashed. Work packages were sealed before inspecting the allowed results. An additional implementation matched all ten finite optima and the adaptive query costs. Seven initial predictions, including one control, were met. The later stronger proof and large-domain checks were formulated after those results. Their six criteria include a previously known control. They have not undergone independent human review. Hashes above are local commitment records, not public timestamp authorities or evidence of priority.
