"""Comparador local posterior a la calificación. Ejecutar con python -m scripts.window_view."""
import argparse
import json
from pathlib import Path
import re

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
STAGES = {
    "truth": "Original · referencia",
    "native": "Nativa",
    "projected": "Proyectada",
    "certified": "Certificada",
    "random": "Azar",
    "spread": "Reparto regular",
    "volume": "Volumen",
    "rounded_volume": "Volumen redondeado",
    "edge": "Bordes",
    "edge_volume": "Combinación · bordes y volumen",
    "disagreement": "Desacuerdo de semillas",
    "minimax": "Minimax · peor caso",
}
EXTRA = set(STAGES) - {"truth", "native", "projected", "certified"}
EXAMPLES = ("Foto · extremo superior", "Foto · extremo inferior", "Primera carta de prueba")


def rgb(image):
    if image.shape != (256, 256, 3) or image.dtype != np.uint8:
        raise ValueError("Se esperaba una imagen RGB de 256 × 256 y ocho bits")
    return image


def collect(gallery, seed, png, heat, ambiguity):
    """Solo se exportan píxeles recodificados, números y etiquetas fijas."""
    scenes = []
    for title, (rid, _, gain) in zip(EXAMPLES, gallery.extreme_scenes(), strict=True):
        if not re.fullmatch("[a-f0-9]{24}", rid):
            raise ValueError("Identificador de escena inválido")
        truth = rgb(gallery.read_truth(rid))
        items = {"truth": dict(image=png(truth), mse=None, bits=None)}
        volume = ambiguity(gallery, rid)
        if volume.shape != (128, 128) or not np.all(np.isfinite(volume)) or np.any(volume < 0):
            raise ValueError("Mapa de ambigüedad inválido")
        # Un bloque consultado queda identificado por el segundo canal.
        # Para los demás se conservan todas las posibilidades de la primera lectura.
        for stage in STAGES:
            if stage == "truth":
                continue
            result = rgb(gallery.read_result(rid, "protected", stage, seed))
            difference = result.astype(float) - truth
            mse = float(gallery.values[rid, seed, "protected", stage]["mse"])
            if not np.isclose(mse, np.mean(difference**2), rtol=1e-6, atol=1e-8):
                raise ValueError("El MSE no coincide con los píxeles calificados")
            error = heat(np.abs(difference).mean(axis=2), 64)
            mask = (gallery.read_mask(rid, "protected", stage) if stage in EXTRA
                    else np.zeros_like(volume, dtype=bool))
            remaining = np.where(mask, 0, volume)
            items[stage] = dict(image=png(result), error=png(error), mse=mse,
                                queries=png(heat(mask.astype(float), 1)),
                                volume=png(heat(remaining, 75)),
                                bits=640582 if stage in EXTRA else 491520)
        scenes.append(dict(title=title, gain=float(gain), items=items))
    return dict(seed=int(seed), stages=STAGES, scenes=scenes)


def render(data):
    # Evita que un carácter de cierre se interprete como parte del documento.
    payload = json.dumps(data, allow_nan=False, separators=(",", ":")).replace("<", r"\u003c")
    return PAGE.replace("__DATA__", payload)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("exam", "requests", "recon", "scores", "tables", "out"):
        parser.add_argument("--" + name, type=Path, required=True)
    args = parser.parse_args()
    dest = args.out.resolve()
    if dest.is_relative_to(ROOT) or dest.suffix.lower() != ".html":
        parser.error("Indica una ruta .html fuera del repositorio")
    from scripts.window_plates import Gallery, SEEDS, heat, png

    from scripts.window_input import measurement
    from vida_forge.window_policy import SENSOR

    def ambiguity(gallery, rid):
        return SENSOR.log_volume(measurement(gallery.exam / "inbox", rid))

    gallery = Gallery(args.exam, args.requests, args.recon, args.scores, args.tables)
    html = render(collect(gallery, SEEDS[0], png, heat, ambiguity))
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(html, encoding="utf8")


