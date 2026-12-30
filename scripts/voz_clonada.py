#!/usr/bin/env python3
"""Narra un texto con la voz de audio/voz-referencia.wav (Chatterbox Multilingual, MIT).

Uso: python voz_clonada.py <texto.txt> <salida.wav> [--ref audio/voz-referencia.wav]

Genera frase por frase y comprueba cada una con Whisper: si la voz se salta palabras,
repite o inventa, la vuelve a generar (hasta --intentos veces) y se queda con la mejor.
Recorta el silencio de cada frase y las une con pausas de 0,25 s. Los *asteriscos* se ignoran.
"""
import argparse, difflib, hashlib, re, unicodedata
from pathlib import Path
import numpy as np, torch, torchaudio as ta
from chatterbox.mtl_tts import ChatterboxMultilingualTTS
from faster_whisper import WhisperModel

RAIZ = Path(__file__).resolve().parent.parent
ap = argparse.ArgumentParser()
ap.add_argument("texto"); ap.add_argument("salida")
ap.add_argument("--ref", default=str(RAIZ / "audio" / "voz-referencia.wav"))
ap.add_argument("--expresion", type=float, default=0.55)
ap.add_argument("--cfg", type=float, default=0.45)
ap.add_argument("--intentos", type=int, default=3)
ap.add_argument("--minimo", type=float, default=0.9, help="coincidencia mínima con el guion (0-1)")
a = ap.parse_args()

NUM = {"goliath": "goliat", "10": "diez", "3": "tres", "5": "cinco", "1": "uno", "2": "dos", "4": "cuatro"}


def norm(t):
    t = unicodedata.normalize("NFD", t.lower().replace("%", " por ciento"))
    t = "".join(c if c.isalnum() else " " for c in t if unicodedata.category(c) != "Mn")
    return [NUM.get(w, w) for w in t.split()]


texto = Path(a.texto).read_text(encoding="utf-8").replace("*", "")
frases = [f.strip() for f in re.split(r"(?<=[.!?])\s+|\n+", texto) if f.strip()]
torch.set_num_threads(4)
m = ChatterboxMultilingualTTS.from_pretrained(device="cpu")
asr = WhisperModel("small", device="cpu", compute_type="int8")
pausa = torch.zeros(1, int(m.sr * 0.25))


def recortar(w, umbral=0.01, margen=0.06):
    v = (w.abs() > umbral).nonzero()
    if len(v) == 0:
        return w
    k = int(m.sr * margen)
    return w[:, max(v[0, 1].item() - k, 0): v[-1, 1].item() + k]


def oir(w):
    x = ta.functional.resample(w, m.sr, 16000)[0].numpy().astype(np.float32)
    return " ".join(s.text for s in asr.transcribe(x, language="es")[0])


cache = Path(a.salida).with_suffix("").parent / (Path(a.salida).stem + "-frases")
cache.mkdir(parents=True, exist_ok=True)
partes, flojas = [], []
for i, f in enumerate(frases, 1):
    clave = hashlib.sha1(f"{f}|{a.ref}|{a.expresion}|{a.cfg}".encode()).hexdigest()[:12]
    guardada = cache / f"{clave}.wav"
    if guardada.exists():  # frase ya generada y aprobada: se reutiliza
        w, _ = ta.load(str(guardada))
        print(f"[{i}/{len(frases)}] guardada  {f}", flush=True)
        partes += [w, pausa]
        continue
    mejor, nota = None, -1.0
    for intento in range(1, a.intentos + 1):
        w = recortar(m.generate(f, language_id="es", audio_prompt_path=a.ref,
                                exaggeration=a.expresion, cfg_weight=a.cfg))
        oido = oir(w)
        r = difflib.SequenceMatcher(None, norm(f), norm(oido)).ratio()
        print(f"[{i}/{len(frases)}] intento {intento}: {r:.0%}  {f}" + ("" if r >= a.minimo else f"  (oído: {oido.strip()})"), flush=True)
        if r > nota:
            mejor, nota = w, r
        if r >= a.minimo:
            break
    if nota < a.minimo:
        flojas.append(f"{i}: {f} ({nota:.0%})")
    else:
        ta.save(str(guardada), mejor, m.sr)
    partes += [mejor, pausa]
ta.save(a.salida, torch.cat(partes, dim=1), m.sr)
print("OK", a.salida)
if flojas:
    print("REVISAR (no llegaron al mínimo):", *flojas, sep="\n  ")
