#!/usr/bin/env python3
"""Monta una lección completa (audio + página sincronizada) a partir de un JSON.

Uso:
    GEMINI_API_KEY=... python3 scripts/build_lesson.py mb-820/002-compare-deployment-choices/lesson.json

El JSON (lo escribe Fini a partir de la unidad de Learn) tiene esta forma:
{
  "exam": "mb-820",
  "slug": "002-compare-deployment-choices",
  "page_title": "MB-820 · Online u on-premises",
  "h1": "Conclusión de la página, no su nombre",
  "intro_html": "MB-820 · bloque ... <a href='URL'>título de Learn</a>. Pulsa Play: ...",
  "sections": [
    {"tab": "Mapa", "title": "...", "body_html": "<p>..</p><ul>..</ul>",
     "svg": "<svg viewBox=...>...</svg>", "caption": "...",
     "script": "texto que se dice en voz alta en este tramo"},
    ...
    {"tab": "Resumen", "title": "Resumen para el examen", "table_html": "<table>..</table>",
     "script": "..."}
  ],
  "sources_html": "Fuentes: <a ...>..</a>"
}

Hace: guion.txt (unión de los "script"), audio.mp3 con Gemini (voz Kore), marcas de
tiempo proporcionales a los caracteres de cada tramo, e index.html con la plantilla
común (lesson.css + lesson.js). El audio se carga en Notion vía jsDelivr fijado al
commit que se indique con --commit (por defecto @main).
Imprime un JSON con duración y rutas.
"""
import argparse, html, json, os, pathlib, subprocess, sys

HERE = pathlib.Path(__file__).resolve().parent
REPO = HERE.parent
CDN = "https://cdn.jsdelivr.net/gh/elzanganocurioso-droid/fini-estudio@{ref}/{path}/audio.mp3"
PAGES = "https://elzanganocurioso-droid.github.io/fini-estudio/{path}/audio.mp3"


def fmt(s):
    s = int(s)
    return f"{s // 60}:{s % 60:02d}"


def build_html(spec, path, dur, marks, ref):
    css = (HERE / "lesson.css").read_text(encoding="utf-8")
    js = (HERE / "lesson.js").read_text(encoding="utf-8")
    js = (js.replace("__DUR__", f"{dur:.2f}")
            .replace("__NAMES__", json.dumps([s["tab"] for s in spec["sections"]], ensure_ascii=False))
            .replace("__AUDIO__", CDN.format(ref=ref, path=path)))
    secs = []
    for i, (s, t) in enumerate(zip(spec["sections"], marks), 1):
        if s.get("table_html"):
            inner = (f'<div style="grid-column:1/-1"><div class="ts">{fmt(t)}</div>'
                     f'<h2>{s["title"]}</h2>{s["table_html"]}</div>')
        else:
            fig = ""
            if s.get("svg"):
                cap = f'<figcaption>{s["caption"]}</figcaption>' if s.get("caption") else ""
                fig = f'<figure>{s["svg"]}{cap}</figure>'
            inner = (f'<div><div class="ts">{fmt(t)}</div><h2>{s["title"]}</h2>'
                     f'{s.get("body_html", "")}</div>{fig}')
        secs.append(f'<section id="s{i}" data-t="{int(t)}">\n{inner}\n</section>')
    return f"""<!DOCTYPE html>
<html lang="es">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{html.escape(spec["page_title"])}</title>
<style>
{css}</style>
</head>
<body>
<header>
<h1>{spec["h1"]}</h1>
<p>{spec["intro_html"]}</p>
</header>

<div class="bar"><div>
<button class="main" id="play">▶ Play</button>
<span class="time" id="time">0:00 / {fmt(dur)}</span>
<div class="prog" id="prog"><i id="fill"></i></div>
<span class="st" id="st">audio: cargando…</span>
<a href="{PAGES.format(path=path)}" target="_blank" style="font-size:14px;color:var(--mute)">abrir el audio aparte</a>
<nav class="tabs" id="tabs"></nav>
</div></div>
<audio id="aud" preload="auto"></audio>

<main>
{chr(10).join(secs)}
</main>
<p class="note">{spec["sources_html"]}</p>

<script>
{js}</script>
</body>
</html>
"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("spec")
    ap.add_argument("--commit", default="main", help="ref de jsDelivr (hash del commit o main)")
    ap.add_argument("--skip-audio", action="store_true", help="reutiliza audio.mp3 y duration.json existentes")
    a = ap.parse_args()

    spec_path = pathlib.Path(a.spec).resolve()
    spec = json.loads(spec_path.read_text(encoding="utf-8"))
    out = spec_path.parent
    path = f'{spec["exam"]}/{spec["slug"]}'

    scripts = [s["script"].strip() for s in spec["sections"]]
    guion = "\n\n".join(scripts)
    (out / "guion.txt").write_text(guion, encoding="utf-8")

    dur_file = out / "duration.json"
    if not a.skip_audio:
        r = subprocess.run([sys.executable, str(HERE / "tts_gemini.py"), str(out / "guion.txt"),
                            str(out / "audio.mp3")], capture_output=True, text=True)
        if r.returncode != 0:
            print(r.stdout + r.stderr)
            sys.exit(r.returncode)
        dur_file.write_text(r.stdout.strip().splitlines()[-1])
    dur = json.loads(dur_file.read_text())["duration"]

    total = sum(len(s) for s in scripts) or 1
    marks, acc = [], 0
    for s in scripts:
        marks.append(acc / total * dur)
        acc += len(s) + 2
    (out / "index.html").write_text(build_html(spec, path, dur, marks, a.commit), encoding="utf-8")
    print(json.dumps({"duration": dur, "chars": total, "path": path,
                      "marks": [round(m, 1) for m in marks]}, ensure_ascii=False))


if __name__ == "__main__":
    main()
