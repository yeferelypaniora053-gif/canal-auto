#!/usr/bin/env python3
"""Genera un Short vertical estilo lujo (1080x1920): b-roll + voz + música + subtítulos al centro.

Uso:
  python hacer_short.py guiones/NNN.txt videos/NNN.mp4 --musica musica/404.mp3 \
      [--broll 74,35576,...] [--color celeste|rosa] [--semilla 1]

En el .txt, marca las palabras clave entre asteriscos: "La *motivación* es una mentira".
Salen más grandes y en color. Los asteriscos no se leen en voz alta.

Variables de entorno:
  PIPER_BIN   ejecutable piper            WHISPER_PY  python con faster-whisper
"""
import argparse, json, math, os, random, re, subprocess, sys, tempfile, textwrap, unicodedata
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
AQUI = RAIZ / "scripts"
VOZ = AQUI / "voces" / "es_MX-ald-medium.onnx"
FUENTES = AQUI / "fuentes"
BROLL = RAIZ / "broll"
PIPER = os.environ.get("PIPER_BIN", "piper")
WHISPER_PY = os.environ.get("WHISPER_PY", sys.executable)
COLORES = {"celeste": "&H00F0D84F&", "rosa": "&H00A86CF0&"}  # ASS usa BGR
NUMEROS = {"uno": "1", "dos": "2", "tres": "3", "cuatro": "4", "cinco": "5", "seis": "6",
           "siete": "7", "ocho": "8", "nueve": "9", "diez": "10", "veinte": "20", "cien": "100"}
SEG = 2.6  # segundos por toma

# Orden por defecto: alterna autos, ciudad, yates/hoteles para que no se repita el tipo de toma
BROLL_DEF = ["74", "20111", "4446", "35576", "30971", "27658", "63", "39451", "33920", "35577",
             "20118", "4641", "35223", "28676", "4317", "3673", "30992", "44500", "35544", "20211",
             "6737", "50", "28605", "4076", "35230", "30991", "34613", "64", "28702", "18303",
             "35540", "8941"]

# Voz: un tono más grave, cuerpo en graves, presencia, compresión y un eco corto de sala
VOZ_FX = ("rubberband=pitch=0.9:formant=preserved,highpass=f=70,"
          "equalizer=f=110:t=q:w=1:g=4,equalizer=f=3200:t=q:w=1.5:g=2.5,"
          "acompressor=threshold=-20dB:ratio=3:attack=5:release=120:makeup=3,"
          "aecho=0.8:0.55:45|90:0.12|0.06")


def run(cmd, **kw):
    subprocess.run(cmd, check=True, **kw)


def duracion(f):
    return float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                                          "-of", "csv=p=0", str(f)]).strip())


def voz(texto, wav, d):
    crudo = Path(d) / "crudo.wav"
    run([PIPER, "--model", str(VOZ), "--output_file", str(crudo),
         "--length_scale", "1.12", "--sentence_silence", "0.4"],
        input=texto.encode(), stderr=subprocess.DEVNULL)
    run(["ffmpeg", "-y", "-v", "error", "-i", str(crudo), "-af", VOZ_FX, "-ar", "48000", str(wav)])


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
    env = dict(os.environ, HF_HUB_DISABLE_XET="1")
    out = subprocess.run([WHISPER_PY, "-c", code], check=True, capture_output=True, text=True, env=env).stdout
    return json.loads(out.strip().splitlines()[-1])


def _norm(w):
    w = unicodedata.normalize("NFD", w.lower())
    return "".join(c for c in w if c.isalnum())


def alinear(guion, ws):
    """Palabras exactas del guion con los tiempos de Whisper (interpola las que no coinciden)."""
    import difflib
    a = [_norm(w) for w in guion]
    b = [_norm(w[0]) for w in ws]
    tiempos = [None] * len(guion)
    for blk in difflib.SequenceMatcher(None, a, b, autojunk=False).get_matching_blocks():
        for k in range(blk.size):
            tiempos[blk.a + k] = (ws[blk.b + k][1], ws[blk.b + k][2])
    i = 0
    while i < len(guion):
        if tiempos[i] is None:
            j = i
            while j < len(guion) and tiempos[j] is None:
                j += 1
            ini = tiempos[i - 1][1] if i > 0 else 0.0
            fin = tiempos[j][0] if j < len(guion) else (ws[-1][2] if ws else ini + 0.4 * (j - i))
            paso = max(fin - ini, 0.15 * (j - i)) / (j - i)
            for k in range(i, j):
                tiempos[k] = (ini + paso * (k - i), ini + paso * (k - i + 1))
            i = j
        else:
            i += 1
    return tiempos


