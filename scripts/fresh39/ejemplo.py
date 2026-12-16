from base64 import b64encode
from hashlib import sha256
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
def render():
    layout=(ROOT/"web/siete.template.html").read_text(encoding="utf8").strip()
    code=(ROOT/"web/siete.js").read_text(encoding="utf8").strip()
    license=(ROOT/"LICENSE").read_text(encoding="utf8").strip()
    key=b64encode(sha256(code.encode("utf8")).digest()).decode("ascii")
    return layout.replace("##HASH##",key).replace("##LICENSE##",license).replace("##SCRIPT##",code)+"\n"

if __name__=="__main__":
    (ROOT/"web/lectura7.html").write_text(render(),encoding="utf8",newline="\n")
