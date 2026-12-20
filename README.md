# canal-auto

Canal de videos automatizado: idea → guion → voz → video → subtítulos → publicación.

## Carpetas
- `guiones/`    guiones y títulos generados
- `audio/`      narraciones (voz en off)
- `videos/`     videos renderizados (verticales 1080x1920)
- `miniaturas/` miniaturas
- `scripts/`    automatización del flujo

## Crear un Short

```bash
HF_HUB_DISABLE_XET=1 PIPER_BIN=<ruta a piper> WHISPER_PY=<python con faster-whisper> \
  python3 scripts/hacer_short.py guiones/001-disciplina.txt videos/001-disciplina.mp4 \
  --titulo "OBLÍGATE AUNQUE|NO TENGAS *GANAS*"
```

Voz: Piper `es_MX-ald-medium` (gratis, sin conexión; descarga el `.onnx` en `scripts/voces/` desde
huggingface.co/rhasspy/piper-voices). Para usar ElevenLabs hacen falta créditos en la cuenta.