def t(s):
    h, s = divmod(max(s, 0), 3600); m, s = divmod(s, 60)
    return f"{int(h)}:{int(m):02d}:{s:05.2f}"


def ass(guion, claves, tiempos, dur, color, marca, ruta):
    cab = """[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Palabra,Poppins ExtraBold,84,&H00FFFFFF,&H00FFFFFF,&H00000000,&H64000000,0,0,0,0,100,100,0,0,1,3,2,5,50,50,0,1
Style: Marca,Poppins ExtraBold,40,&H30FFFFFF,&H00FFFFFF,&H00000000,&H00000000,0,0,0,0,100,100,3,0,1,0,0,5,50,50,0,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    ev = []
    saltar = set()
    for i, w in enumerate(guion):
        if i in saltar:
            continue
        a = tiempos[i][0]
        limpio = w.strip(".,;:¡!¿?\"“”")
        txt = NUMEROS.get(_norm(limpio), limpio).upper()
        sig = i + 1
        # "uno por ciento" -> "1%"
        if (txt.isdigit() and i + 2 < len(guion) and _norm(guion[i + 1]) == "por"
                and _norm(guion[i + 2]) == "ciento"):
            txt += "%"; saltar |= {i + 1, i + 2}; sig = i + 3
        fin = tiempos[sig][0] if sig < len(guion) else dur
        if claves[i]:
            estilo = f"\\pos(540,768)\\fs110\\c{COLORES[color]}"
        else:
            estilo = "\\pos(540,806)"
        pop = "\\fscx85\\fscy85\\t(0,80,\\fscx104\\fscy104)\\t(80,150,\\fscx100\\fscy100)"
        ev.append(f"Dialogue: 0,{t(a)},{t(max(fin, a + 0.12))},Palabra,,0,0,0,,{{{estilo}{pop}}}{txt}")
    if marca:
        ev.append(f"Dialogue: 0,{t(0)},{t(dur)},Marca,,0,0,0,,{{\\pos(540,1651)}}{marca}")
    Path(ruta).write_text(cab + "\n".join(ev) + "\n", encoding="utf-8")


XF = 0.3  # duración del fundido entre tomas


def fondo(ids, dur, d, semilla):
    """Tomas de SEG s con zoom lento, etalonaje oscuro común y fundidos de XF s entre ellas."""
    n = math.ceil((dur - XF) / (SEG - XF))
    rnd = random.Random(semilla)
    orden = ids[:] if semilla == 0 else rnd.sample(ids, len(ids))
    frames = int(SEG * 30)
    segs = []
    for k in range(n):
        cid = orden[k % len(orden)]
        src = BROLL / f"{cid}.mp4"
        largo = duracion(src)
        ini = rnd.uniform(0.5, max(0.5, largo - SEG - 0.5)) if largo > SEG + 1.5 else 0
        z0, z1 = (1.0, 1.08) if k % 2 == 0 else (1.08, 1.0)  # alterna acercar / alejar
        zoom = f"{z0}+({z1}-{z0})*on/{frames}"
        seg = Path(d) / f"s{k:03d}.mp4"
        vf = ("scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,setsar=1,fps=30,"
              f"zoompan=z='{zoom}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d=1:s=1080x1920:fps=30,"
              "eq=brightness=-0.07:contrast=1.12:saturation=1.08:gamma=0.95,"
              "colorbalance=rs=-0.03:bs=0.04:rh=0.04:bh=-0.02,"
              "unsharp=5:5:0.6,noise=alls=4:allf=t,vignette=PI/5,format=yuv420p")
        run(["ffmpeg", "-y", "-v", "error", "-ss", f"{ini:.2f}", "-t", f"{SEG}", "-i", str(src),
             "-an", "-vf", vf, "-frames:v", str(frames), "-c:v", "libx264", "-preset", "veryfast",
             "-crf", "17", str(seg)])
        segs.append(seg)
    entradas, cadena, prev = [], [], "[0:v]"
    for k, sgm in enumerate(segs):
        entradas += ["-i", str(sgm)]
        if k == 0:
            continue
        sal = f"[x{k}]"
        cadena.append(f"{prev}[{k}:v]xfade=transition=fade:duration={XF}:offset={k * (SEG - XF):.2f}{sal}")
        prev = sal
    bg = Path(d) / "fondo.mp4"
    filtro = ";".join(cadena) if cadena else "[0:v]null[x0]"
    salida = prev if cadena else "[x0]"
    run(["ffmpeg", "-y", "-v", "error", *entradas, "-filter_complex", filtro, "-map", salida,
         "-t", f"{dur:.2f}", "-c:v", "libx264", "-preset", "veryfast", "-crf", "17", str(bg)])
    return bg, [orden[k % len(orden)] for k in range(n)]


def render(bg, wav, musica, sub, salida, dur):
    fa = f"{dur:.2f}"
    if not musica:  # audio propio que ya trae su música: solo fundido final y volumen
        filtro = (f"[1:a]afade=t=out:st={dur-1.5:.2f}:d=1.5,loudnorm=I=-14:TP=-1.5:LRA=11[a];"
                  f"[0:v]subtitles={sub}:fontsdir={FUENTES}[v]")
        run(["ffmpeg", "-y", "-v", "error", "-i", str(bg), "-i", str(wav), "-filter_complex", filtro,
             "-map", "[v]", "-map", "[a]", "-t", fa, "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-maxrate", "7M", "-bufsize", "14M",
             "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
             "-movflags", "+faststart", str(salida)])
        return
    filtro = (
        f"[2:a]volume=0.5,afade=t=in:d=0.6,afade=t=out:st={dur-1.8:.2f}:d=1.8[mus];"
        "[1:a]asplit=2[vz][sc];"
        "[mus][sc]sidechaincompress=threshold=0.05:ratio=3:attack=20:release=400:makeup=1[duck];"
        "[vz][duck]amix=inputs=2:duration=first:normalize=0,"
        "loudnorm=I=-14:TP=-1.5:LRA=11[a];"
        f"[0:v]subtitles={sub}:fontsdir={FUENTES}[v]"
    )
    run(["ffmpeg", "-y", "-v", "error", "-i", str(bg), "-i", str(wav),
         "-stream_loop", "-1", "-i", str(musica), "-filter_complex", filtro,
         "-map", "[v]", "-map", "[a]", "-t", fa, "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-maxrate", "7M", "-bufsize", "14M",
         "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
         "-movflags", "+faststart", str(salida)])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("texto"); ap.add_argument("salida")
    ap.add_argument("--musica", help="música de fondo (no hace falta con --audio)")
    ap.add_argument("--audio", help="audio propio (voz, o voz + música) en lugar de la voz sintética")
    ap.add_argument("--pulir", action="store_true", help="con --audio: EQ, compresión y eco ligero")
    ap.add_argument("--ritmo", type=float, default=1.0, help="con --pulir: velocidad del habla (<1 = más pausado)")
    ap.add_argument("--tono", type=float, default=1.0,
                    help="con --pulir: factor de tono (<1 = voz más grave y gruesa, p. ej. 0.92)")
    ap.add_argument("--hasta", type=float, help="cortar el video en este segundo")
    ap.add_argument("--broll", default=",".join(BROLL_DEF))
    ap.add_argument("--color", choices=list(COLORES), default="celeste")
    ap.add_argument("--marca", default="", help="texto de marca abajo (vacío = sin marca)")
    ap.add_argument("--semilla", type=int, default=0, help="0 = orden de --broll; otro = mezcla")
    a = ap.parse_args()

    bruto = Path(a.texto).read_text(encoding="utf-8").split()
    claves = [w.strip("¡¿\"“").startswith("*") for w in bruto]
    guion = [w.replace("*", "") for w in bruto]
    texto = " ".join(guion)
    with tempfile.TemporaryDirectory() as d:
        wav = Path(d) / "voz.wav"; sub = Path(d) / "subs.ass"
        if a.audio:
            cadena = VOZ_FX.split(",", 1)[1]
            if a.tono != 1.0 or a.ritmo != 1.0:  # más grave, con más cuerpo y/o más pausado
                cadena = (f"rubberband=pitch={a.tono}:tempo={a.ritmo}," + cadena
                          + (",equalizer=f=220:t=q:w=1:g=2" if a.tono != 1.0 else ""))
            fx = ["-af", cadena] if a.pulir else []
            run(["ffmpeg", "-y", "-v", "error", "-i", a.audio, "-vn", *fx, "-ar", "48000", "-ac", "2", str(wav)])
            dur = duracion(wav) + (0.8 if a.musica else 0)
        else:
            if not a.musica:
                ap.error("--musica es obligatoria si no usas --audio")
            voz(texto, wav, d)
            dur = duracion(wav) + 0.8
        if a.hasta:
            dur = min(dur, a.hasta)
        tiempos = alinear(guion, palabras(wav))
        ass(guion, claves, tiempos, dur, a.color, a.marca, sub)
        bg, usados = fondo(a.broll.split(","), dur, d, a.semilla)
        Path(a.salida).parent.mkdir(parents=True, exist_ok=True)
        render(bg, wav, a.musica, sub, a.salida, dur)
    print(f"OK {a.salida} ({dur:.1f}s, {len(guion)} palabras, tomas: {','.join(usados)})")


if __name__ == "__main__":
    main()
