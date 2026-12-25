# Tres Niveles: bot e indicador para MetaTrader 5

| Archivo | Qué hace |
|---|---|
| `TresNiveles_Indicador.mq5` | Dibuja la banda de ruido, L1/L2/L3 y las flechas de señal. No opera. |
| `TresNiveles_Bot.mq5` | Opera esas mismas señales con control de riesgo de prop firm. |

**Léelo antes de pagar un challenge:** en ninguna fecha de inicio desde enero de 2025 habría cobrado de un challenge en dos meses. Aprobar la 1-Step llevó de 68 a 510 días. La ventaja medida es pequeña y podría ser suerte (ver [Resultados](#resultados)). Úsalo en demo.

![El indicador en MetaTrader 5](indicador.png)

## Las dos estrategias

Se elige con `InpEstrategia`.

**Rotura (por defecto, solo Nasdaq).** A favor del precio cuando sale de lo normal:

- Mide cuánto se ha alejado el precio de la apertura de Nueva York, de media, a cada hora en los últimos 14 días. Eso forma una **banda de ruido**.
- Si una hora cierra **por encima** de la banda, compra; si cierra **por debajo**, vende. Decide a las 18:00, 19:00, 20:00 y 21:00 del servidor.
- **Una operación al día** como mucho. Stop a la distancia recorrida desde la apertura (entre 0,35 y 1 sigma). Sin objetivo: sale a las 22:45.
- No opera en festivos ni medias sesiones de EE. UU.

**Rebote (la primera versión).** En contra del precio en L1, L2 y L3. **Pierde** en las pruebas; queda por si quieres seguir estudiando los niveles de las capturas.

- **L3** = apertura del día. **L1** y **L2** = apertura ± 1 sigma. Cada nivel es una zona de ± 0,04 sigmas.
- Entra cuando una vela toca la zona y cierra fuera, a favor del sesgo de D1 y H1. Objetivo: el siguiente nivel.

Ninguna usa martingala ni grid, y nunca dejan posiciones de un día para otro.

## Instalación

1. En MT5: **Archivo → Abrir carpeta de datos → MQL5**.
2. Copia el bot en `Experts` y el indicador en `Indicators`.
3. Abre cada archivo con doble clic (MetaEditor) y pulsa **F7** para compilar.
4. En MT5, abre el Nasdaq (`US100.cash` en FTMO) en **M5** y arrastra primero el indicador y luego el bot.
5. En el bot: elige tu **tipo de cuenta** y activa **Algo Trading**.

**Si tenías la versión anterior**, quita el bot y el indicador del gráfico y vuelve a ponerlos; si no, no verás las líneas nuevas.

**Si tu bróker no es FTMO**, comprueba `InpHoraNY`: es la hora del servidor de la vela H1 en que abre Nueva York (16 en FTMO, que abre a las 16:30).

Para que funcione sin tu ordenador encendido hace falta un VPS. MT5 para móvil no ejecuta bots.

## Reglas de FTMO que aplica

Comprobadas en [ftmo.com](https://ftmo.com/en/trading-objectives/) el 24 y 25/12/2026. FTMO [permite EAs](https://ftmo.com/en/faq/which-instruments-can-i-trade-and-what-strategies-am-i-allowed-to-use/).

| Regla | 2-Step | 1-Step | Instant | Qué hace el bot |
|---|---|---|---|---|
| Examen | 10% y 5% | 10% | no hay | Cierra todo y se para al alcanzarlo |
| Pérdida diaria | 5% | 3% | 3% | Se para al 2% |
| Pérdida total | 10% fija | 10%, sube con el balance a cierre | 10%, sube con cada cierre | Se para al 8% |
| Días mínimos | 4 | no hay | no hay | Los cuenta en el panel |
| Mejor día | sin límite | ≤ 50% del beneficio | ≤ 30% del beneficio | Corta el día al ganar 3% (Instant: 1,5%) |
| Primer pago | 14 días tras la 1ª operación | igual | igual | |
| Parte para ti | 80% (dato de terceros) | 90% | 90% | |
| Precio de 100.000 | 540 €, se devuelve con el 1er pago | 499 € | 2.999 € | |
| Noticias (cuenta fondeada) | ± 2 min | ± 2 min | sin confirmar | No entra ± 5 min; en fondeada e Instant cierra antes |
| Abrir < 2 h antes de un cierre largo | prohibido | prohibido | prohibido | No entra |
| Peticiones al servidor | 2.000/día | 2.000/día | 2.000/día | Unas pocas al día |

- **Reinicio diario**: medianoche de Praga, que es la 01:00 del servidor, o las 02:00 durante unas 4 semanas al año (marzo y finales de octubre). La primera versión no tenía en cuenta esas semanas; esta sí.

- **2-Step Swing comprada desde el 17/12/2026** (algunos países): objetivos 10% y 6%, diaria 3%. Usa **Personalizada**.
- **Otra firma**: usa **Personalizada** y copia los valores de su web. No he podido comprobar las reglas oficiales de otras firmas.
- **Si vives en EE. UU.**, FTMO funciona como FTMO US, con condiciones propias que no he comprobado. Mira antes sus reglas y si ofrece MT5.
- FTMO puede denegar la cuenta si muchos usan el mismo EA. No compartas ni vendas este.

El riesgo por operación es **1%** del balance inicial (en 100.000, unos 1.000). En la primera versión era 0,5%. No uses el bot en varios índices a la vez: se mueven juntos y el riesgo se suma.

**Cuidado:** si salta un freno, el bot cierra **todas** las posiciones de la cuenta, también las manuales. Se cambia con `InpCerrarTodo`.

## Resultados

El código real del bot sobre futuros (Yahoo Finance), con velas de 1 hora, spread y deslizamiento. R = lo arriesgado en cada operación.

| Media por operación | Nasdaq | S&P 500 | Dow | Russell | Oro | Todos |
|---|---|---|---|---|---|---|
| **Rotura**, 20 ene 2025 a 24 dic 2026 | **+0,14R** (192) | +0,02R (204) | −0,07R (221) | −0,05R (218) | +0,05R (193) | +0,02R |
| **Rebote**, sep 2024 a dic 2026 | −0,04R (182) | −0,11R (153) | −0,22R (149) | −0,23R (137) | −0,09R (189) | −0,13R |

**Rotura en el Nasdaq, por tramos:** +0,16R en 2025 (91 operaciones), +0,12R en 2026 (101) y +0,28R desde el horario 23/5 del Nasdaq (6 dic 2026), pero ahí solo hay 5 operaciones. Peor racha: −7,3R. Diciembre de 2026: +1,3R.

**Por qué no hay que fiarse del todo:**

- La elegí entre unas 35 variantes mirando 2025 y la comprobé después en 2026. Aguantó, pero con tantas variantes alguna sale bien por suerte.
- Solo funciona en el Nasdaq. Una ventaja sólida debería notarse también en el S&P 500.
- De agosto de 2024 a enero de 2025 quedó en cero (+0,01R).

### ¿Cuánto tarda en aprobar y en pagar?

El bot en una 1-Step de 100.000, empezando el primer día de cada mes (24 inicios desde el 20 de enero de 2025):

| Riesgo | Aprueban | Se quedan sin margen | Aún en curso | Días hasta aprobar |
|---|---|---|---|---|
| **1%** (por defecto) | 16 | 0 | 8 | de 68 a 510; la mitad, más de 280 |
| 1,5% | 15 | 3 | 6 | de 33 a 339; la mitad, más de 144 |

Tras aprobar faltan la revisión y 14 días más para pedir el pago.

Probabilidad de cobrar al menos un 1%, mezclando al azar las semanas del Nasdaq (riesgo 1%):

| Plazo | 1-Step | 2-Step | Instant | 1-Step si la ventaja fuera suerte |
|---|---|---|---|---|
| 2 meses | 0% | 0% | 12% | 0% |
| 6 meses | 8% | 6% | 33% | 1% |
| 12 meses | 38% | 34% | 56% | 4% |

La **Instant** es la única con opciones en dos meses, pero cuesta 2.999 €: descontada la cuota, en ese plazo se pierde de media un 2,5% de la cuenta.

### Corrección

La primera guía decía que el rebote perdía 0,09R por operación. El simulador cerraba las posiciones de las 22:45 a un precio demasiado bueno dentro de la vela de 1 hora. Corregido, pierde **0,13R**. Las cifras de arriba ya lo tienen en cuenta.

Prueba tú mismo con los datos de tu bróker: **Ver → Probador de estrategias**, modelado "Cada tick basado en ticks reales". El filtro de noticias no funciona en el probador.

## Pruebas

En MetaTrader 5 real (build 6416), sin cuenta conectada:

- Los dos archivos compilan con 0 errores y 0 avisos.
- El indicador dibuja la banda, los niveles, el panel y las flechas. Sus 22 señales de rotura sobre datos del Nasdaq son idénticas a las del emulador.
- El bot carga en el gráfico y muestra su panel.
- **Sin probar**: órdenes reales y el Probador de estrategias, porque ambos exigen una cuenta. Hazlo en demo antes que nada.

`tests/probar.sh` compila los `.mq5` reales con un emulador de MQL5 y comprueba frenos, objetivo, noticias, festivos, cambios de hora, reinicios, tamaño, que el indicador no repinta y que sus flechas coinciden con las señales del bot. El motor de niveles se edita en `tests/motor.inc` y se copia a los dos archivos con `tests/montar.py`. En un backtest con velas de 1 hora usa `InpMinutoCierre=59`, para que la salida sea al cierre de la vela.
