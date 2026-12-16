# Si el objetivo es guardar una foto completa

[Comparación por archivo](../results/whole-file/files.csv) · [Resultados](../results/whole-file/summary.json) · [Verificador](../review/archive_check.py) · [English](#english)

**En las 80 imágenes, JPEG 4:4:4 produjo menos error que el paquete de V.I.D.A. bajo un tope de 63 488 bytes.** Esta comprobación se añadió después del examen. Es una pregunta de archivo diferente de la [prueba de la pista adicional](DIGITAL-TEST.md).

En la prueba de medición ya se habían dedicado 61 440 bytes a las sumas por bloque. Solo podían enviarse otros 2 048 bytes. En el control de archivo libre se deja al codificador invertir todo el espacio en el recorte RGB. No tiene la obligación de preservar las sumas. Las fotos son exactamente los mismos recortes de 256 por 256 usados en G34 y G35.

## Gasto permitido y resultados

| Formato | Tope de archivo | Mediana en bytes | MSE medio | Mejor que el paquete digital | Fotos exactas |
|---|---:|---:|---:|---:|---:|
| VIDA, sumas y pista | 63 488 | 63 488 | 75,955 | Referencia | 0 |
| JPEG 4:2:0 | 63 488 | 55 821,5 | 12,187 | 78/80 | 0 |
| JPEG 4:4:4 | 63 488 | 58 260 | 3,000 | 80/80 | 0 |
| WebP | 63 488 | 37 924 | 12,593 | 80/80 | 9 |
| JPEG 4:2:0 protegido | 55 544 | 51 128 | 12,684 | 78/80 | 0 |
| JPEG 4:4:4 protegido | 55 544 | 52 270 | 4,377 | 80/80 | 0 |
| WebP protegido | 55 544 | 36 854 | 12,839 | 79/80 | 4 |

MSE es el error cuadrático medio en RGB de ocho bits, calculado por fotografía. Para JPEG 4:4:4 la reducción frente al paquete digital fue 96,05 %, con intervalo percentil emparejado del 95 % de 95,15 a 96,86 %. Con protección fue 94,24 %, de 92,96 a 95,40 %. Se usaron 100 000 remuestreos por escena dentro de ocho grupos, semilla 901632. Este control es retrospectivo. Una foto exacta significa igualdad de todos los componentes del recorte, sin afirmar igualdad del archivo de procedencia.

## Cómo se escogió el archivo

El codificador tiene acceso a la referencia. Prueba 100 niveles de calidad de cada variante JPEG, con optimización de tablas, y 101 valores de calidad con pérdida de WebP, además de su modo sin pérdida. Entre las propuestas que caben se conserva la de menor error cuadrático, con desempate por menor longitud y después por la etiqueta de calidad. Se trata de una búsqueda costosa en el emisor. En 4:4:4 se conserva la resolución espacial de los componentes de color que el submuestreo 4:2:0 reduciría. El precio incluye la cabecera propia de cada formato.

La primera alternativa utiliza un canal digital sin errores nuevos. La protegida divide todo el límite en 31 744 palabras de 16 bits, cada una con 14 bits útiles. Hay 55 552 bytes antes de la protección y se reservan ocho para versión, tipo, longitud y CRC32. Cada índice j se transmite como 3j + 1 antes de una perturbación entera de hasta una unidad. Se añade relleno y se leen los 63 488 bytes. El receptor recuperó exactamente los archivos comprimidos tras esa perturbación. Esta configuración permite rediseñar el canal completo, a diferencia del instrumento que entrega sumas.

## Reproducción

En Windows con Python 3.11.9, Pillow 12.1.1 y los [componentes registrados](../results/whole-file/metadata.json) el primer intento de optimizar un JPEG agotó el espacio temporal de escritura tras 17 imágenes. Se aumentó el bloque temporal de Pillow a 1 MiB durante la escritura y se repitieron las 80 fotos en otra carpeta. Las 17 filas de origen, sus seis configuraciones y sus huellas coincidieron. Los tiempos del intento interrumpido se excluyen. La segunda revisión regeneró los 480 archivos elegidos y contrastó longitudes, SHA-256 y pérdidas.

Para recalcular la tabla agregada sin fotos basta la primera línea. Para reproducir la búsqueda hay que reconstruir el examen con las imágenes bajo sus respectivas licencias y sus parámetros publicados. Sustituye la carpeta del laboratorio por la de esa reproducción.

```bash
python -m review.archive_check
python -m scripts.archive_control --lab ../vida-forge-lab --out ../control-nuevo
python -m review.archive_check --lab ../vida-forge-lab --source ../control-nuevo
```

Este resultado limita la aplicación. La pista ayuda a un receptor que ya dispone de las sumas y que puede pedir información al emisor. Si solo se quiere almacenar una foto y se controla todo el archivo, los formatos convencionales son mejores controles de partida. Ningún resultado se traslada automáticamente a otras resoluciones, implementaciones, criterios perceptuales o costes de cálculo.

## English

This post hoc test changes the task. G35 requires 61,440 bytes of previously acquired sums and permits a 2,048-byte refinement. A full-file encoder may allocate all 63,488 bytes freely and has no obligation to reproduce the sums. We reused the same eighty 256 × 256 RGB references. We compared files rather than just the residuals of the G35 predictor.

JPEG 4:4:4 achieved mean MSE 3.000 versus 75.955 for the measurement packet. It beat that reference on all 80 images. A second channel protected fourteen bits per sixteen-bit word and counted an eight-byte header. It permitted a 55,544-byte file within the same wire limit. Protected JPEG 4:4:4 still achieved 4.377 and won all 80 comparisons. The relative reductions in MSE were 96.05% and 94.24%. These are comparisons at an equal upper bound on storage, with different acquisition assumptions. The sender searched the permitted quality levels against the original and the verifier re-encoded all 480 selected files. No new images were added to the repository. The findings favour standard file encoders when all bytes are freely assignable.
