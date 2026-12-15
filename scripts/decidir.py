"""Crear una copia de los dos ejemplos de G33 que abre sin conexión."""
from argparse import ArgumentParser
from base64 import b64encode
from hashlib import sha256
from pathlib import Path

WEB=Path(__file__).resolve().parents[1]/"web"


def bundle():
    html=(WEB/"decidir.html").read_text(encoding="utf8")
    css=(WEB/"decidir.css").read_text(encoding="utf8").strip()
    html=html.replace('<link rel="stylesheet" href="decidir.css">',"<style>\n"+css+"\n</style>")
    allow=[]
    scripts=[]
    for filename in ("decidir-core.js","decidir.js"):
        code=(WEB/filename).read_text(encoding="utf8").strip()
        html=html.replace(f'<script defer src="{filename}"></script>',"")
        allow.append("'sha256-"+b64encode(sha256(code.encode("utf8")).digest()).decode("ascii")+"'")
        scripts.append("<script>"+code+"</script>")
    html=html.replace("script-src 'self'","script-src "+" ".join(allow))
    return html.replace("</body>","\n".join(scripts)+"\n</body>")


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    cli.add_argument("--out",required=True,type=Path)
    a=cli.parse_args()
    a.out.write_text(bundle(),encoding="utf8",newline="\n")
