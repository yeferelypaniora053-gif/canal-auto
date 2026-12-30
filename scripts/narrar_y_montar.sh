#!/bin/bash
# Uso: scripts/narrar_y_montar.sh <guion.txt> <video.mp4> <musica.mp3 | -> [opciones extra de hacer_short.py]
# Usa "-" en lugar de la música para un video solo con voz.
# Narra el guion con la voz clonada (audio/voz-referencia.wav) y monta el Short.
set -e
cd "$(dirname "$0")/.."
G="$1"; OUT="$2"; MUS="$3"; shift 3
VOZ="audio/$(basename "${G%.txt}")-voz.wav"
HF_HUB_DISABLE_XET=1 "${CHATTERBOX_PY:-python3}" scripts/voz_clonada.py "$G" "$VOZ" 2>&1 | grep -E '^\[|^OK|^REVISAR|^  '
# acorta las pausas largas a 0,3 s
ffmpeg -v error -y -i "$VOZ" -af "silenceremove=start_periods=1:start_threshold=-40dB:stop_periods=-1:stop_duration=0.3:stop_threshold=-40dB" "$VOZ.tmp.wav" && mv "$VOZ.tmp.wav" "$VOZ"
MUSARG=(); [ "$MUS" != "-" ] && MUSARG=(--musica "$MUS")
python3 scripts/hacer_short.py "$G" "$OUT" --audio "$VOZ" --pulir --tono "${TONO:-0.86}" --ritmo "${RITMO:-0.94}" "${MUSARG[@]}" "$@"
