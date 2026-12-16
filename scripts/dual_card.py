"""Construir una experiencia interactiva con los pares de la criba."""
from base64 import b64encode
from hashlib import sha256
import json
from pathlib import Path

from review.dual_audit import ambiguity, FILE

WEB = Path(__file__).resolve().parents[1]/"web"


def render():
    rows = json.loads(FILE.read_text(encoding="utf8"))
    sample = {k:rows[k] for k in ("negative","positive","difference","last")}
    for item in sample["last"]:
        ambiguity(item["weights"],item["difference"])
    text = (WEB/"peso.template.html").read_text(encoding="utf8")
    style = "\n".join((WEB/f).read_text(encoding="utf8").strip()
                      for f in ("lecturas.css","peso.css"))
    data = json.dumps(sample,separators=(",",":")).replace("<","\\u003c")
    core = (WEB/"peso-core.js").read_text(encoding="utf8").strip()
    script = "const EX = "+data+";\n"+core+"\n"+(WEB/"peso.js").read_text(encoding="utf8").strip()
    fingerprint = b64encode(sha256(script.encode()).digest()).decode()
    return text.replace("##HASH##",fingerprint).replace("##CSS##",style).replace("##PROGRAM##",script)


if __name__=="__main__":
    (WEB/"peso.html").write_text(render(),encoding="utf8",newline="\n")
