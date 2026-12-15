# Clipbot: reglas de cada campaña (diseño corto)

## Por qué

Oscar quiere saber, antes de pagar a TikTok para promocionar un clip, si la campaña
lo permite. Las reglas («Content requirements») solo se ven en Content Rewards
cuando estás apuntado. Claude no puede leerlas: desde su sesión no llega a Content
Rewards y la sesión de Oscar no sale del servidor. Clipbot sí puede, porque ya abre
la página de la campaña con esa sesión.

## Qué

- En la pestaña Clips, cada campaña tiene un apartado desplegable «Reglas de la
  campaña» con las reglas tal cual las escribe Content Rewards (en inglés).
- Si alguna regla habla de pagar promoción, anuncios o visitas, se ve un aviso en
  rojo sin abrir el desplegable: «Ojo: alguna regla habla de pagar promoción,
  anuncios o visitas. Léelas antes de pagar a TikTok». Esas reglas salen marcadas.
- Si ninguna lo menciona, dentro del desplegable pone: «Ninguna regla habla de
  promoción pagada. Si vas a pagar, pregunta antes a la campaña». Que no lo digan
  no quiere decir que esté permitido.
- Clipbot guarda las reglas cada vez que abre la campaña con la sesión: al pulsar
  «Ya me he apuntado», «Reintentar» o «Rehacer».
- Para las campañas que ya tienen clips y aún no tienen reglas, hay un botón
  «Leer reglas». Abre la página con la sesión (unos 20 segundos), guarda las reglas
  y no rehace los clips.
- Si la página no trae el apartado de reglas, lo dice, enlaza la campaña y deja
  volver a intentarlo con «Leer otra vez».

## No incluye

- Traducir las reglas.
- Enseñar reglas en la pestaña Campañas: ahí aún no estás apuntado y no se ven.
- Decidir si algo está permitido. Clipbot solo marca las reglas que hablan del tema.
- Volver a leer las reglas por su cuenta cada cierto tiempo.

## Formas consideradas

1. **Guardar las reglas al abrir la campaña y botón «Leer reglas» (elegida).** Las
   campañas nuevas las traen solas y las ya hechas se leen sin rehacer clips.
2. **Solo al abrir la campaña.** Más simple, pero para ver las reglas de THE EXOTIC,
   omeo.chat o Fundingpips habría que rehacer sus clips.
3. **Releerlas solas en cada ronda del radar.** Siempre al día, pero abre
   Chromium con la sesión cada 30 minutos por campaña sin que haga falta.

## Decisiones de Claude

- Solo tenemos la versión pública de la página. El analizador busca la línea
  «Content requirements», salta la línea «N rules» y copia las líneas siguientes
  hasta el siguiente apartado conocido (Reference materials, Brief, Creator
  requirements, Top clippers, «—», «views»). Como máximo 30 reglas de 500 letras.
  Si Content Rewards las pinta de otra forma, se ajusta con una captura de Oscar.
- `Detail` gana `rules`: `None` si la página no las enseña (no apuntado o página
  pública) y una lista, quizá vacía, si las enseña. Los detalles guardados antes de
  este cambio no tienen `rules` y cuentan como «aún no leídas».
- Una regla «habla de pagar» si contiene, sin distinguir mayúsculas: paid, promot…,
  boost…, ads, advertis…, spark, buy…, bought, purchas…, bot, bots, botting,
  botted, fake, artificial…, inflat…. No se busca «ad» suelto, para no marcar las
  reglas que piden poner #ad.
- El marcado se calcula en el servidor (`campaign_json`), así que los detalles
  antiguos también se marcan sin migración.
- Ruta nueva `POST /api/campaigns/{key}/rules`, que lee la página en un hilo
  (`run_in_threadpool`) para no congelar la app. Responde con error claro si falta
  conectar la cuenta, si la sesión ha caducado o si Content Rewards dice que no
  estás apuntado.
- La lectura vive en `worker.read_rules`, que comparte con `process_campaign` la
  comprobación de sesión caducada.
