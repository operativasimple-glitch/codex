# Clipbot en servidor + app: diseño

Fecha: 2026-12-13. Sigue a `2026-12-13-clipbot-design.md`.

## Para qué sirve

Oscar quiere que todo funcione solo en un servidor (Railway), sin tener el Mac
encendido. Los clips tienen que llegar a una app propia en el móvil, en lugar
de a Telegram, y desde ahí los publica él.

Aprobado por Oscar: los clips llegan a la app y los publica él. No se apunta
solo a las campañas; se apunta él con un toque desde la app.

## Lo que hace

1. **Servidor (Railway), cada 30 minutos:**
   - Lee el directorio de Content Rewards y se queda con las campañas que
     pasan los filtros.
   - Abre la página de cada campaña nueva (las 30 mejores por pasada) y lee:
     - pago por red;
     - pago mínimo y máximo por clip;
     - presupuesto restante y categoría;
     - si es privada o pide páginas grandes.
   - Descarta las privadas.
   - Envía una notificación al móvil con las mejores nuevas (máximo 10 por
     pasada).
2. **Campañas a las que Oscar dice "Ya me he apuntado"**: con su sesión de
   Content Rewards, el servidor:
   - abre la página de la campaña;
   - saca los enlaces del material de referencia (YouTube, Google Drive,
     Dropbox, Vimeo, Twitch, Kick, X, archivos de vídeo directos);
   - descarga hasta 3 vídeos;
   - hace hasta 8 clips de cada uno con `make_clips`;
   - avisa cuando están listos.

   Si la página sigue bloqueada, la marca como "apúntate primero". Si no hay
   vídeos, la marca como "sin material". En los dos casos la app deja pegar un
   enlace o subir un vídeo a mano.
3. **App propia** (web instalable en el iPhone, en español):
   - **Campañas:** las mejores primero. Cada una muestra pago, presupuesto
     restante, máximo por clip y categoría, con tres botones: Abrir para
     apuntarme, Ya me he apuntado y Descartar.
   - **Clips:** agrupados por campaña, con su estado. Cada clip tiene:
     - vista previa;
     - **Compartir**, que abre la hoja de compartir del iPhone con el vídeo
       para mandarlo a TikTok o Instagram;
     - **Copiar texto**;
     - **Descargar**;
     - **He publicado**: pega el enlace del post y queda apuntado en el
       registro.
   - **Ganancias:** visitas, cobro bruto y neto por campaña. Las visitas se
     editan en la app.
   - **Ajustes:**
     - conectar la cuenta de Content Rewards (email y código de 6 dígitos);
     - activar notificaciones;
     - filtros;
     - estado de la última pasada.

## Lo que no hace

- No se apunta solo a campañas.
- No publica en las redes.
- No infla visitas.

## Lo que sería un fracaso aunque funcione

- Que cualquiera con la URL vea los clips o use la sesión de Oscar.
- Que llene el móvil de notificaciones.
- Recomendar campañas privadas o de páginas grandes, que Oscar no puede
  aprovechar.
- Clips que se cortan o compartir que no funciona en el iPhone.

## Restricciones

- Las campañas solo enseñan su material después de apuntarse, con la sesión
  del usuario.
- El inicio de sesión de Content Rewards es por email con código de 6 dígitos
  (o Google).
- Las notificaciones web en iPhone solo funcionan con la app añadida a la
  pantalla de inicio (iOS 16.4 o superior).
- Compartir vídeos con `navigator.share({files})` necesita que el toque del
  usuario esté reciente: el vídeo se descarga antes y el botón se activa
  cuando está listo.
- Railway cobra 5 $ al mes (5 $ de uso incluidos), a 20 $ por vCPU al mes y
  10 $ por GB de RAM al mes. Hace falta un volumen en `/data` para la base de
  datos, la sesión y los clips.
- Desde la nube de Claude no se pueden ver páginas con la sesión del usuario.
  La extracción del material se prueba con páginas de prueba y se ajusta con
  el HTML que guarde el servidor (`/data/debug`).

## Enfoques considerados

1. **Un solo servicio en Railway con la API, el trabajo en segundo plano y la
   app web** (elegido): un despliegue, un volumen y nada más que mantener.
2. Separar el trabajador y la web en dos servicios: escala mejor, pero el
   volumen no se puede compartir entre servicios en Railway y duplica el
   coste.
3. App nativa de iOS: necesita cuenta de desarrollador de Apple (99 $ al año)
   y revisión. La web instalable hace lo mismo para este uso.

Avisos por WhatsApp: descartado. Necesita cuenta de empresa de Meta,
plantillas aprobadas y mensajes de pago, y no admite vídeos de más de 16 MB.

## Decisiones tomadas por Claude

- **Tecnología:**
  - FastAPI con uvicorn.
  - SQLite en `/data`.
  - Playwright con Chromium.
  - faster-whisper con el modelo `small`, descargado al construir la imagen.
  - pywebpush para las notificaciones.
  - Frontend en HTML y JavaScript sin framework.
- **Acceso a la app:** con una contraseña (`APP_PASSWORD`) y una cookie
  firmada. La clave de firma y las claves VAPID se generan solas la primera
  vez y se guardan en `/data`.
- **Inicio de sesión en Content Rewards:** el servidor mantiene un navegador
  abierto entre el envío del código y su comprobación, hasta 10 minutos. La
  sesión se guarda en `/data/cr_session.json`, que nunca sale del servidor.
- **Límites para controlar el coste:**
  - 3 vídeos por campaña;
  - 90 minutos por vídeo;
  - 8 clips por vídeo;
  - un trabajo de clips a la vez.
- **Texto del post:** la primera frase del clip más los #hashtags y @menciones
  que aparezcan en la página de la campaña.
- **Despliegue:** con un Dockerfile y `railway.json`, desde el repositorio,
  carpeta `clipbot/`.
