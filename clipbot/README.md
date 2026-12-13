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

**Lo que no hace:** no se apunta a campañas, no publica clips y no envía
enlaces para cobrar. Eso lo haces tú con un clic, para que tu cuenta no corra
riesgo. Tampoco infla visitas: es fraude y las campañas dejan de pagar.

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
pip install -e '.[dev,radar]'
pytest
```
