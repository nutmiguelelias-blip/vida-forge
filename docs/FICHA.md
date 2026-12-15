# Ficha reversible · Recuperar el archivo exacto

[English](TICKET.md) · [Programa](../vida_forge/sidecar.py) · [12 pares, pesos en bytes y huellas](../results/sidecar.json) · [Matemáticas](BLOCKS.md)

Una edición puede borrar información. El original y la versión editada se entregan juntos al **crear** la ficha. Para **recuperar** el original se necesitan la edición exacta y su ficha. Se verifica el archivo completo, incluidos los metadatos. La ficha puede contener una copia íntegra de los datos privados. **No está cifrada.** Guardarla junto a una versión censurada podría revelar todo lo que querías ocultar.

## Prueba local en PowerShell

Ejecuta en la raíz de este repositorio con Python 3.11. Los nombres de salida deben ser nuevos. El ejemplo usa un reloj generado con FLUX, sin fotos personales.

```powershell
python -m pip install -e .
$antes = "docs/figures/clock-12583.png"
$despues = "docs/figures/clock-12583-after.png"
python -m scripts.ficha make --original $antes --edited $despues --out ../reloj.vft
python -m scripts.ficha inspect --ticket ../reloj.vft
python -m scripts.ficha restore --edited $despues --ticket ../reloj.vft --out ../recuperado.png
(Get-FileHash $antes).Hash -eq (Get-FileHash ../recuperado.png).Hash
```

El resultado esperado es `True`. Cambia un byte de la edición y la recuperación se detiene antes de escribir el resultado. `inspect` solo comprueba la estructura y el resumen de la ficha. Crear o recuperar comprueba además los bytes originales. Los destinos se crean mediante un enlace físico atómico para impedir sobrescrituras. Se requiere un sistema de archivos que permita estos enlaces, como NTFS.

### Dos formas de guardar

- **Portátil**, predeterminada. Acepta archivos opacos hasta 128 MiB en Python, incluidos JPEG o DNG. Trabaja con sus bytes sin revelar ni interpretar el sensor. Si las versiones no comparten estructura, podría guardar el original entero y añadir 112 bytes.
- **PNG experimental**, agrega `--png-exact` a `make`. Para imágenes RGB de 8 bits, sin animación, del mismo tamaño y hasta 12,6 megapíxeles, prueba también diferencias de píxel. Solo las usa si la recodificación de la foto original, sin extras, reproduce todos sus bytes y la ficha es más pequeña. Si la mejor alternativa portátil gana, la elige. Una versión distinta del codificador PNG podría producir bytes diferentes. Conserva una copia independiente y el entorno antes de usar este modo para archivo.

Ambos métodos reconstruyen y comparan durante la creación. En recuperación se comprueban tamaños, resumen SHA-256 de la ficha, huella de la edición y huella del archivo reconstruido. Estas comprobaciones detectan corrupción accidental. Quien reescriba todo el paquete puede reemplazar sus resúmenes. Para demostrar procedencia ante un tercero conserva la huella original en un registro separado de confianza.

## Resultado acotado

Se midieron los doce pares disponibles de relojes, códigos, ediciones de estantes y carteles de la galería, a 384 × 384. Las dos propuestas de libros sin cambio se conservaron como controles y se excluyeron del ahorro. El reloj 12583 pasó de 179 892 bytes de original a una ficha experimental de 14 812 bytes, además de la edición. En este mismo ejemplo la ficha portátil ocupa 127 096 bytes con el compresor de Python utilizado.

| Diez pares con cambios | Bytes extra sobre la edición | Total con la edición | Ahorro sobre el total inicial |
|---|---:|---:|---:|
| Guardar el original | 1 800 972 | 3 379 642 | 0 % |
| Original comprimido con zlib y cabecera | 1 802 719 | 3 381 389 | −0,05 % |
| Diferencia XOR de bytes, zlib y cabecera | 1 440 432 | 3 019 102 | 10,67 % |
| Mejor modo portátil ensayado por par | 1 437 890 | 3 016 560 | 10,74 % |
| Añadiendo diferencias RGB | **421 502** | **2 000 172** | **40,82 %** |

Todas las fichas incluyen 112 bytes de estructura. El ahorro del 76,60 % compara solo las fichas RGB con el coste de almacenar los originales cuando ya existe la edición. El 40,82 % incluye 1 578 670 bytes de ediciones. Se recuperaron 24 de 24 archivos en los dos modos. Los 72 controles de truncado, alteración de ficha y cambio de edición se rechazaron. Estas medidas corresponden a correcciones localizadas en la misma cadena de codificación PNG. El uso de otras cámaras, compresores, tamaños o ediciones puede eliminar la ventaja.

```powershell
python -m pip install -r requirements.txt
python -m scripts.ficha_bench --initial docs/figures --corrections docs/figures --out ../ficha.json
python -m pytest -q tests/test_sidecar.py
```

Entorno del ensayo en Windows, Python 3.11.9, Pillow 12.1.1, zlib-ng 2.3.2 de Pillow y zlib 1.3.1 de Python. Los tiempos y las decisiones de compresión pueden variar. Los doce originales públicos y las doce ediciones se volvieron a comprobar por separado.

## Formato VFT1

Todos los enteros son sin signo y de mayor a menor peso. Sin nombres, fechas ni extensiones dentro de la cabecera. El contenido guardado puede conservar información privada del original.

| Desplazamiento | Longitud | Contenido |
|---:|---:|---|
| 0 | 4 | ASCII `VFT1` |
| 4 | 1 + 3 | Método y tres bytes cero |
| 8 | 4 + 4 | Longitudes del original y de la edición |
| 16 | 32 + 32 | SHA-256 del original y de la edición |
| 80 | Variable | Datos del método |
| Últimos 32 | 32 | SHA-256 de todos los bytes anteriores |

Los modos son 0 si ambos archivos son idénticos, 1 para copia literal, 2 para zlib del original, 3 para zlib del XOR con la edición truncada o rellenada con ceros hasta la longitud original y 4 para un prefijo y sufijo comunes. El modo 4 almacena sus dos longitudes de 32 bits y los bytes originales entre ambos. El modo 5 almacena con zlib la resta RGB módulo 256 en orden de lectura. El 6 añade una resta horizontal entre deltas consecutivos de cada fila, conservando el primer píxel. Al deshacer 5 o 6 se reconstruye el PNG con Pillow en nivel 6.

La idea de guardar diferencias con una versión disponible como referencia es conocida. [RFC 3284, VCDIFF](https://www.rfc-editor.org/info/rfc3284/) describe un formato consolidado. VFT1 es un prototipo propio y carece de compatibilidad VCDIFF. No se ha comparado exhaustivamente contra las herramientas de archivo existentes. La [prueba de longitud mínima](BLOCKS.md) pertenece a otro modelo de medición y no garantiza que VFT1 sea óptimo.
