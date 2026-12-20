#!/usr/bin/env python3
"""Genera un YouTube Short vertical (1080x1920) desde un archivo de texto.

Uso:
  python hacer_short.py <texto.txt> <salida.mp4> [--titulo "LÍNEA 1|LÍNEA 2 *CLAVE*"]  (| = salto, *x* = amarillo)

Pasos: voz (Piper, offline) -> tiempos por palabra (faster-whisper)
-> subtítulos palabra por palabra al centro (ASS) -> render con ffmpeg.
Variables de entorno opcionales:
  PIPER_BIN      ruta al ejecutable piper
  WHISPER_PY     python con faster-whisper instalado
"""
import argparse, json, os, subprocess, sys, tempfile, textwrap
from pathlib import Path

AQUI = Path(__file__).resolve().parent
VOZ = AQUI / "voces" / "es_MX-ald-medium.onnx"
FUENTES = AQUI / "fuentes"
PIPER = os.environ.get("PIPER_BIN", "piper")
WHISPER_PY = os.environ.get("WHISPER_PY", sys.executable)
AMARILLO = "&H0000D7FF&"  # BGR -> #FFD700
CLAVE = {"disciplina", "motivación", "hoy", "compromiso", "respeto", "diez",
         "minutos", "nunca", "llegar", "empezar", "ganas"}


def run(cmd, **kw):
    subprocess.run(cmd, check=True, **kw)


def voz(texto, wav):
    run([PIPER, "--model", str(VOZ), "--output_file", str(wav),
         "--length_scale", "1.05", "--sentence_silence", "0.25"],
        input=texto.encode())


def palabras(wav):
    code = textwrap.dedent(f"""
        import json, subprocess, numpy as np
        from faster_whisper import WhisperModel
        pcm = subprocess.run(["ffmpeg", "-v", "error", "-i", {str(wav)!r}, "-f", "s16le",
                              "-ac", "1", "-ar", "16000", "-"], check=True, capture_output=True).stdout
        audio = np.frombuffer(pcm, np.int16).astype(np.float32) / 32768.0
        m = WhisperModel("small", device="cpu", compute_type="int8")
        segs, _ = m.transcribe(audio, language="es", word_timestamps=True)
        print(json.dumps([[w.word.strip(), w.start, w.end] for s in segs for w in s.words]))
    """)
    out = subprocess.run([WHISPER_PY, "-c", code], check=True, capture_output=True, text=True).stdout
    return json.loads(out.strip().splitlines()[-1])


def t(s):
    h, s = divmod(s, 3600); m, s = divmod(s, 60)
    return f"{int(h)}:{int(m):02d}:{s:05.2f}"


def ass(ws, titulo, dur, ruta):
    cab = f"""[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Palabra,Anton,150,&H00FFFFFF,&H00FFFFFF,&H00000000,&H80000000,0,0,0,0,100,100,2,0,1,8,4,5,60,60,0,1
Style: Titulo,Anton,110,&H00FFFFFF,&H00FFFFFF,&H00000000,&H80000000,0,0,0,0,100,100,1,0,1,6,3,8,80,80,260,1
Style: Marca,Anton,48,&H90FFFFFF,&H00FFFFFF,&H00000000,&H00000000,0,0,0,0,100,100,4,0,1,0,0,2,60,60,170,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    ev = []
    if titulo:
        titulo = titulo.replace("|", "\\N").replace("*", "{\\c" + AMARILLO + "}", 1).replace("*", "{\\c&H00FFFFFF&}", 1)
        ev.append(f"Dialogue: 1,{t(0)},{t(3.2)},Titulo,,0,0,0,,{{\\fad(150,300)}}{titulo}")
    for i, (w, a, b) in enumerate(ws):
        fin = ws[i + 1][1] if i + 1 < len(ws) else b + 0.4
        limpio = w.strip(".,;:¡!¿?\"“”").lower()
        txt = w.strip().strip(".,;:\"“”").upper()
        if limpio in CLAVE:
            txt = f"{{\\c{AMARILLO}}}{txt}"
        pop = "{\\fscx80\\fscy80\\t(0,90,\\fscx105\\fscy105)\\t(90,160,\\fscx100\\fscy100)}"
        ev.append(f"Dialogue: 0,{t(a)},{t(max(fin, a + 0.15))},Palabra,,0,0,0,,{pop}{txt}")
    ev.append(f"Dialogue: 0,{t(0)},{t(dur)},Marca,,0,0,0,,LECCIONES DE VIDA")
    Path(ruta).write_text(cab + "\n".join(ev) + "\n", encoding="utf-8")


def duracion(f):
    return float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                                          "-of", "csv=p=0", str(f)]).strip())


def render(wav, sub, salida, dur):
    fondo = (
        f"color=c=0x0b0b10:s=1080x1920:d={dur:.2f}:r=30,format=yuv420p,"
        "geq=lum='lum(X,Y)+18*exp(-((X-540)*(X-540)+(Y-860)*(Y-860))/180000)'"
        ":cb='cb(X,Y)+6*exp(-((X-540)*(X-540)+(Y-860)*(Y-860))/220000)':cr='cr(X,Y)+4',"
        "noise=alls=7:allf=t,vignette=PI/4"
    )
    vf = f"subtitles={sub}:fontsdir={FUENTES}"
    run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", fondo, "-i", str(wav),
         "-vf", vf, "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-pix_fmt", "yuv420p",
         "-c:a", "aac", "-b:a", "192k", "-af", "loudnorm=I=-14:TP=-1.5:LRA=11",
         "-shortest", "-movflags", "+faststart", str(salida)])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("texto"); ap.add_argument("salida"); ap.add_argument("--titulo", default="")
    a = ap.parse_args()
    texto = Path(a.texto).read_text(encoding="utf-8").strip()
    with tempfile.TemporaryDirectory() as d:
        wav = Path(d) / "voz.wav"; sub = Path(d) / "subs.ass"
        voz(texto, wav)
        dur = duracion(wav) + 0.6
        ws = palabras(wav)
        ass(ws, a.titulo, dur, sub)
        Path(a.salida).parent.mkdir(parents=True, exist_ok=True)
        render(wav, sub, a.salida, dur)
        audio = Path(a.salida).with_suffix(".wav")
        run(["cp", str(wav), str(audio)])
    print(f"OK {a.salida} ({dur:.1f}s, {len(ws)} palabras)")


if __name__ == "__main__":
    main()
