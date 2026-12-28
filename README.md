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
PIPER_BIN=<ruta a piper> WHISPER_PY=<python con faster-whisper> \
  python3 scripts/hacer_short.py guiones/001-disciplina.txt videos/001-disciplina.mp4 \
  --musica musica/404.mp3 --color celeste
```

- En el `.txt`, las palabras entre `*asteriscos*` salen más grandes y en color (`--color celeste|rosa`).
- B-roll de lujo en `broll/`, con cambio de toma cada 2,6 s. `--semilla N` cambia el orden de las tomas.
- Voz Piper procesada (más grave, compresión y eco) + música con ducking bajo la voz, a -14 LUFS.
- Subtítulos palabra por palabra al centro, con los números en cifra y la marca "CAMINO AL 1%" abajo.
- Para descargar b-roll y música, ver `CREDITOS.md`.

## Voz clonada

Las grabaciones de voz de referencia (`audio/voz-referencia.wav`, `audio/voz-yefer/`) **no se suben** a este
repositorio público, para que nadie pueda clonar la voz. Guárdalas aparte (copia de seguridad) y colócalas en
`audio/` antes de usar `scripts/narrar_y_montar.sh`.