PAGE = """<!doctype html>
<html lang="es"><head><meta charset="utf-8">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; img-src data:; style-src 'unsafe-inline'; script-src 'unsafe-inline'; base-uri 'none'; form-action 'none'">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>V.I.D.A. Forge · Comparador local</title>
<style>
*{box-sizing:border-box}
:root{--blue:#294ada;--ink:#162138;--gray:#4f5d72;--line:#d6dce4}
body{margin:0;background:#f6f7fa;color:var(--ink);font:16px/1.5 system-ui,sans-serif}
main,header div{width:min(1120px,94%);margin:auto}
header{background:white;border-bottom:1px solid var(--line)}
header div{display:flex;align-items:center;gap:5px;min-height:68px;font-size:21px;font-weight:750;letter-spacing:-.7px}
header div:before{content:"";width:32px;height:32px;margin-right:6px;background:repeating-conic-gradient(var(--blue) 0 10deg,transparent 10deg 20deg);border-radius:50%}
b{color:var(--blue)}
h1{font-size:clamp(27px,3vw,36px);line-height:1.15;letter-spacing:-.04em;margin:26px 0 8px}
p{margin:8px 0 18px;color:var(--gray)}
section{border:1px solid var(--line);border-radius:14px;background:white;overflow:hidden}
.tools{display:flex;gap:12px;flex-wrap:wrap;padding:16px}
label{font-size:14px;display:block;flex:1 1 180px;min-width:0}
select{font:600 16px system-ui;width:100%;background:white;color:var(--ink);border:1px solid var(--line);border-radius:7px;min-height:42px;padding:6px;margin-top:4px}
:focus-visible{outline:3px solid #d14a03;outline-offset:2px}
.stage{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:16px;padding:16px;background:#172139;color:white}
article{text-align:center}
.frame{margin:16px auto;overflow:auto;max-height:512px;width:100%}
img{display:block;margin:auto;image-rendering:pixelated}
output{display:block;color:#dce4fb;font:600 16px/1.6 ui-monospace,Consolas,monospace}
#legend{font-size:14px;margin:14px 16px}
aside{padding:16px 0 28px}aside p{margin:5px 0}
@media(max-width:630px){.stage{grid-template-columns:minmax(0,1fr);gap:22px;padding:12px}.tools{gap:8px}.frame{max-height:340px;margin:10px auto}}
</style></head>
<body><header><div>V.I.D.A. <b>Forge</b></div></header>
<main><h1>¿Dónde conviene medir otra vez?</h1>
<p>Base protegida · Semilla nominal <b id="seed"></b> · 256 × 256 píxeles.
Compara dos etapas de la misma escena. El original solo sirve de referencia después de calificar.</p>
<section aria-label="Comparador de reconstrucciones">
<div class="tools">
<label>Escena<select id="scene"></select></label>
<label>Vista<select id="mode"><option value="image">Imágenes</option><option value="error">Mapas de error</option>
<option value="volume">Ambigüedad restante</option>
<option value="queries">Zonas consultadas</option></select></label>
<label>Escala<select id="zoom"><option value="1">100 %</option><option value="2">200 %</option><option value="4">400 %</option></select></label>
</div>
<div class="stage">
<article><label>A · Etapa<select id="a"></select></label>
<div class="frame" tabindex="0"><img alt=""></div><output aria-live="polite"></output></article>
<article><label>B · Etapa<select id="b"></select></label>
<div class="frame" tabindex="0"><img alt=""></div><output aria-live="polite"></output></article>
</div>
<p id="legend"></p></section>
<aside><b id="gain"></b>
<p>Las dos fotos son los extremos de la ventaja de bordes frente al azar al promediar dos semillas.
Una diferencia positiva favorece a bordes. Los paneles muestran solo la primera semilla y pueden dar otro resultado.</p>
<p>El MSE es el error cuadrático medio de toda la imagen frente al original. Cuanto menor, más se parecen sus valores RGB.
Nativa, proyectada y certificada usan las mismas mediciones. Las otras ocho estrategias pagan una segunda lectura en 1 638 posiciones.</p>
</aside></main>
<script>
const data=__DATA__;
const get=id=>document.getElementById(id);
const panels=[...document.querySelectorAll("article")];
const frames=panels.map(p=>p.querySelector(".frame"));
const number=new Intl.NumberFormat("es-MX",{minimumFractionDigits:2,maximumFractionDigits:4});
get("seed").textContent=data.seed;
data.scenes.forEach((scene,i)=>get("scene").add(new Option(scene.title,i)));
for(const id of ["a","b"]){
  for(const [key,title] of Object.entries(data.stages)) get(id).add(new Option(title,key));
}
get("a").value="random";
get("b").value="edge";
function draw(){
  const scene=data.scenes[get("scene").value];
  const mode=get("mode").value;
  const size=256*Number(get("zoom").value);
  get("gain").textContent="Azar menos bordes · Media de dos semillas · "+number.format(scene.gain)+" de MSE";
  const descriptions={
    image:"A 100 % cada píxel ocupa un píxel de pantalla en CSS.",
    error:"Error absoluto medio por píxel RGB. Azul oscuro indica 0 y amarillo indica 64 o más.",
    volume:"Azul oscuro significa una sola respuesta posible. Amarillo marca hasta 75 bits de ambigüedad por bloque RGB. Es el logaritmo de la cantidad de originales compatibles, no una probabilidad de error.",
    queries:"Los bloques amarillos recibieron la segunda medición. Cada uno ocupa 2 × 2 píxeles."
  };
  get("legend").textContent=descriptions[mode]+(mode==="image"?"":" El original conserva sus colores.")+
    " Al ampliar, desplaza un panel para mover ambos.";
  panels.forEach(panel=>{
    const key=panel.querySelector("select").value;
    const item=scene.items[key];
    const img=panel.querySelector("img");
    const layer=key==="truth" ? "image" : mode;
    img.src=item[layer];
    const name=layer==="image"?"":get("mode").selectedOptions[0].text+" · ";
    img.alt=name+data.stages[key]+" · "+scene.title;
    img.width=img.height=size;
    panel.querySelector("output").textContent=key==="truth" ? "Referencia · sin coste asignado" :
      "MSE "+number.format(item.mse)+" · "+item.bits+" bits";
  });
}
frames.forEach((frame,i)=>frame.addEventListener("scroll",()=>{
  frames[1-i].scrollTo(frame.scrollLeft,frame.scrollTop);
}));
document.addEventListener("change",draw);
draw();
</script></body></html>
"""


if __name__ == "__main__":
    main()
