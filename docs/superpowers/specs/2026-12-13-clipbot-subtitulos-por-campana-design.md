# Clipbot: subtítulos por campaña (diseño corto)

## Por qué

El primer clip real (exotic.xyz) salió con subtítulos dobles: el anuncio ya traía
los suyos y Clipbot puso los de Whisper a la misma altura. No hay una forma fiable
de detectar texto ya incrustado, así que Oscar decide por campaña.

## Qué

- Cada campaña recuerda si lleva subtítulos. Por defecto, sí.
- En la pestaña Clips, cada campaña que ya tiene clips, y que no está en cola ni
  trabajando, tiene un botón «Rehacer sin subtítulos». Cuando la opción está
  apagada, el botón es «Rehacer con subtítulos».
- Al pulsarlo:
  - se cambia la opción;
  - la campaña se vuelve a poner en cola desde su material: se descarga, se
    transcribe y se cortan los clips otra vez;
  - cuando hay clips nuevos, se borran los anteriores que no estén marcados como
    publicados (fila y archivo);
  - los publicados se quedan, porque cuentan en Ganancias.
- Si al rehacer no sale ningún clip (fallo o sin material), los anteriores se
  quedan y el reemplazo sigue pendiente. El siguiente intento que funcione, ya sea
  con «Reintentar» o con «Añadir vídeo», hace el reemplazo.
- «Reintentar» y «Más clips con otro vídeo» respetan la opción de la campaña.

## No incluye

- Detectar solo si el vídeo ya trae texto.
- Mover los subtítulos de sitio.
- Guardar los vídeos originales: se siguen borrando al terminar, por el disco.
- Rehacer clips que salieron de un vídeo subido desde el móvil: ese vídeo ya no
  está y habría que subirlo otra vez.

## Formas consideradas

1. **Rehacer desde el material (elegida por Oscar).** Tarda lo mismo que la
   primera vez y no gasta disco de más.
2. **Guardar los originales unos días y volver a cortar.** Rehacer tardaría
   segundos, pero los originales ocupan cientos de MB por campaña y llenarían el
   volumen de Railway.

## Decisiones de Claude

- En la tabla `campaigns` hay dos columnas nuevas, `subtitles` (1 o 0) y
  `redo_upto` (el último id de clip que había al pedir rehacer, o NULL). Se añaden
  con `ALTER TABLE` si faltan, porque la base de datos de Railway ya existe.
  - Se usa el id y no la hora porque así el corte es exacto.
- Sin subtítulos, el clip se monta igual pero con una lista de palabras vacía.
  Así `render_clip` no cambia.
- El reemplazo se hace donde se guardan los clips nuevos (`_clips_from_videos`),
  que comparten el material de la campaña y lo añadido a mano.
- Hay una ruta nueva, `POST /api/campaigns/{key}/redo` con `{subtitles: bool}`.
  En `/api/clips`, cada grupo trae `subtitles`.
