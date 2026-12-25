# Tres Niveles: bot e indicador para MetaTrader 5

| Archivo | Qué hace |
|---|---|
| `TresNiveles_Indicador.mq5` | Dibuja la banda de ruido, L1/L2/L3 y las flechas de señal. No opera. |
| `TresNiveles_Bot.mq5` | Opera esas mismas señales con control de riesgo de prop firm. |

**Léelo antes de pagar nada:** cobrar en dos meses es posible, pero raro. En la mejor opción (E8 Pro), el bot habría cobrado en 60 días en 2 de los 23 inicios probados; lo normal son unos 6 meses. La ventaja medida es pequeña y podría ser suerte (ver [Resultados](#resultados)). Úsalo primero en demo.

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

**La hora del servidor importa.** `InpHoraNY` es la hora de la vela H1 en que abre Nueva York: 16 en FTMO y, por lo que publican, también en E8 y The5ers. Si en tu bróker es otra, el panel dirá `HORA MAL` con el número correcto y el bot no operará hasta que lo cambies.

Para que funcione sin tu ordenador encendido hace falta un VPS. MT5 para móvil no ejecuta bots.

## Qué firma elegir

Solo entran firmas con MT5 que aceptan un bot como este. Reglas y precios leídos en sus webs el 25/12/2026; cambian a menudo.

| | **E8 Pro** (la más rápida) | **The5ers Winter Plan** (la más barata) | FTMO 1-Step |
|---|---|---|---|
| Precio de 100.000 | 488 $ (unos 317 $ con la oferta del 35%) | 139 $ | 499 € |
| Precio de una cuenta menor | 25.000 por 148 $ (unos 96 $ con oferta) | 50.000 por 89 $ | |
| Examen | 8% | 10% y luego 5% | 10% |
| Pérdida diaria | 2,5% | 3% | 3% |
| Pérdida total | 8% fija | 10% fija | 10%, sube con el balance |
| Primer cobro | cualquier día, desde +1% | a los 14 días, desde +0,5% | a los 14 días |
| Mejor día | solo cuenta hasta el 2% | menos del 50% del beneficio | hasta el 50% |
| Cuánto se cobra | la mitad del beneficio, y de eso el 80% | hasta 1.000 $ al 80% la primera vez | el 90% |
| Cuenta en el bot | `E8_PRO`, luego `E8_PRO_FONDEADA` | `THE5ERS_FASE1`, `FASE2`, `PRO` | `FTMO_1STEP` y su fondeada |
| Riesgo por operación | 1,5% | 1% | 1% |

Fuentes: [E8 Pro](https://help.e8markets.com/en/articles/15274219-e8-pro), [cobros de E8 Pro](https://help.e8markets.com/en/articles/13653464-payout-request-from-e8-pro), [bots en E8](https://help.e8markets.com/en/articles/5515409-can-i-use-indicators-or-expert-advisors-when-trading-the-e8-account), [The5ers Winter Plan](https://the5ers.com/winter-plan/), [prácticas prohibidas de The5ers](https://the5ers.com/faqs/prohibited-trading-practices/).

**Antes de comprar:**

- **No compartas el bot.** E8 puede cerrar tu cuenta si ve a varios usuarios con el mismo, y The5ers prohíbe los que usan otros traders.
- The5ers exige tener el código fuente del bot. Lo tienes: es el `.mq5`. Aun así, escribe antes al soporte de la firma, explica qué hace y guarda la respuesta.
- **Si vives en EE. UU.**, E8 no ofrece MT5 allí. En The5ers y FTMO, confírmalo antes.
- E8 paga solo por Rise o WorkMarket: comprueba que operan en tu país.
- **En E8, al cobrar por primera vez, el límite de pérdida sube al balance inicial.** Si cobras con +1%, te queda un 0,5% de margen y la cuenta casi se acaba ahí (en 100.000, unos 400 $). Si esperas a +4%, cobras unos 1.600 $ y queda un 2%.
- El cobro mínimo de E8 es de 100 $: en una cuenta de 25.000 basta con +1%; en una de 5.000 hace falta +5%.

**Descartadas:** [Goat Funded Trader](https://help.goatfundedtrader.com/trading-rules.html), [Blueberry Funded](https://help.blueberryfunded.com/en/articles/9550892-do-you-allow-bots-and-ea-expert-advisor-trading) y [FundingPips](https://help.fundingpips.com/en/articles/8536000-what-are-the-forbidden-strategies) solo aceptan bots que hayas programado tú. BrightFunded los acepta, pero su examen es más largo que el de E8. [FundedNext](https://help.fundednext.com/en/articles/8020763-is-ea-allowed-in-fundednext) cobra aparte por usarlos y no los deja en cuentas de 50.000 o más.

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
- **Otra firma**: usa **Personalizada** y copia los valores de su web.
- FTMO puede denegar la cuenta si muchos usan el mismo EA.

Con `InpRiesgo` en 0, el bot usa el riesgo recomendado para cada cuenta: 1,5% en E8 Pro y 1% en las demás. No lo uses en varios índices a la vez: se mueven juntos y el riesgo se suma.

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
- **Tres días hacen más de la mitad de la ganancia**: el 10 de octubre de 2025, el 9 de abril de 2025 y el 5 de junio de 2026. Sin ellos, la media baja de +0,14R a +0,06R.
- Solo funciona en el Nasdaq. Una ventaja sólida debería notarse también en el S&P 500.
- De agosto de 2024 a enero de 2025 quedó en cero (+0,01R).

### ¿Cuánto tarda en pagar?

El bot real en cada cuenta, empezando el 20 de enero de 2025 y el día 1 de cada mes hasta noviembre de 2026 (23 inicios):

| Cuenta y riesgo | Llegan a cobrar | Se quedan sin margen | Aún en curso | Días hasta poder cobrar |
|---|---|---|---|---|
| **E8 Pro, 1,5%** | 18 | 1 | 4 | de 53 a 386; la mitad, más de 186 |
| E8 Pro, 2% | 14 | 5 | 4 | de 41 a 288; la mitad, más de 69 |
| **The5ers, 1%** | 8 | 0 | 15 | de 304 a 571 |
| The5ers, 1,5% | 7 | 5 | 11 | de 115 a 343 |
| FTMO 1-Step, 1% | 10 | 0 | 13 | de 115 a 571 |

Los inicios se solapan, así que no son 23 pruebas independientes. Por eso también mezclé al azar las semanas del Nasdaq 8.000 veces:

| Probabilidad de cobrar | E8 Pro 1,5% | E8 Pro 2% | The5ers 1% | FTMO 1-Step 1% |
|---|---|---|---|---|
| 2 meses | 8% | 14% | 0% | 0% |
| 4 meses | 29% | 41% | 1% | 2% |
| 6 meses | 49% | 59% | 6% | 9% |
| 12 meses | 73% | 73% | 37% | 39% |
| **12 meses, si la ventaja fuera suerte** | 23% | 31% | 6% | 4% |
| Pierde la cuenta sin cobrar nada (12 meses) | 19% | 24% | 6% | 14% |

No incluye los cierres por noticias ni las comisiones propias de cada firma, que no he podido comprobar.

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
