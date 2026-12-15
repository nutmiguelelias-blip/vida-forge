# Enviar una imagen pequeña · Herramienta local de Forge

**Paquete experimental con pérdida.** El emisor prepara un recorte RGB de 256 × 256. El receptor lo abre sin el original. Ambos deben tener la misma versión del código y las siete imágenes públicas de práctica. El archivo contiene 61 440 bytes de primeras lecturas y 2 048 bytes adicionales. El total equivale a **7,75 bits por píxel RGB**. Un bit por bloque es el coste medio del canal adicional, no el coste de toda la foto.

## Primera prueba

Abre PowerShell en la raíz de vida-forge con Python 3.11. La preparación inicial descarga los paquetes y siete archivos públicos de práctica. Las órdenes posteriores para codificar o abrir una imagen funcionan localmente, sin enviar tus fotos a internet. Si un comando dice que la carpeta ya existe, elige un nombre nuevo. La herramienta conserva tus salidas anteriores.

```powershell
python -m venv ../demo-vida
$py = (Resolve-Path ../demo-vida/Scripts/python.exe).Path
& $py -m pip install numpy==2.3.5 Pillow==12.1.1 scipy==1.16.3
& $py -m scripts.fetch_data --dest ../datos-vida --split dev
& $py -m scripts.photo_packet demo --training ../datos-vida --out ../ejemplo-vida
& $py -m scripts.photo_packet decode --training ../datos-vida --packet ../ejemplo-vida/imagen.vfg --out ../otra-copia.png
```

La carpeta de ejemplo incluye el patrón de prueba, la propuesta de contexto, el control de bordes, la salida decodificada, el paquete y un resumen en JSON. La última orden lee únicamente el paquete y los materiales compartidos. Comprueba que `otra-copia.png` y `recibida.png` coinciden. Si deseas validar el paquete entero, pasa a la lectura `--sha256` seguido de la huella que imprimió el emisor y que hayas conservado por separado. El archivo por sí mismo solo incluye una comprobación accidental CRC32 en el canal auxiliar, sin cifrado. No lo publiques si la foto es privada.

## Con una imagen propia

```powershell
& $py -m scripts.photo_packet encode --image ./prueba.jpg --training ../datos-vida --out ../ejemplo.vfg
& $py -m scripts.photo_packet decode --packet ../ejemplo.vfg --training ../datos-vida --out ../resultado.png
```

También puedes añadir `--image ./prueba.jpg` a `demo` para obtener la comparación completa. Se admiten imágenes fijas JPEG, PNG y WebP de hasta 50 megapíxeles. Se aplica la orientación, se compone la transparencia sobre blanco y se toma el centro cuadrado con filtro Lanczos. No conserva metadatos, bordes excluidos, profundidad alta, perfiles de pantalla ni el archivo original. Para la conservación exacta de dos versiones existe [Ficha reversible](FICHA.md).

## Un ejemplo comprobable

| Patrón de 72 pares y cruz | Control de bordes | Paquete recibido |
| --- | --- | --- |
| ![Original](figures/packet/original.png) | ![Control](figures/packet/bordes.png) | ![Paquete](figures/packet/recibida.png) |

En el [registro de la prueba](../results/digital/demo.json) el control de bordes dio MSE 958,2931. El paquete dio 128,5345, un 86,59 % menos. Solo 8 362 de los 16 384 bloques quedaron idénticos. Es una demostración de la carta sintética, no una promesa para fotografías. La semilla y el desempate se fijan en Python y pueden diferir de la demostración del navegador. El emisor conoce la imagen antes de simular el sensor. [Cómo se asignan los bits](DIGITAL-TEST.md).

Se validó el entorno de referencia en Windows. Si otra combinación de bibliotecas no reproduce la huella de la calibración, el programa se detiene. La semilla de la simulación, las versiones y los datos para instalar el algoritmo no forman parte del tamaño indicado. Los píxeles RGB de la salida, al contrario de los bytes de la foto original, son el objeto de la comparación.

## English

The CLI produces a lossy 256 × 256 centre crop from a still JPEG, PNG or WebP. The full packet contains 63,488 bytes. Both ends require the shared software and the same seven public calibration inputs. The setup commands above fetch these files once. After installation, encoding and decoding work offline, with no transfer of user images. A second process can decode without the original. Keep a separate SHA-256 digest to check the whole packet and retain the original if archival integrity matters. The chart example is a controlled demonstration.
