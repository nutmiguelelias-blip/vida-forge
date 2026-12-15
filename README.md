# V.I.D.A. Forge

**¿Cómo saber si una imagen recupera detalle o lo inventa?** Arrastra el separador en el [laboratorio interactivo](https://nutmiguelelias-blip.github.io/vida-forge/). Mira la misma carta con desenfoque y con reducción a la mitad. Después abre el caso de dos originales con una misma medición.

[Abrir en Hugging Face](https://huggingface.co/spaces/Mikimouse2298/vida-forge) · [Ficha reversible](https://nutmiguelelias-blip.github.io/vida-forge/ficha.html) · [Mediciones](https://nutmiguelelias-blip.github.io/vida-forge/medir.html) · [Pruebas en Lean](formal/conexiones/GUIA.md)

[Guía del visor · ES / EN](docs/VIEWER.md) · [Protocolo](docs/PROTOCOL.md) · [Datos](docs/DATA.md) · [Antecedentes](docs/ANTECEDENTES.md) · [Related work](docs/RELATED_WORK.md)

Proyecto experimental independiente. Incluye un [evaluador](docs/EVALUATOR.md), [restauradores clásicos](docs/RESTORE.md), una red pequeña, un [selector de correcciones](docs/CORRECT.md) y [pruebas procedurales](docs/PATTERNS.md). La generación con [FLUX.2 Klein](docs/FLUX.md) y los [adaptadores LoRA](docs/LORA.md) son módulos opcionales.

## Examen 1

En diez fotos externas de GB82, cada una con ocho degradaciones, la red entrenada para conservar píxeles fiables redujo el daño del 0,391 % al 0,153 % frente a la misma red sin esa penalización. El error absoluto medio bajó un 12,7 %. La red también reparó menos píxeles, del 1,105 % al 0,639 %. La ventaja de la corrección local sobre el método clásico fue inconclusa. Las cifras corresponden al restaurador propio con una sola inicialización.

[Resultados por imagen](results/exam-v1/rows.csv) · [Resumen y semilla revelada](results/exam-v1/summary.json) · [Auditoría independiente de la sesión](review/INDEPENDENT.md)

## Prueba local

Abre `index.html` o usa Python 3.11 en un entorno vacío desde la raíz. La prueba del visor funciona sin descargar modelos.

```powershell
python -m pip install -e .
python -m scripts.make_web_demo
```

## Experimento de restauración

El directorio hermano `../lab` conserva los pesos y las respuestas fuera de este repositorio. El siguiente ejemplo crea un examen sintético nuevo. Se ejecuta en CPU. Cambia la carpeta de examen para repetirlo con otros patrones.

```powershell
python -m pip install -r requirements.txt
python -m scripts.train --models ../lab/models
python -m scripts.exam prepare --run ../lab/test1 --data ../lab/data
python -m scripts.predict --inbox ../lab/test1/inbox --models ../lab/models --out ../lab/test1/predictions
python -m scripts.grade_fresh --run ../lab/test1 --data ../lab/data
python -m scripts.summary --run ../lab/test1 --out ../lab/test1/public
python -m pytest -q
```

## English

[Open the lab](https://nutmiguelelias-blip.github.io/vida-forge/) and select EN. Compare a blurred chart and a downsampled one. Both look sharper after processing, yet an image can lose fidelity. Two distinct originals can even give the same measurement. The commands above train two CPU restorers on synthetic images, create a fresh challenge, lock predictions and grade them in a separate process. [Read the evaluation protocol](docs/PROTOCOL.md).

## Licencia · License

Código original y patrones propios bajo [MIT](LICENSE). Las licencias de imágenes, datos, fuentes, bibliotecas y modelos siguen siendo independientes. Este repositorio excluye pesos y fotos fuente. Original code and original chart designs are MIT licensed. Third-party assets retain their own terms. Model weights and source photographs are excluded.

## ¿Me invitas un café? ☕

Si esta herramienta te sirvió, [invítame un café de **50 MXN** en Ko-fi](https://ko-fi.com/01393067). ¡Que si no, me muero de hambre! JAJAJAJ 😄

La aportación es voluntaria. La herramienta sigue siendo gratuita y de código abierto.

## Buy me a coffee ☕

If this helped you, [buy me a coffee for **50 MXN** on Ko-fi](https://ko-fi.com/01393067). Help keep a hungry developer fed! 😄

Donations are optional. The tool stays free and open source.
