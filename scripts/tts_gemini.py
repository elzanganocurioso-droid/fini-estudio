#!/usr/bin/env python3
"""Genera el audio de una lección con Gemini TTS (voz Kore) y lo guarda como MP3.

Uso:
    GEMINI_API_KEY=... python3 scripts/tts_gemini.py guion.txt salida.mp3 [--style "..."]

- La clave se lee de la variable de entorno GEMINI_API_KEY (vive en Notion,
  página «Credenciales Gemini — API»). Nunca se escribe en un fichero del repo.
- Imprime en stdout un JSON con la duración en segundos: {"duration": 241.3}
- Necesita: pip install "google-genai>=2.25.0"  y  ffmpeg.
- Errores: 401/403 = clave revocada; 429 = cupo diario agotado (10 audios, se
  reinicia a las 09:00 de Zúrich). En ambos casos sale con código 2.
"""
import argparse, base64, json, os, subprocess, sys, tempfile

MODEL = "gemini-3.8-flash-tts"
VOICE = "Kore"
STYLE = ("profesora española cercana y clara, ritmo pausado de clase, "
         "términos técnicos en inglés pronunciados con naturalidad")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("guion")
    ap.add_argument("salida")
    ap.add_argument("--style", default=STYLE)
    a = ap.parse_args()

    key = os.environ.get("GEMINI_API_KEY", "").strip()
    if not key:
        sys.exit("GEMINI_API_KEY vacía")
    text = open(a.guion, encoding="utf-8").read().strip()

    from google import genai
    client = genai.Client(api_key=key, http_options={"api_version": "v1beta"})
    try:
        it = client.interactions.create(
            model=MODEL,
            input=[{"type": "user_input", "content": [{
                "type": "text", "text": text,
                "annotations": [{"type": "speech_metadata", "style": a.style}],
            }]}],
            response_format={"type": "audio", "mime_type": "audio/l16", "sample_rate": 24000},
            generation_config={"speech_config": [{"voice": VOICE}]},
        )
    except Exception as e:  # noqa: BLE001
        msg = str(e)
        print(json.dumps({"error": msg[:500]}))
        code = 2 if any(c in msg for c in ("401", "403", "429", "RESOURCE_EXHAUSTED", "PERMISSION")) else 1
        sys.exit(code)

    pcm = base64.b64decode(it.output_audio.data)
    with tempfile.NamedTemporaryFile(suffix=".pcm", delete=False) as f:
        f.write(pcm)
        raw = f.name
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "s16le", "-ar", "24000",
                    "-ac", "1", "-i", raw, "-codec:a", "libmp3lame", "-b:a", "64k", a.salida],
                   check=True)
    os.unlink(raw)
    print(json.dumps({"duration": round(len(pcm) / 2 / 24000, 2)}))


if __name__ == "__main__":
    main()
