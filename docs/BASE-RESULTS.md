# Qué aprendió la última capa de FLUX.2 Klein Base

[Protocolo previo](BASE-PROTOCOL.md) · [Informe numérico](../results/head/report.json) · [Trayectorias](../results/head/generation.json) · [Comparaciones descriptivas](../results/head/full-description.json)

## Reconstrucción parcial

Se entrenaron dos pares de matrices de rango cuatro, con 12 800 parámetros entrenables por variante. Las demás capas conservaron los pesos oficiales de [Black Forest Labs](https://huggingface.co/black-forest-labs/FLUX.2-klein-base-4B). La comparación primaria era el error RGB medio de la adaptación con penalización frente a la adaptación simple. Se cerraron las respuestas de las doce cartas nuevas antes de puntuar los tres grados de ruido por carta.

| Variante | MAE RGB | SSIM | MSE de velocidad | Daño | Reparación |
|---|---:|---:|---:|---:|---:|
| Congelada | 0,146489 | 0,662128 | 0,389045 | Referencia | Referencia |
| Simple | 0,145666 | 0,664456 | 0,381704 | 0,312 % | 0,446 % |
| Protegida | 0,145642 | 0,664654 | 0,382130 | 0,191 % | 0,279 % |

La diferencia primaria fue −0,000024, IC del 95 % [−0,000366, +0,000266]. Mejoró en cinco cartas y empeoró en siete. Con estos datos la ventaja en MAE es **inconclusa**. El daño y las reparaciones bajaron en las doce cartas. La pérdida de velocidad empeoró frente al ajuste simple (+0,000426). Frente a la rama congelada el MAE de la protegida mejoró un 0,58 % en promedio. Esta prueba entregó información parcial del original.

## Generación desde ruido

Las tres ramas se ejecutaron desde el mismo ruido gaussiano inicial con semilla 412906, cincuenta pasos, guía 4 y lado 256. Se reservaron dos archivos alternos de recuperación para reanudar el cálculo. La red procesó juntas las ramas condicionadas e incondicionadas. Cada una siguió su propia trayectoria. Los cincuenta pasos de las seis ramas de cálculo ocuparon 3 189,75 segundos de reloj en conjunto. El pico de asignación por paso registrado por PyTorch fue de 1 939 744 768 bytes, sin incluir otros procesos ni el contexto del controlador.

| Base congelada | Ajuste simple | Ajuste protegido |
|---|---|---|
| ![Base original](figures/base-frozen.png) | ![Base con ajuste simple](figures/base-plain.png) | ![Base con ajuste protegido](figures/base-protected.png) |

El texto pedía celdas aleatorias arriba a la izquierda, estrella radial a la derecha, espiral, borde inclinado, grano, formas de colores, seis caracteres y dos blancos rayados abajo. En las tres salidas se aprecia una cuadrícula regular, una estrella y grano. No se distingue una secuencia legible de seis caracteres ni una espiral clara. Aparecen cinco paneles de rayas diagonales. Es una observación visual del sistema, sin jueces humanos. Ninguna rama recibió una clave de bits secreta.

### ¿Coincide «mucho detalle» con «aleatorio»?

Al ver los resultados se tomó la región x en [12,130), y en [12,112). Cada píxel se binarizó por media de canales mayor que 127,5. Al desplazar 13 píxeles en horizontal, cambiaron de bit el 97,30 %, el 94,25 % y el 92,88 %. Al desplazar 26, solo cambiaron el 3,14 %, el 4,92 % y el 6,35 %. Es una repetición compatible con un tablero. El área y los desplazamientos se eligieron después de observar la imagen. Se trata de un diagnóstico descriptivo. No se hizo una prueba estadística de aleatoriedad ni se compararon las salidas con bits que nunca se pidieron.

Una semilla y un texto no alcanzan para declarar una mejora de generación. Los adaptadores cambian el aspecto y conservan el error de estructura. Las distancias entre versiones cuantifican el cambio, sin medir cercanía a una verdad inexistente.

## Reproducción opcional en GPU

Requiere el entorno de [FLUX](FLUX.md), el modelo Base completo y espacio local. Los siguientes comandos descargan archivos grandes solo al ejecutar la primera línea de descarga. Reutiliza una copia verificada si ya la tienes. El modo de bajo consumo requiere CUDA. La misma semilla entre versiones de CUDA o equipos distintos puede producir diferencias numéricas.

```powershell
python -m pip install -e ".[flux]"
python -m scripts.fetch_flux --variant base --model ../lab/klein-base --download
python -m scripts.head_probe text --model ../lab/klein-base --root ../lab/probe
python -m scripts.head_probe train --model ../lab/klein-base --root ../lab/probe
python -m scripts.head_probe test --model ../lab/klein-base --root ../lab/probe --replay 60c95ebe42367c132ebe6772519d1ca704e04776f7887b3fc16e0708842b9b96
python -m scripts.head_probe predict --model ../lab/klein-base --root ../lab/probe
python -m scripts.head_probe grade --model ../lab/klein-base --root ../lab/probe
python -m scripts.generate_base --model ../lab/klein-base --root ../lab/probe --out ../lab/full
```

Para revisar las figuras publicadas basta CPU y el entorno básico.

```powershell
python -m scripts.base_report --out ../full-description.json
```

## English

The protected and unprotected rank-four final projections used the same frozen features, 16 training charts and 240 updates. The primary protected-minus-simple one-step MAE difference on 12 unseen charts was −0.000024 [−0.000366, +0.000266]. Both pixel damage and repairs declined. Protected velocity MSE worsened. The protected model improved mean RGB MAE by 0.58% relative to frozen Base on partially observed images.

The triptych is a separate text-only draw from identical noise, 50 steps and guidance 4. The top-left patch looks periodic in every output. Horizontal shifts of 13 versus 26 pixels produced high versus low disagreement after binarization. Patch and lag were chosen post hoc. A single shared seed provides no evidence that the adaptation improves generation. The attention-adapter notebook is a different experiment. Its full training path was not run.
