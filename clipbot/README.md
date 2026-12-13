# Clipbot

Te ayuda a ganar dinero con campañas de clipping. En ellas, una marca o un
streamer te paga por cada 1.000 visitas de los clips que subes a TikTok,
YouTube Shorts, Instagram Reels o X.

Hace tres cosas:

1. **Radar** (`clipbot radar`): vigila las webs de campañas y te avisa, por
   Telegram o por pantalla, de las nuevas que pagan bien y a las que aún les
   queda presupuesto. Pone primero las que más dinero pueden dar.
2. **Clips** (`clipbot clips`): convierte el vídeo largo de una campaña en
   clips verticales de 20 a 60 segundos, con subtítulos grandes. Elige los
   momentos con más gancho.
3. **Registro** (`clipbot registro`): apunta qué clip subiste a qué campaña y
   cuántas visitas lleva, y calcula cuánto vas a cobrar.

También puede funcionar **solo en un servidor, con una app para el móvil**
donde te llegan los clips listos para publicar: mira
[En un servidor](#en-un-servidor-con-la-app-del-móvil-railway).

**Lo que no hace:** no se apunta a campañas, no publica clips y no envía
enlaces para cobrar. Eso lo haces tú con un clic, para que tu cuenta no corra
riesgo. Tampoco infla visitas: es fraude y las campañas dejan de pagar.

## En un servidor, con la app del móvil (Railway)

Así funciona solo, sin tener el Mac encendido. Un servidor busca campañas cada
30 minutos, prepara los clips de las campañas a las que te apuntas y te los deja
en una app en tu móvil. Tú solo te apuntas y publicas.

El día a día:

1. Te llega un aviso: «3 campañas nuevas».
2. En la pestaña Campañas, toca «Abrir y apuntarme», apúntate en Content Rewards
   y vuelve para tocar «Ya me he apuntado».
3. El servidor lee el material de la campaña, hace los clips y te avisa:
   «Clips listos».
4. En la pestaña Clips, toca un clip y luego «Compartir» para mandarlo a TikTok,
   Instagram o YouTube. El texto con los hashtags se copia solo: pégalo al
   publicar.
5. Toca «He publicado» y pega el enlace del post. En Ganancias apuntas sus
   visitas y ves lo que llevas.

Si una campaña no trae vídeos que el servidor pueda bajar, la app te deja pegar
un enlace o subir el vídeo desde el móvil («Añadir vídeo»).

### Ponerlo en marcha (una vez, unos 15 minutos)

1. Crea una cuenta en [railway.com](https://railway.com) con tu GitHub y elige
   el plan Hobby (5 $ al mes, con 5 $ de uso incluidos).
2. **New Project → Deploy from GitHub repo** y elige este repositorio.
3. En el servicio, **Settings → Root Directory**: `clipbot`. Railway encuentra el
   `Dockerfile` y construye la imagen. La primera vez tarda unos 10 minutos.
   En **Settings → Config-as-code** añade la ruta `/clipbot/railway.json`, para
   que Railway use el healthcheck (no busca ese archivo dentro de Root Directory).
4. Añade un **volumen** al servicio con ruta de montaje `/data`. Ahí se guardan
   las campañas, los clips y tu sesión de Content Rewards.
5. En **Variables**, crea `APP_PASSWORD` con una contraseña larga que no uses en
   otro sitio. Es la que te pedirá la app. Crea también `PORT` con `8000`.
6. En **Settings → Networking**, pulsa **Generate Domain** (puerto `8000`). Esa es la dirección
   de tu app, algo como `clipbot-production.up.railway.app`.

### En el iPhone

1. Abre esa dirección en Safari y entra con tu contraseña.
2. Toca Compartir y luego «Añadir a pantalla de inicio». Desde ahora abre
   Clipbot desde ese icono.
3. En Ajustes, toca «Activar avisos». En iPhone solo funciona desde el icono de
   la pantalla de inicio (iOS 16.4 o posterior).
4. En Ajustes, en «Cuenta de Content Rewards», escribe tu email, toca «Enviar
   código» y escribe el código que te llega. Content Rewards solo enseña el
   material de una campaña a quien está apuntado, así que sin esto el servidor no
   puede hacer los clips. Tu sesión se queda en el servidor y la app nunca la
   enseña.

Los filtros (pago mínimo, presupuesto restante, palabras a evitar) se cambian en
Ajustes.

### Variables opcionales

| Variable | Para qué | Por defecto |
|---|---|---|
| `INTERVALO_MINUTOS` | cada cuántos minutos busca campañas | `30` |
| `WHISPER_MODEL` | modelo de transcripción: `base` gasta menos, `medium` acierta más | `small` |
| `DIAS_CLIPS` | días que se guardan los clips antes de borrarlos | `10` |

### Cuánto cuesta

Railway cobra por uso: unos 10 $ al mes por cada GB de memoria, 20 $ al mes por
cada CPU y 0,15 $ al mes por cada GB de disco. Clipbot pasa casi todo el tiempo
parado; gasta al buscar campañas y, sobre todo, al hacer clips. Cuenta con unos
5 a 15 $ al mes en total. Para gastar menos, usa `INTERVALO_MINUTOS=60` y
`WHISPER_MODEL=base`.

Cada clip ocupa unos 15 a 30 MB, así que Clipbot borra solo los que tienen más
de `DIAS_CLIPS` días. Los posts que apuntaste se quedan en Ganancias.

### Probarlo en tu ordenador

```bash
pip install -e '.[radar,clips,server]'
playwright install chromium
APP_PASSWORD=una-contraseña clipbot servidor --datos ./datos --port 8000
```

Y abre http://localhost:8000.

## Qué webs pagan más (diciembre de 2026)

| Plataforma | Pago típico por 1.000 visitas | Notas |
|---|---|---|
| Whop Content Rewards | 0,05 a 6 $ (mediana 1 $), alguna hasta 21 $ | La más grande: unas 500 campañas en [contentrewards.com](https://contentrewards.com/c/discover/clipping). 10 % de comisión. Viene configurada. |
| Vyro (MrBeast) | 0,70 a 2 $ | Pocas campañas. Pide unas 5.000 visitas por publicación. |
| Clipping.io | 1 a 3 $ | Más pequeña. |
| Promote.fun | 0,20 a 2,25 $ | Presupuestos de 1.000 a 8.000 $. |
| Klippify | 1 $ | Pago semanal. |

Las cifras son orientativas: vienen de blogs y cambian cada semana. Para
vigilar otra web, añade su página de campañas en `config.yaml`.

## Instalación

Necesitas Python 3.10 o superior y [ffmpeg](https://ffmpeg.org/download.html).

```bash
cd clipbot
pip install -e '.[radar,clips]'
playwright install chromium
cp config.example.yaml config.yaml
```

## Avisos por Telegram (opcional)

1. En Telegram, habla con **@BotFather**, escribe `/newbot` y copia el token
   que te da.
2. Escribe cualquier mensaje a tu bot nuevo.
3. Abre `https://api.telegram.org/bot<TOKEN>/getUpdates` en el navegador y
   copia el número de `"chat":{"id": ...}`.
4. Antes de lanzar el radar:

```bash
export TELEGRAM_BOT_TOKEN="el token"
export TELEGRAM_CHAT_ID="el número"
```

Sin estas dos variables, los avisos salen por pantalla.

## Uso

### Radar

```bash
# La primera vez: una sola pasada, guardando las páginas para revisar
clipbot radar --una-vez --guardar-html debug/

# Después: déjalo vigilando (mira cada 15 minutos, se cambia en config.yaml)
clipbot radar
```

Cada aviso trae el pago por 1.000 visitas, cuánto presupuesto queda y el
enlace para apuntarte. Solo te avisa una vez de cada campaña, salvo que suba
el pago. En cada pasada te avisa como mucho de las 10 mejores (`max_avisos`);
el resto las recuerda sin mandarte nada.

En `config.yaml` eliges:

- el pago mínimo;
- el presupuesto restante mínimo;
- las redes en las que publicas (en Content Rewards las redes salen como
  iconos, así que ahí este filtro no descarta nada);
- palabras que no quieres en el título.

**Si la primera pasada no encuentra campañas**, la web puede haber cambiado
de diseño. Mira los archivos de `debug/` y comprueba que la dirección de
`config.yaml` abre la lista de campañas en tu navegador.

### Clips

```bash
clipbot clips "https://www.youtube.com/watch?v=..." --idioma es
clipbot clips video.mp4 --n 10 --min 15 --max 45 --salida clips/
```

En la carpeta de salida aparecen `clip_01.mp4`, `clip_02.mp4`, etc., y
`clips.txt` con lo que se dice en cada clip, para escribir el texto del post.
La primera vez descarga el modelo de transcripción, que ocupa unos cientos de
MB. Usa solo vídeos que la campaña te permite recortar.

### Registro

```bash
clipbot registro nuevo "Gym Brand" https://www.tiktok.com/@tu/video/123 --pago 1.5
clipbot registro visitas 1 120000
clipbot registro informe
```

```
Campaña                        Posts      Visitas    Bruto $     Neto $
Gym Brand                          2      120,000     180.00     162.00
TOTAL                              2      120,000     180.00     162.00
(Neto = bruto menos la comisión del 10%)
```

## Consejos para sacar más

- Entra pronto en las campañas: las primeras horas tienen todo el presupuesto.
- Una campaña con el 80 % del presupuesto gastado puede cerrarse antes de que
  tus visitas cuenten. El radar las pone más abajo.
- Publica varios clips de la misma campaña en cuentas de nicho; el gancho de
  los 3 primeros segundos es lo que más cuenta.

## Pruebas

```bash
pip install -e '.[dev,radar,server]'
playwright install chromium
pytest
```
