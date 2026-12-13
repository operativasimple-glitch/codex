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

## Qué falta, en orden

1. **Desplegar en Railway.** Se hace desde el navegador del ordenador de Oscar.
   - Solo Oscar puede crear la cuenta (entrando con GitHub), elegir el plan Hobby
     con su tarjeta e inventar la contraseña de la app.
   - Con eso hecho, el resto es:
     1. New Project → Deploy from GitHub repo → `codex`.
     2. En Settings: Root Directory `clipbot`, Branch
        `claude/relaxed-mayer-4oewu1`, o `main` si antes se fusiona la rama.
     3. Añadir un volumen montado en `/data`.
     4. Crear la variable `APP_PASSWORD`.
     5. En Settings → Networking → Generate Domain.
   - La primera construcción tarda unos 10 minutos, porque descarga el modelo de
     voz de Whisper.
   - El healthcheck es `/api/health`.
2. **Instalar la app en el iPhone.**
   1. Abrir el dominio en Safari, tocar Compartir y luego «Añadir a pantalla de
      inicio».
   2. Abrir la app desde ese icono.
   3. En Ajustes, activar avisos.
   4. En Ajustes, conectar Content Rewards con el email y el código.
3. **Probar con una campaña real a la que Oscar se apunte.** Esto todavía no se
   ha podido probar, porque necesita su sesión.
   - Si el servidor no encuentra el material, guarda la página de la campaña en
     `/data/debug/<clave>.html`.
   - Con ese HTML se ajusta `clipbot/clipbot/materials.py`
     (`find_material_links`) o `process_campaign` en `clipbot/clipbot/worker.py`.
   - Para leer ese archivo hace falta entrar al volumen, por ejemplo con
     `railway ssh`. Otra opción es añadir a la app un endpoint protegido que lo
     descargue.
4. **Comprobar en el iPhone** que llegan los avisos, que «Compartir» abre la hoja
   de compartir con el vídeo y que la transcripción y los subtítulos salen bien.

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
