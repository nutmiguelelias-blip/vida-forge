"""Verifica los enlaces locales de los documentos contra lo que se publica."""
from pathlib import Path
from urllib.parse import unquote, urlsplit
import re
import subprocess

ROOT=Path(__file__).resolve().parents[1]


def paths():
    if (ROOT/".git").exists():
        public=subprocess.check_output(["git","ls-files","-z"],cwd=ROOT).decode("utf8")
        return set(public.rstrip(chr(0)).split(chr(0)))
    return {p.relative_to(ROOT).as_posix() for p in ROOT.rglob("*") if p.is_file()}


def targets(page):
    body=page.read_text(encoding="utf8")
    # Evitar interpretar código Python que indexa y llama a una función como URL.
    body=re.sub(r"(^|\n)(?:\x60{3}|~~~)[^\n]*\n.*?\n(?:\x60{3}|~~~)(?=\s|$)","\n",body,flags=re.S)
    body=re.sub(r"\x60[^\x60\n]+\x60","inline",body)
    for raw in re.findall(r"\[[^\]\n]*\]\(([^)\n]+)\)",body):
        link=urlsplit(raw)
        if link.scheme or link.netloc or not link.path:
            continue
        yield (page.parent/unquote(link.path)).resolve().relative_to(ROOT).as_posix()


def test_all_local_document_links_resolve_in_a_checkout():
    tracked=paths()
    for doc in sorted(p for p in tracked if p.endswith(".md")):
        for target in targets(ROOT/doc):
            assert target in tracked or any(f.startswith(target+"/") for f in tracked),(doc,target)


def test_the_three_controls_are_in_both_localized_papers():
    tracked=paths()
    expected={f"docs/figures/article/chart-{k}.png" for k in ("reference","A","D")}
    assert expected<=tracked
    for language in ("ARTICLE","ARTICLE.en"):
        assert expected<=set(targets(ROOT/"docs"/(language+".md")))
