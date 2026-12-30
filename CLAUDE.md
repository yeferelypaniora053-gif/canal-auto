# canal-auto — reglas del proyecto

- **Con cada video entregado, pasar siempre en el mensaje:** título (+ 2 alternativas), descripción completa y hashtags.
  La ficha de cada video vive en `guiones/NNN-nombre.md`.
- **Mensajes:** inspiradores, de superación personal, **siempre hablando de Dios** (fe, propósito, confianza en Dios).
  Citas bíblicas solo si son textuales y reales (RVR1960), con la referencia correcta; si no, como idea, no como cita.
- **Audio: solo la voz, sin música de fondo** (`narrar_y_montar.sh ... -`).
- **Voz:** la de Yefer clonada (`scripts/voz_clonada.py`, referencia `audio/voz-referencia.wav`, notas en
  `audio/voz-yefer/`, fuera del repo público), un poco más grave y gruesa: `TONO=0.92` (por defecto, muestra D elegida por Yefer).
- **Duración:** más de 1 minuto (≈160 palabras). Evitar frases de 1–2 palabras sueltas: la voz las repite.
- **Imagen:** estilo de la skill `video-motivacional-lujo` (b-roll de lujo oscuro, fundidos, zoom lento,
  subtítulos palabra por palabra al centro con palabras clave en color). Sin marca de agua.
