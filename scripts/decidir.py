"""Crear una copia sin conexión de las casillas de G33 o del archivo conjunto."""
from argparse import ArgumentParser
from base64 import b64encode
from hashlib import sha256
from pathlib import Path

WEB=Path(__file__).resolve().parents[1]/"web"


def bundle(page="decidir"):
    if page not in ("decidir","lecturas"):
        raise ValueError("Página desconocida")
    html=(WEB/f"{page}.html").read_text(encoding="utf8")
    css=(WEB/f"{page}.css").read_text(encoding="utf8").strip()
    html=html.replace(f'<link rel="stylesheet" href="{page}.css">',"<style>\n"+css+"\n</style>")
    allow=[]
    scripts=[]
    for filename in (f"{page}-core.js",f"{page}.js"):
        code=(WEB/filename).read_text(encoding="utf8").strip()
        html=html.replace(f'<script defer src="{filename}"></script>',"")
        allow.append("'sha256-"+b64encode(sha256(code.encode("utf8")).digest()).decode("ascii")+"'")
        scripts.append("<script>"+code+"</script>")
    html=html.replace("script-src 'self'","script-src "+" ".join(allow))
    return html.replace("</body>","\n".join(scripts)+"\n</body>")


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    cli.add_argument("--out",required=True,type=Path)
    cli.add_argument("--page", choices=("decidir","lecturas"), default="decidir")
    a=cli.parse_args()
    a.out.write_text(bundle(a.page),encoding="utf8",newline="\n")
