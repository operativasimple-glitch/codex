# Traspaso: dónde está Clipbot y qué falta

Nota para seguir el trabajo en una conversación nueva (13 de diciembre de 2026).
Todo está en el repositorio `operativasimple-glitch/codex`, rama
`claude/relaxed-mayer-4oewu1`, carpeta `clipbot/`.

## Qué quiere Oscar

- Ganar dinero con campañas de clipping de Content Rewards
  (contentrewards.com, de Whop), que pagan por cada 1.000 visitas.
- Que todo funcione solo en un servidor (Railway), sin tener el Mac encendido.
- Que los clips lleguen a una app propia en el móvil (no Telegram ni WhatsApp)
  y publicarlos él.

Límites acordados:

- Clipbot nunca se apunta solo a campañas: Oscar se apunta y pulsa «Ya me he
  apuntado» en la app.
- Nunca publica en las redes.
- Nunca infla visitas.
- La sesión de Content Rewards (`cr_session.json`) no sale del servidor.

## Qué está hecho y probado

- **Línea de comandos** (`clipbot radar | clips | registro`). Se probó en el Mac
  de Oscar: encontró 375 campañas.
- **Servidor y app** (`clipbot servidor`): API con FastAPI, trabajo en segundo
  plano, inicio de sesión en Content Rewards con código por email, avisos push y
  app instalable para iPhone en `clipbot/web/`.
- **Imagen de Docker** (`clipbot/Dockerfile`, basada en la imagen oficial de
  Playwright 1.63.0) y `clipbot/railway.json`. Se construyó y se probó en un
  contenedor:
  - el servidor arranca;
  - Chromium funciona;
  - el radar real encontró 375 campañas y leyó el detalle de 29;
  - hizo un clip de 1080x1920 con subtítulos.
- **Pruebas:** 98 pasan. Para ejecutarlas, en `clipbot/`:
  `pip install -e '.[dev,radar,server]'`, luego `playwright install chromium`,
  luego `pytest`.
- **Documentación:**
  - `clipbot/README.md`: sección «En un servidor, con la app del móvil
    (Railway)», con los pasos de despliegue y del iPhone;
  - diseño en `docs/superpowers/specs/2026-12-13-clipbot-servidor-design.md`;
  - plan en `docs/superpowers/plans/2026-12-13-clipbot-servidor.md`.

## Desplegado en Railway (13 de diciembre de 2026, segunda conversación)

- Proyecto `athletic-success`, servicio `clipbot`, en la cuenta de Railway de Oscar
  (plan Hobby; tenía un aviso de pago atrasado que tiene que resolver él).
- Dirección: `https://clipbot-production-137d7741.up.railway.app`.
- Configuración del servicio:
  - Root Directory `clipbot`;
  - rama `claude/relaxed-mayer-4oewu1`;
  - Config-as-code `/clipbot/railway.json` (Railway no lo busca dentro de Root
    Directory);
  - volumen en `/data`;
  - variables `APP_PASSWORD` (la eligió Oscar) y `PORT=8000`.
- Cada push a la rama vuelve a desplegar (unos 10 minutos).
- La app funciona, los avisos están activados y Content Rewards está conectado.

Arreglos de esta conversación:

1. **Faltaba todo `clipbot/clipbot/clips/` en GitHub.** La regla `clips/` del
   `.gitignore` también ignoraba el código, y el servidor se caía al arrancar.
   - Las reglas ahora van ancladas (`/clips/`).
   - El paquete se reescribió a partir del plan y de las pruebas.
   - El `Dockerfile` importa todos los módulos al construir la imagen.
2. **No llegaba el email de Content Rewards.** La página vacía la casilla del
   email al terminar de cargar. Ahora se vuelve a escribir si se borra, sin pedir
   el código dos veces.
   - Si algo falla, el error explica en qué paso y qué se ve en la página.
   - Se guarda una captura, que se ve en `/api/debug/login.png` (con la
     contraseña de la app).
3. **Los clips fallaban con `open() got an unexpected keyword argument
   'metadata_errors'`.** faster-whisper 1.2.1 no funciona con PyAV 19. Ahora el
   audio se lee con ffmpeg y se pasa a Whisper ya convertido.
4. **Carpetas de Google Drive.** gdown da error si falla un solo elemento (pasó
   con «B-rolls» en Fundingpips). Ahora se usan los vídeos que sí se bajaron.
5. **La app se quedaba congelada** mientras pedía el código. Además, las
   campañas que fallan tienen un botón «Reintentar».
