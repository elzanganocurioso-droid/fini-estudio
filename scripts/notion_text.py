#!/usr/bin/env python3
"""Texto nativo de Notion para una lección: lo que va en el HTML embebido no lo indexa
el buscador de Notion, así que la subpágina lleva también este bloque plegable.

Uso: python3 scripts/notion_text.py mb-820/<carpeta>   (lee lesson.json, o index.html si no hay)
Imprime Notion-flavored Markdown: un toggle h2 «🔎 Texto buscable…» con la idea clave,
los términos clave, cada tramo resumido, la tabla de examen y el guion completo.
"""
import json, re, sys
from pathlib import Path
from bs4 import BeautifulSoup


def esc(txt):
    """Escapa < fuera de los `código` para que Notion no lo lea como etiqueta."""
    parts = txt.split("`")
    return "`".join(p if i % 2 else p.replace("<", "\\<") for i, p in enumerate(parts))


def inline(html):
    """HTML corto → Markdown en línea (negrita y código), sin otras etiquetas."""
    soup = BeautifulSoup(html or "", "html.parser")
    for pre in soup.find_all("pre"):
        pre.decompose()
    for c in soup.find_all("code"):
        c.replace_with("`" + c.get_text() + "`")
    for b in soup.find_all(["b", "strong"]):
        t = b.get_text()
        b.replace_with(f"**{t}**" if t.strip() else t)
    for li in soup.find_all("li"):
        li.insert_before(" · ")
    txt = soup.get_text(" ")
    txt = re.sub(r"\s+", " ", txt).strip().lstrip("· ").strip()
    txt = re.sub(r"\s+([,;:)?!»])", r"\1", txt)
    txt = re.sub(r"\s+\.(?=\s|$)", ".", txt)
    txt = re.sub(r"([(«¿¡])\s+", r"\1", txt)
    return esc(txt)


def terms(sections):
    seen, out = set(), []
    for s in sections:
        soup = BeautifulSoup((s.get("body_html") or "") + (s.get("table_html") or ""), "html.parser")
        for el in soup.find_all(["b", "strong", "code"]):
            if el.find_parent("pre"):
                continue
            t = re.sub(r"\s+", " ", el.get_text()).strip(" .:,")
            if 2 < len(t) < 60 and t.lower() not in seen:
                seen.add(t.lower())
                out.append(t)
    return out


def table_md(html):
    soup = BeautifulSoup(html or "", "html.parser")
    rows = soup.find_all("tr")
    if not rows:
        return ""
    lines = []
    for i, tr in enumerate(rows):
        cells = [inline(str(c.decode_contents())).replace("|", "\\|") for c in tr.find_all(["th", "td"])]
        lines.append("| " + " | ".join(cells) + " |")
        if i == 0:
            lines.append("|" + "---|" * len(cells))
    return "\n".join(lines)


def from_html(folder):
    """Lecciones antiguas sin lesson.json (01a): se reconstruye lo esencial desde index.html."""
    soup = BeautifulSoup((folder / "index.html").read_text(), "html.parser")
    secs = []
    for sec in soup.find_all("section"):
        h = sec.find(["h2", "h3"])
        div = sec.find("div")
        body = "".join(str(x) for x in div.find_all(["p", "ul", "ol"], recursive=False)) if div else ""
        tab = sec.find("table")
        secs.append({"tab": "", "title": h.get_text(strip=True) if h else "",
                     "body_html": body, "table_html": str(tab) if tab else "", "script": ""})
    h1 = soup.find("h1")
    return {"h1": h1.get_text(strip=True) if h1 else "", "sections": secs}


def main(folder):
    folder = Path(folder)
    lj = folder / "lesson.json"
    spec = json.loads(lj.read_text()) if lj.exists() else from_html(folder)
    secs = spec["sections"]
    out = ['<toggle heading="h2">', "🔎 Texto buscable de la lección (resumen, términos y guion)", ""]
    out.append(f"**Idea clave:** {esc(spec['h1'])}")
    out.append("")
    t = terms(secs)
    if t:
        out.append("**Términos clave:** " + esc(", ".join(t)))
        out.append("")
    for s in secs:
        if s.get("table_html"):
            continue
        name = " · ".join(x for x in (s.get("tab"), esc(s.get("title") or "")) if x)
        body = inline(s.get("body_html"))
        out.append(f"- **{name}**" + (f": {body}" if body else ""))
    out.append("")
    for s in secs:
        if s.get("table_html"):
            out.append(f"**{esc(s.get('title') or "") or 'Resumen para el examen'}**")
            out.append("")
            out.append(table_md(s["table_html"]))
            out.append("")
    script = [s.get("script", "").strip() for s in secs if s.get("script")]
    if script:
        out.append("**Guion del audio**")
        out.append("")
        for p in script:
            out.append(esc(p))
            out.append("")
    while out and out[-1] == "":
        out.pop()
    out.append("</toggle>")
    print("\n".join(out))


if __name__ == "__main__":
    main(sys.argv[1])
