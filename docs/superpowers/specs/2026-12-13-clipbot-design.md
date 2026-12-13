# Clipbot: diseño

Fecha: 2026-12-13

## Para qué sirve

Oscar quiere ganar dinero con campañas de clipping. En ellas, una marca o un
streamer paga por cada 1.000 visitas de los clips que el clipper publica en
TikTok, YouTube Shorts, Instagram Reels o X.

Apuntarse a una campaña es un clic y no da dinero. El dinero sale de las
visitas. Por eso el bot no se apunta solo. Ahorra el tiempo que de verdad
cuesta:

1. Encontrar pronto las campañas que mejor pagan y a las que aún les queda
   presupuesto.
2. Convertir el vídeo largo de la campaña en clips verticales listos para
   subir.
3. Saber qué campañas compensan.

Oscar pidió centrarse en las campañas y en las webs que más dinero dan.

## Qué webs (investigación del 2026-12-13)

| Plataforma | Pago típico por 1.000 visitas | Notas |
|---|---|---|
| Whop Content Rewards | 0,05 a 6 $ (mediana 1 $) | La más grande, con cientos de campañas. 10 % de comisión. |
| Vyro (MrBeast) | 0,70 a 2 $ | Pocas campañas, unas 4. Pide unas 5.000 visitas por publicación. |
| Clipping.io | 1 a 3 $ | Más pequeña. |
| Promote.fun | 0,20 a 2,25 $ | Presupuestos de 1.000 a 8.000 $. |
| Klippify | 1 $ | Pago semanal. |

Las cifras vienen de blogs de terceros y se contradicen entre sí. Se toman
como orientación. Whop tiene con diferencia más campañas y más presupuesto
total, así que es la fuente por defecto. Las demás se pueden añadir poniendo
su página de campañas en la configuración.

## Objetivos

- `clipbot radar`: vigila las páginas de campañas y avisa por Telegram (o por
  pantalla) de las nuevas que pasen los filtros. Las ordena por lo que más
  dinero pueden dar.
- `clipbot clips <enlace o archivo>`: saca entre 5 y 10 clips verticales
  (1080x1920) de 20 a 60 segundos, con subtítulos grandes quemados en el
  vídeo y elegidos por los momentos con más gancho.
- `clipbot registro`: apunta qué clip subiste a qué campaña y cuántas visitas
  lleva, y calcula cuánto vas a cobrar por campaña.

## Lo que no hace

- No se apunta solo a las campañas, no publica clips ni envía enlaces para
  cobrar. Lo hace Oscar con un clic, para no arriesgar la cuenta.
- No infla visitas ni interacciones. Es fraude, las campañas lo detectan y
  dejan de pagar.

## Lo que sería un fracaso aunque funcione

- Avisos de campañas sin presupuesto o que pagan poco: es ruido.
- Avisar dos veces de la misma campaña.
- Clips que empiezan a mitad de frase o con subtítulos ilegibles.
- Que el bot haga algo en nombre de Oscar en una plataforma.

## Restricciones

- Esta sesión en la nube no puede leer el directorio de Whop. El radar se
  probará con textos de tarjetas de campaña reales sacados de la
  investigación, y se comprobará en vivo la primera vez que Oscar lo ejecute
  en su ordenador.
- Los directorios de campañas se cargan con JavaScript, así que hace falta un
  navegador sin ventana (Playwright con Chromium).
- La transcripción usa un modelo de Whisper que se descarga la primera vez.
  Aquí no se puede descargar, así que en las pruebas se sustituye por una
  transcripción falsa.
- Funciona con Python 3.10 o superior y ffmpeg.

## Enfoques considerados

1. **Navegador que lee la página como la ve una persona, y extracción por el
   texto visible** (elegido). Busca en la página cada bloque con un pago por
   1.000 visitas ("$1.50 / 1K", "CPM: $2 per 1,000 views", "$1,000 per 1M
   views"). Toma la tarjeta que lo contiene y saca de su texto el pago, el
   presupuesto, lo pagado, las redes y el enlace. Sirve para cualquier web de
   campañas sin escribir código para cada una, y aguanta cambios de diseño.
2. **Leer la API interna de cada web.** Es más exacto, pero no la podemos ver
   desde aquí, cambia sin aviso y habría que mantener una por plataforma.
3. **Usar scrapers de pago de terceros (Apify).** Funciona ya, pero cuesta
   dinero, depende de otros y solo cubre Whop.

Se elige el 1 porque cubre varias webs, no cuesta nada y no depende de una
estructura interna que no podemos ver.

## Cómo funciona

### Radar

- La configuración (`config.yaml`) tiene las páginas a vigilar, los filtros
  (pago mínimo por 1.000, presupuesto restante mínimo, redes que usas y
  palabras a excluir) y cada cuántos minutos mira.
- El navegador abre cada página y hace scroll para cargar más tarjetas. Por
  cada tarjeta devuelve su texto y su enlace.
- El análisis del texto es Python puro, con pruebas. Entiende:
  - el pago por 1.000 visitas en sus formas comunes: por 1K, por 1.000 o por
    1M (que divide entre 1.000);
  - "$A of $B paid out" y "Budget: $B";
  - las redes: TikTok, Instagram, YouTube y X.
- Lo que queda de presupuesto es presupuesto menos lo pagado. Puntuación:
  pago por 1.000 × factor de presupuesto restante (más restante, más nota),
  con castigo si ya se ha gastado más del 80 %.
- Una base SQLite guarda las campañas vistas por su enlace. Solo avisa de las
  nuevas o de las que han subido el pago.
- Telegram si existen `TELEGRAM_BOT_TOKEN` y `TELEGRAM_CHAT_ID`; si no, por
  pantalla.
- `--una-vez` para una pasada; sin esa opción, repite cada N minutos.
  `--guardar-html` guarda la página en bruto para ajustar el análisis si una
  web cambia.

### Clips

- Si recibe un enlace, lo descarga con yt-dlp. Si recibe un archivo, lo usa
  tal cual.
- Transcribe con faster-whisper y tiempos por palabra.
- Candidatos: ventanas de 20 a 60 segundos que empiezan y acaban en límites
  de frase.
- Puntuación de cada candidato:
  - palabras por segundo;
  - gancho en los 3 primeros segundos (pregunta, número, exclamación o
    palabras como "nadie", "secreto", "nunca", "never", "nobody", "secret");
  - volumen medio;
  - castigo por silencios largos.
- Se eligen los mejores sin que se solapen.
- Render con ffmpeg: fondo con el mismo vídeo desenfocado y el vídeo encajado
  en el centro a 1080x1920. Subtítulos ASS en negrita, grandes, de 2 o 3
  palabras cada vez, en el tercio inferior.

### Registro

- `clipbot registro nuevo <campaña> <enlace del post> --pago 1.5`
- `clipbot registro visitas <id> <número>`
- `clipbot registro informe`: visitas y cobro estimado por campaña, después
  del 10 % de comisión de Whop (configurable).

## Lo que queda a quien lo construya

- La estructura interna del código, los nombres de los módulos y las
  bibliotecas exactas para las pruebas.
- Los pesos exactos de la puntuación (empezar sencillo y documentarlos).

## Decisiones tomadas por Claude

- Python y una línea de comandos, con mensajes en español.
- Telegram para los avisos.
- Whop como fuente por defecto.
- Todo vive en la carpeta `clipbot/` de este repositorio, aparte de la app de
  ahorro.