6. **Subtítulos dobles.** El primer clip real (THE EXOTIC) salió con los
   subtítulos del anuncio y los de Clipbot encima. Cada campaña recuerda ahora si
   lleva subtítulos, y en Clips hay un botón «Rehacer sin subtítulos» / «Rehacer
   con subtítulos» que vuelve a hacer los clips desde el material y borra los no
   publicados. Diseño en
   `docs/superpowers/specs/2026-12-13-clipbot-subtitulos-por-campana-design.md`.

## Reglas de cada campaña (15 de diciembre de 2026)

Oscar quería saber si una campaña deja pagar a TikTok para promocionar un clip.
Las reglas («Content requirements») solo se ven en Content Rewards estando
apuntado, y Claude no llega a Content Rewards desde su sesión.

- Clipbot guarda las reglas cada vez que abre la campaña con la sesión
  (`parse_detail` → `Detail.rules`).
- En Clips, cada campaña tiene «Reglas de la campaña». Si alguna regla habla de
  pagar promoción, anuncios o visitas, sale un aviso en rojo y la regla marcada
  (`talks_about_paying` en `clipbot/clipbot/detail.py`).
- Para las campañas que aún no tienen reglas, el botón «Leer reglas» las lee sin
  rehacer clips (`POST /api/campaigns/{key}/rules`, `worker.read_rules`).
- Solo se conocía la página pública. Si en una campaña real sale «No he encontrado
  las reglas en la página», hay que ajustar `_rules` en `detail.py` con una captura
  de Oscar.
- Diseño en `docs/superpowers/specs/2026-12-15-clipbot-reglas-de-campana-design.md`.

## Qué falta, en orden

1. **«Rehacer sin subtítulos» no le funcionó a Oscar en THE EXOTIC.** No ha dicho
   qué ve en la tarjeta. Aquí, un corte real sin subtítulos sale bien. Preguntar
   si se queda en cola, falla, sale «Sin vídeo» o termina con subtítulos (los que
   ya trae el anuncio no se pueden quitar).
   - Si una campaña no encuentra material, guarda su página en
     `/data/debug/<clave>.html`. Se ajusta `find_material_links` en
     `clipbot/clipbot/materials.py`.
2. **Comprobar las reglas en una campaña real** con «Leer reglas».
3. **Un vídeo de Oscar se quedó en 0 visitas en TikTok.** Lo más probable es que
   TikTok lo vea como contenido no original (el anuncio con poca edición). Se le
   dijo que mire las estadísticas del vídeo y el estado de la cuenta.
4. **Instalar la app en el iPhone.**
   1. Abrir la dirección en Safari, tocar Compartir y luego «Añadir a pantalla de
      inicio».
   2. En Ajustes, activar avisos.
5. **Comprobar en el iPhone** que llegan los avisos, que «Compartir» abre la hoja
   de compartir con el vídeo y que los subtítulos salen bien.
6. **Si Railway tarda demasiado en cada despliegue:** reordenar el `Dockerfile`
   para que las dependencias y el modelo de Whisper se instalen antes de copiar el
   código, y así queden en caché.

## Decisiones que tomó Claude (se pueden cambiar)

- **Avisos:** uno por búsqueda con las 3 mejores campañas, no uno por campaña.
- **Clips antiguos:** se borran a los 10 días (variable `DIAS_CLIPS`), porque
  cada clip ocupa 15–30 MB.
- **Contraseña de la app:** tras 8 intentos fallidos desde la misma conexión, se
  bloquea 15 minutos.
- **Campañas privadas:** se descartan las que piden páginas grandes (200K+).
- **Imagen base:** la oficial de Playwright. Pesa unos 3,5 GB, pero trae el
  Chromium que corresponde a la versión fijada.

## Detalles menores pendientes

- Ctrl+C en `clipbot radar` enseña un traceback en lugar de salir limpio.
- Los errores de yt-dlp se muestran en bruto.
- En `config.yaml`, si `redes` se escribe como texto y no como lista, se lee
  letra a letra.
- Enlaces de campaña con parámetros de seguimiento distintos podrían avisar dos
  veces de la misma campaña.

## Por qué se cambió de conversación

La conversación anterior se empezó desde la tablet. El Claude del Mac rechazaba
la conexión con el código `claude_code_other_account`, que indica que estaba
abierto con otra cuenta, así que no se pudo usar el navegador del Mac. La nueva
conversación se abre desde el ordenador, con la misma cuenta, para poder usar
su navegador.
