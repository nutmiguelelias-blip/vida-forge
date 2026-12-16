# Laboratorio de restauración · Restoration lab

## Español

Abre [index.html](../index.html) desde una copia local del proyecto con JavaScript activo. Elige un experimento, arrastra la división o pulsa Tab hasta enfocarla y usa las flechas. **Detalle ×2** amplía el cuadrante superior derecho. Las medidas siempre corresponden a la imagen completa. **EN** conserva la selección. No hace falta un servidor, conexión, entrada personal ni GPU. Los enlaces a GitHub requieren conexión.

Prueba **Reducción a la mitad**. Los bloques de 2 × 2 se sustituyen por su media. Antes se repite cada píxel y después se interpola con una función cúbica. En esta carta, el error absoluto medio (MAE) sube de 0,0730 a 0,0898. Ahora prueba **Desenfoque**. El filtro inverso reduce el MAE de 0,1193 a 0,0359. Son ejemplos didácticos públicos de una sola escena, ajenos al examen. No miden rendimiento general, aprendizaje ni generación.

- **Error** usa la referencia. Para cada píxel promedia en los canales RGB el valor absoluto de la diferencia entre la restauración clásica y el original.
- **Incertidumbre** muestra un indicio sin referencia. En cada canal resta el mínimo del máximo de tres configuraciones del método y promedia los tres rangos. Puede valer cero cuando todas coinciden en un error. No estima una probabilidad calibrada.
- Los dos mapas usan la misma escala lineal de color. El azul oscuro vale cero y el amarillo agrupa valores desde 0,25 hasta 1.
- **Dos originales** muestra una imposibilidad. Los originales A y B difieren en todos los píxeles. Tras promediar cada bloque de 2 × 2, ambas matrices son idénticas. El programa verifica igualdad exacta antes del redondeo a PNG. Ni siquiera acertar todos los píxeles por casualidad probaría que la observación permite distinguirlos.

### Seis pruebas en la portada

| Herramienta | Prueba corta |
| --- | --- |
| [Decidir](../web/decidir.html) | Elige un dibujo y observa si hay otra respuesta con las mismas lecturas. |
| [Cartas generadas](../web/nativas.html) | Compara las 30 salidas de los generadores y revisa qué leyó el detector. |
| [Evidencia](../web/evidencia.html?study=digital) | Cambia de método y de rival. Abre tanto las mejoras como las pérdidas, o descarga las cifras. |
| [Peso de la máscara](../web/peso.html#probar) | Resta una unidad al peso mayor y busca dos originales que se confundan. |
| [Dos lecturas](../web/lecturas.html) | Guarda un código y comprueba que puedes recuperar las dos lecturas. |
| [Cuatro casillas](../web/redondeo.html) | Pulsa 14 y 18. Compara un cambio seguro con una lectura que conviene dejar pendiente. |

El [laboratorio sin conexión](https://github.com/nutmiguelelias-blip/vida-forge/releases) incluye los artículos en PDF. Extrae el ZIP completo antes de abrir la portada. Los enlaces a las fuentes externas requieren Internet.

### Reproducción

Con las dependencias del proyecto instaladas, ejecuta desde la raíz del repositorio

```sh
python -m scripts.make_web_demo
```

Este comando regenera los 20 PNG y las medidas de [data.js](../web/demo/data.js). Usa la semilla pública 4711 para la carta de 256 × 256 y el par de 128 × 128, y 4712 para el ruido. Cada restaurador recibe exclusivamente la observación y los parámetros públicos. Se comparan las salidas de `simple` y `classic` con la referencia original antes de cuantizar los PNG. El mapa de desacuerdo añade `weak` y `strong`. Las versiones de las bibliotecas, incluida la tipografía predeterminada de Pillow, pueden afectar la reproducción exacta. Consulta [restauración](RESTORE.md), [evaluación](EVALUATOR.md) y [patrones](PATTERNS.md).

Para comprobar la interfaz, recorre los cinco experimentos en ambos idiomas, alterna todas las vistas y activa la ampliación. Comprueba que al cambiar de escena se restablecen la comparación y la escala. Prueba el teclado en escritorio y el arrastre en móvil. Verifica que la tabla conserve los mismos números al cambiar de vista.

## English

The six links under the main comparison open [the four-tile puzzle](../web/decidir.html?lang=en), [30 generated charts](../web/nativas.html?lang=en), [the results explorer](../web/evidencia.html?lang=en&study=digital), [the weight experiment](../web/peso.html#en) [the joint archive](../web/lecturas.html#en) and [the safe correction experiment](../web/redondeo.html?lang=en). In the results explorer, change both the candidate and the baseline and check the losses alongside the wins. Extract the entire [offline ZIP](https://github.com/nutmiguelelias-blip/vida-forge/releases) to use the tools and PDFs locally. External references require an Internet connection.

Open [index.html](../index.html) locally with JavaScript enabled. Select an experiment and drag the divider, or focus it with Tab and use the arrow keys. **Detail ×2** magnifies the top right quadrant. Metrics always cover the full image. The viewer runs offline without a server, GPU or personal input. The GitHub links require network access.

Try **Half resolution**. Cubic interpolation increases MAE from 0.0730 to 0.0898 compared with repeating each observed pixel. In **Blur**, inverse filtering reduces MAE from 0.1193 to 0.0359. These are public teaching examples from one chart, separate from held-out evaluation. They cannot establish general performance or learning.

- **Error** shows per-pixel RGB mean absolute error of the classical restoration against the original.
- **Uncertainty** shows the per-channel range across three settings, averaged over RGB. This reference-free proxy can vanish even when all settings fail. It is not a calibrated probability.
- Both maps use the same linear colour scale from dark blue at zero to yellow at 0.25 and above.
- **Two originals** differ at every pixel yet have exactly equal 2 × 2 block averages. The script checks exact equality before PNG rounding. The shared observation alone cannot tell the two originals apart.

With the project dependencies installed, run `python -m scripts.make_web_demo` from the repository root to rebuild the 20 PNGs and data.js. Seed 4711 generates the 256 × 256 chart and 128 × 128 pair. Noise uses seed 4712. Restorers see only the measurement and public parameters. The evaluator compares `simple` and `classic` against the original before PNG quantisation. Disagreement also uses `weak` and `strong`. Library versions, including Pillow's default font, can affect exact reproduction.

For a manual check, cycle through every view in both languages, zoom in and switch scenes. Check that switching scenes resets zoom and comparison, and that changing views preserves the scene metrics. Try keyboard input on desktop and touch dragging on mobile.
