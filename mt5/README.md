# Tres Niveles: bot e indicador para MetaTrader 5

| Archivo | Qué hace |
|---|---|
| `TresNiveles_Indicador.mq5` | Dibuja la banda de ruido, L1/L2/L3 y las flechas de señal. No opera. |
| `TresNiveles_Bot.mq5` | Opera esas mismas señales con control de riesgo de prop firm. |
| `Noche_Indicador.mq5` | Para operar a mano una sola estrategia: dice si esta noche se compra el Nasdaq, con qué stop y qué tamaño. [Guía](a-mano.md). |
| `Apertura_TradingView.pine` | **Para operar a mano la apertura de Nueva York en el S&P 500, desde el móvil:** dice en TradingView si se compra, se vende o no se opera, y si la ruptura parece un Judas swing. [Guía](mi-estrategia.md). |
| `Apertura_Indicador.mq5` | Lo mismo para MetaTrader en el Mac, con lotes, diario y práctica con días pasados. [Guía](mi-estrategia.md#el-indicador-para-el-mac-opcional). |
| `BOS_FVG_TradingView.pine` | La estrategia del vídeo de @tz.options en el Nasdaq: rotura de estructura, vuelta al hueco y recogida por partes. Queda en cero desde 2015: solo demo. [Guía](bos-fvg.md). |
| `Oro_Indicador.mq5` | Para operar a mano swing en oro: ruptura del máximo de 20 velas de 4 horas, a favor de la tendencia. Lo que mejor ha ido desde enero de 2025. [Guía](oro.md). |
| `Judas_Indicador.mq5` | Para operar a mano el Nasdaq dentro del día: Judas Swing y Power of Three juntos, con una sola decisión a las 6:00 centrales. Prueba débil, solo demo. [Guía](nasdaq.md). |
| `ICT_Indicador.mq5` | Para operar a mano swing con lectura ICT en oro y Bitcoin: sesgo, ruptura y FVG en velas de 4 horas. [Guía](ict.md). |

**Hay dos cosas separadas.** El bot opera solo, en su cuenta. Lo que operas tú a mano, en la apertura de Nueva York, está en [Tu estrategia](mi-estrategia.md).

**Para ir de una cuenta a varias:** [plan para crecer](crecer.md), con lo que cuesta, lo que deja y lo que tarda.

**Léelo antes de pagar nada:** con la mejor combinación que he encontrado, la probabilidad de cobrar en 60 días está **entre el 35% y el 52%** con una cuenta, más o menos 1 de cada 2. No es seguro: entre 4 y 6 de cada 10 cuentas se pierden sin cobrar. Con varias cuentas sube, pero pagando más ([tabla](#cómo-subir-la-probabilidad-pagando-más-cuentas)). Pruébalo primero en demo.

![El indicador en MetaTrader 5](indicador.png)

## Los sistemas

El bot va en **dos gráficos**, Nasdaq y oro, y detecta en cuál está. Todas las operaciones llevan stop.

**Rotura (solo Nasdaq, dentro del día).** A favor del precio cuando sale de lo normal:

- Mide cuánto se ha alejado el precio de la apertura de Nueva York, de media, a cada hora en los últimos 14 días. Eso forma una **banda de ruido**.
- Si una hora cierra **por encima** de la banda, compra; si cierra **por debajo**, vende. Decide a las 18:00, 19:00, 20:00 y 21:00 del servidor.
- **Una operación al día** como mucho. Stop a la distancia recorrida desde la apertura (entre 0,35 y 1 sigma). Sin objetivo: sale a las 22:45.
- No opera en festivos ni medias sesiones de EE. UU.

**Noche (Nasdaq y oro, nuevo en la 4.00).** Solo compra. Entra al reabrir el mercado, hacia la 01:05 del servidor (01:15 en el oro), y sale a las 16:25, cinco minutos antes de que abra Nueva York:

| | Compra si la última sesión de Nueva York… | Stop |
|---|---|---|
| Nasdaq | fue **débil**: cerró en el 30% más bajo de su recorrido, o el RSI de 2 días está por debajo de 30 | 1 desviación diaria |
| Oro | viene **fuerte**: subió más de 1,5 desviaciones en 5 días, o está a menos del 1% de su máximo de 55 días | 1,25 desviaciones diarias |

- Hay señal unas 95 noches al año en cada uno. No paga financiación nocturna ni deja nada abierto el fin de semana.
- Si coinciden las dos señales, el Nasdaq va primero. En el examen el oro no entra esa noche, porque no cabe en el límite diario.
- Está abierta a las 15:30, cuando salen muchas noticias de EE. UU. E8 lo permite. En la cuenta fondeada de FTMO y en The5ers sale antes de cada noticia.
- Se apaga con `InpNoche`.

**Diario (Nasdaq y oro, dura varios días). Ahora viene apagado**: junto a las noches baja la probabilidad de cobrar, porque ocupa el riesgo del día. Se enciende con `InpDiario`, solo en E8. Compra el Nasdaq tras una caída corta (RSI de 2 días por debajo de 10) hasta que cierra sobre la media de 5 días; el oro, en máximo de 55 días hasta un mínimo de 20; y los dos, en el cambio de mes.

**Rebote (la primera versión).** En contra del precio en L1, L2 y L3. **Pierde** en las pruebas; queda por si quieres seguir estudiando los niveles de las capturas.

- **L3** = apertura del día. **L1** y **L2** = apertura ± 1 sigma. Cada nivel es una zona de ± 0,04 sigmas.
- Entra cuando una vela toca la zona y cierra fuera, a favor del sesgo de D1 y H1. Objetivo: el siguiente nivel.

Ningún sistema usa martingala ni grid. El rebote se elige con `InpEstrategia`.

## Instalación

1. En MT5: **Archivo → Abrir carpeta de datos → MQL5**.
2. Copia el bot en `Experts` y el indicador en `Indicators`.
3. Abre cada archivo con doble clic (MetaEditor) y pulsa **F7** para compilar.
4. En MT5, abre **dos gráficos en M5**: el Nasdaq (`US100`, `NAS100` o parecido) y el oro (`XAUUSD`).
5. Arrastra el bot a los dos. El indicador es opcional y solo va en el Nasdaq.
6. En los dos: el mismo **tipo de cuenta**. Activa **Algo Trading**.
7. El panel debe decir `activo` y `Noche: decide cada día a las 01:05` (01:15 en el oro). Necesita unos 70 días de historial H1; MT5 los descarga solo.

**Si tenías la versión anterior**, quita el bot y el indicador del gráfico y vuelve a ponerlos; si no, seguirán los ajustes viejos. Si tienes abierta una operación `3N Diario`, ciérrala tú o deja `InpDiario` encendido hasta que se cierre: apagado, el bot no la gestiona.

**La hora del servidor importa.** `InpHoraNY` es la hora de la vela H1 en que abre Nueva York: 16 en FTMO y, por lo que publican, también en E8 y The5ers. Si en tu bróker es otra, el panel dirá `HORA MAL` con el número correcto y el bot no operará hasta que lo cambies.

**En un Mac también funciona:** instala el [MetaTrader 5 oficial para macOS](https://www.metatrader5.com/en/terminal/help/start_advanced/install_mac) y sigue los mismos pasos. Deja el Mac enchufado y con la tapa abierta. Para que funcione sin tu ordenador encendido hace falta un VPS. MT5 para móvil no ejecuta bots.

## Si vives en EE. UU.

**Sí puedes usar este bot.** MetaTrader 5 es legal allí; lo que pasa es que muchas firmas no lo dan a residentes. [FTMO con OANDA](https://ftmo.oanda.com/) sí. Leído en su web el 25/12/2026:

- **Plataforma y bots:** [MetaTrader 5](https://ftmo.oanda.com/trading-platforms/), con [EAs permitidos](https://ftmo.oanda.com/faq/which-simulated-instruments-can-i-trade-and-what-strategies-am-i-allowed-to-use/). También deja [usar VPS](https://ftmo.oanda.com/faq/can-i-travel-or-use-vpn-vps/), así que el bot puede correr sin tu ordenador encendido.
- **[Prueba gratis](https://ftmo.oanda.com/ftmo-free-trial/):** 14 días, con las mismas reglas y la mitad del objetivo (5%). Se puede repetir las veces que quieras. No paga dinero, pero es la mejor forma de ver si el bot opera bien allí.
- **Precio:** la cuenta más barata es la [1-Step de 10.000, 89 $](https://ftmo.oanda.com/comparison-table/), y no se devuelve. La 2-Step cuesta 99 $ y se devuelve al cobrar.
- **Para cobrar** hace falta ser [residente legal](https://ftmo.oanda.com/faq/who-can-join-ftmo-us/), tener número fiscal (como el SSN) y una cuenta en un banco normal: no aceptan Chime ni Wise. El [primer cobro](https://ftmo.oanda.com/faq/how-do-i-withdraw-my-reward/) se pide desde el día 14, y te quedas el 90%.
- **En el bot:** «FTMO 1-Step» y, al aprobar, «FTMO 1-Step - Fondeada». Los símbolos llevan `.sim` al final; el bot los reconoce. La hora del servidor es la misma que en FTMO.

| FTMO 1-Step de 10.000 (89 $) | Cobra en 60 días | En 90 días | En 6 meses | En 12 meses | Sin ninguna ventaja (60 días / 12 meses) |
|---|---|---|---|---|---|
| **`InpRiesgo` en 0** (1% por operación) | 1% a 2% | 3% a 8% | 16% a 36% | **30% a 58%** | 0% / 10% |
| `InpRiesgo` en 2 en el examen y 1,5 después | 2% a 6% | 7% a 17% | 19% a 39% | 21% a 43% | 1% / 7% |

**Corregido el 26/12/2026.** Antes ponía aquí de 14% a 25% en 60 días, y estaba mal: no contaba la regla del mejor día, que obliga a que ningún día pase de la mitad de la ganancia. Con ella, arriesgar más ya no compensa: **deja `InpRiesgo` en 0**. El número bajo supone la mitad de la ventaja medida; el alto, toda. No incluye el cierre antes de noticias. Sale de [`pruebas/cuentas.py`](pruebas/cuentas.py).

**Orden que seguiría con 18 $:** la prueba gratis de FTMO con el bot, y a la vez el reto de 10 $ de Topstep a mano (justo debajo). Si cobras esos 100 $, pagan la FTMO de 89 $.

### Dónde puede entrar un bot viviendo en EE. UU.

Leído el 26/12/2026. En todas hace falta un ordenador encendido: el móvil no ejecuta bots.

| Firma | Plataforma | Coste | Cobra en 60 días | Qué falta |
|---|---|---|---|---|
| **Topstep Starter** con su [API](https://help.topstep.com/en/articles/11187768-topstepx-api-access) | TopstepX | 10 $ + 14,50 $ al mes | 42% a 51%, igual que a mano | Hacer el bot. Confirmar que la API vale para los retos |
| **[Atlas Access](https://www.atlasfunded.com/access), 5.000** | TradeLocker | 5 $ + 52 $ solo si apruebas | 37% a 48% | Nada: [bot hecho para Mac](../atlas/README.md). Hay quejas de cobros rechazados |
| [E8 Pro de 6%](https://help.e8markets.com/en/articles/10751503-how-do-you-log-in-to-your-tradelocker-account), 5.000 | TradeLocker | 28 $ (18 $ con la oferta del 25/12) | 12% a 24% | Hacer el bot |
| **FTMO con OANDA** | MT5 | prueba gratis; 89 $ la de verdad | 1% a 6% (30% a 58% en 12 meses) | Nada: el bot sirve tal cual |

- **Topstep** permite bots propios, pero tienen que correr en tu ordenador: prohíbe VPS, VPN y servidores. Es un programa nuevo en Python con la [regla guardada](../topstep/ESTRATEGIA.md), no este EA.
- **Atlas** permite [EAs en todas las fases](https://www.atlasfunded.com/trading-rules). A residentes de EE. UU. no les da MT5. Prueba: +3% sin perder un 10% desde el máximo ni un 5% en un día. Después: 6% y 3%, tres días de +0,5%, ningún día con más del 20% de la ganancia, mínimo 100 $ y primer cobro a los 28 días. La probabilidad baja es sin ninguna ventaja; la alta, con las señales de este bot sobre velas reales.
- **ThinkCapital:** las fuentes se contradicen sobre si da MT5 en EE. UU. **ForRealFunding** da MT5 y dice admitir todos los países (9,99 $ y 68 $ al aprobar), pero sigue siendo dudosa por lo que se explica abajo.

**Las que no sirven con este bot:** ni [E8](https://help.e8markets.com/en/articles/9799834-available-trading-platforms) ni [BrightFunded](https://help.brightfunded.com/en/articles/10855521-what-trading-platform-does-brightfunded-offer) dan MT5 a residentes. BrightFunded gratis se puede llevar a mano en DXtrade, que no admite programas: pon el bot en una demo de MT5 de 1.000 $, activa los avisos en **Herramientas → Opciones → Notificaciones** y copia cada operación. E8 permite [conectar por API](https://help.e8markets.com/en/articles/10751503-how-do-you-log-in-to-your-tradelocker-account) en TradeLocker y Match-Trader, pero este bot no está hecho para esas plataformas.

**Otras de futuros que he mirado para EE. UU.** (de sus webs solo he podido leer extractos, a través del buscador):

- [Apex](https://support.apextraderfunding.com/hc/en-us/articles/40463668243099-Prohibited-Activities): la oferta ronda los 22 $, pero prohíbe los programas automáticos en todas sus cuentas y al aprobar cobra [desde 130 $](https://support.apextraderfunding.com/hc/en-us/articles/31519770974235-How-to-Activate-a-PA) en las cuentas normales.
- [Bulenox](https://bulenox.com/accounts-pricing): desde 145 $. [Acepta bots](https://bulenox.com/faq) hechos por ti, con 100 $ más al mes si se conectan por una API de terceros.
- [Lucid](https://lucidtrading.com/general-faq/): no deja abiertas las operaciones de noche en las cuentas simuladas, y esta señal es de noche.
- Atmos Funded (MT5, desde unos 5 $): la mayoría de las reseñas dicen que excluye a residentes de EE. UU.

**Dudosa: ForRealFunding** (más abajo). Solo usa MT5, acepta bots y dice admitir todos los países, por 10 $ ahora y 68 $ al aprobar. Es la única con MT5 que cabe en 18 $ de entrada, pero es nueva, y otras firmas no pueden dar MT5 en EE. UU. Pide a su soporte que confirme por escrito que dan MT5 a residentes de EE. UU. antes de pagar.

## El otro bot: FPT, 1:1 y riesgo alto

[`FPT_Bot.mq5`](FPT_Bot.mq5) opera la *Fair Price Theory* de JJ Simon en el Nasdaq, en un gráfico de 1 minuto. Se instala igual que el otro.

**Reglas** (de [FX Replay](https://fxreplay.com/strategies/jj-simons-fair-value-theory-nq-strategy) y [ChartFanatics](https://www.chartfanatics.com/strategies/fair-pricing-theory-strategy)):

- El precio justo es la apertura de las 9:30 y la de las 14:00 de Nueva York.
- **Empuje:** del minuto 3 al 15, a favor si el precio se aleja.
- **Vuelta:** después, y hasta las 11:00 o las 15:00, de regreso al precio justo.
- Entra cuando una vela de 1 minuto cierra fuera de las 5 anteriores con una mecha en contra del 20% o menos.
- Stop de 16,5, 25 o 50 puntos según la volatilidad. El original busca 1,5 veces el stop; aquí es 1:1 (`InpRR`).

**De fábrica hace solo el empuje**, unas 2 o 3 operaciones al día, porque la vuelta salió peor en mis pruebas. Con `InpModo` se pone completa. Arriesga un 2,2% por operación, para con dos pérdidas al día, al +10% y antes del 5% diario y del 10% total.

**Resultado, 20 sesiones del 27/11 al 24/12/2026, con 2 puntos de coste:**

| | Operaciones | Gana | Media por operación |
|---|---|---|---|
| Empuje 1:1 | 47 | 55% | +0,05 veces el riesgo (entre −0,17 y +0,25) |
| Empuje 1:1,5 | 43 | 47% | +0,11 (entre −0,18 y +0,44) |
| Vuelta 1:1 | 93 | 51% | −0,04 |
| Completa 1:1 | 138 | 51% | −0,02 |
| A cara o cruz 1:1 | 2.760 | 51% | −0,04 |

**No está demostrado que gane.** Un mes es muy poco y el margen incluye perder. Con velas de una hora desde enero de 2025 (408 días), ir a favor o volver al precio justo a 1:1 queda cerca de cero. Fuera de aquí, [un año de prueba automática](https://youtubesummary.com/summary/Esv74mEfTFY) dio un factor de beneficio de 1,2 sin ajustar y 1,7 después de ajustar los valores a ese mismo año.

Úsalo primero en la prueba gratis de FTMO o en una demo. Con 40 o 50 operaciones más se verá si aguanta. No es para Atlas: allí no hay MT5 para EE. UU. y descuenta la ganancia de lo que dure menos de 3 minutos.

`pruebas/fpt.py` ejecuta el bot real sobre esas velas y lo compara con un cálculo aparte: mismas operaciones, una a una.

## Si ahora no tienes dinero

**No pagues un examen con dinero que necesites.** Lo más probable en cualquiera de estas cuentas es no cobrar en 60 días. Por este orden:

1. **[Starter Challenge de Topstep](https://help.topstep.com/en/articles/18482122-starter-challenge), 10 $.** Es la mejor opción barata que he encontrado, vivas o no en EE. UU. Se lleva a mano, sin MT5: está explicada justo debajo.
2. **[Examen gratis de 1.000 $ de BrightFunded](https://help.brightfunded.com/en/articles/15943346-how-to-claim-your-free-1k-challenge-f1kc), 0 €.** No pide tarjeta; pide verificar correo y teléfono y rellenar una encuesta. Uno por persona, y reparten un número limitado al día. Como no hay nada que perder, el bot va aquí en modo rápido.
3. **E8 Pro de 6%, cuenta de 5.000**, unos 28 $ (18 $ con la oferta), solo si puedes perderlos.

| Cuenta | Precio | Cobra en 60 días | En 90 días | En 12 meses | Sin ninguna ventaja (60 días / 12 meses) | Primer cobro |
|---|---|---|---|---|---|---|
| **Topstep Starter** | **10 $** | 47% a 51% | 47% a 51% | igual (se cierra al cobrar) | 42% / 42% | 100 $ fijos |
| BrightFunded gratis, 1.000, modo rápido | **0 €** | 6% a 12% | 13% a 29% | 16% a 38% | 4% / 11% | unos 20 $ |
| BrightFunded gratis, 1.000, modo lento | **0 €** | 3% a 5% | 8% a 20% | 18% a 48% | 2% / 11% | unos 20 $ |
| E8 Pro de 6%, 5.000 | **28 $ (18 $)** | 12% a 24% | 20% a 39% | 31% a 59% | 6% / 17% | unos 100 $ |
| E8 Pro de 6%, 10.000 | 58 $ (38 $) | 25% a 41% | 32% a 53% | 37% a 60% | 17% / 24% | unos 100 $ |
| E8 Pro de 6%, 25.000 | 138 $ (90 $) | 35% a 52% | 40% a 60% | 43% a 65% | 25% / 30% | unos 110 $ |
| BrightFunded 1-Step, 5.000 | 49 € (32 €) | 7% a 14% | 12% a 27% | 19% a 44% | | unos 40 $ |

En Topstep, el número bajo supone la mitad de la ventaja de las noches desde 2001. En las demás, el número bajo supone que la rotura no tiene ventaja; el alto, que rinde como en 2025-2026. En esas, los dos dan por buena la ventaja de las noches. Los precios de E8 con 6% los he calculado con los datos de su tienda; entre paréntesis, con la oferta del 25/12/2026. Confírmalos antes de pagar.

**Por qué las pequeñas tardan más en E8:** su cobro mínimo es de 100 $. En una cuenta de 25.000 basta con ganar un 1,1%; en una de 10.000 hace falta un 2,6%, y en una de 5.000, un 5,1%. A cambio, el precio por intento es cinco veces menor. Con precios reales y los contratos de E8, empezando cada lunes desde el 20/1/2025, cobró en 60 días 60 de 92 veces la de 25.000, 43 la de 10.000 y 22 la de 5.000 (62 si se la deja seguir). No cruzó ningún límite.

### El reto de 10 $ de Topstep

Reglas fijas y pruebas: [estrategia guardada](../topstep/ESTRATEGIA.md).

Hay que ganar 100 $ antes de perder 100 $, dos veces seguidas. La primera ronda trae **dos reinicios gratis**; la segunda, ninguno. Si pasas las dos, cobras 100 $ y la cuenta se cierra. Reglas leídas en [su ayuda](https://help.topstep.com/en/articles/18466040-topstep-challenges) el 25/12/2026.

**Por qué gana a las demás:** esos reinicios. Incluso a cara o cruz, pasar la primera ronda en tres intentos y la segunda en uno sale un 44% de las veces; con comisiones, un 42%. Con 10 $ de precio y 100 $ de premio, es la única de pago de la tabla cuyo primer cobro compensa el precio aunque las señales no valieran nada.

**La operación:** si IWM (el fondo del Russell 2000) cierra en el 30% más bajo de su rango del día, comprar 1 micro del Russell (M2K) a las 18:05 de Nueva York y cerrar a las 9:25 si no ha llegado antes a +100 $ o a −100 $. Si IWM no da señal, se mira DIA (el fondo del Dow) igual, y se compra 1 micro del Dow (MYM). Hay unas 8 señales al mes. La [calculadora](../topstep/index.html) dice si toca y qué ganancia y pérdida poner.

- **¿Por qué el Russell?** Un micro del Nasdaq se mueve unos 600 $ en un día normal, y los 100 $ se van en minutos. El del Russell se mueve unos 150 $.
- **¿Se sostiene la señal?** Desde 2001, la noche que sigue a un día débil sube más que las demás en los cuatro índices que he mirado (Nasdaq, S&P 500, Dow y Russell). Desde 2020 la ventaja es menos clara en el Dow, el S&P 500 y el Russell.
- **¿Por qué mirar también el Dow?** Se cobra antes: en 30 días pasa de un 38% a un 46% si la señal rinde como desde 2001, y de un 30% a un 38% si no vale nada. En 60 días apenas cambia.
- **Fechas reales:** empezando cada lunes desde el 20/1/2025 (92 inicios), cobra 49 veces en 60 días, con 16 días de mediana; solo con el Russell, 45. Empezando cada día 1 de mes, 14 de 21; antes, 10. Los inicios se solapan, así que valen por muchos menos casos independientes. Con otras variantes salieron entre 26 y 52 de 92: toma ese margen como el error real.
- **Lo que probé y no mejora:** comprar solo cuando el índice está por encima de su media de 200 días, solo con el VIX alto o solo tras dos días de bajada. Las noches son algo mejores sobre la media, pero hay menos y se cobra más tarde. Ese filtro de la media tampoco mejora al bot de MT5, así que no lo he cambiado.

**Cómo subir la probabilidad: dos intentos por 15 $.**

1. **El Starter, a mitad de precio.** Hasta el 31/12/2026 a las 23:59 de Chicago, con el código de alguien que ya use Topstep, la primera compra [baja un 50%](https://www.topstep.com/blog/friendsgiving-topstep-discount) (el resto del año, un 15%). El Starter [acepta cualquier código](https://help.topstep.com/en/articles/18482122-starter-challenge): se quedaría en 5 $. Comprueba el total antes de pagar. Merece la pena comprarlo antes de esa fecha aunque ese día no haya señal: aguanta 30 días sin operar.
2. **Si lo fallas, el Launchpad, 10 $.** Es [igual que el Starter](https://help.topstep.com/en/articles/18466040-topstep-challenges), pero sin reinicios gratis (uno cuesta 10 $). Solo se compra con un enlace que mandan por correo.

| Cobrar 100 $ al menos una vez | En 60 días | Lunes desde el 20/1/2025 | Días 1 de mes |
|---|---|---|---|
| Solo el Starter | 42% a 51% | 49 de 92 | 14 de 21 |
| Con Launchpad, si lo dan solo al fallar la primera ronda | 45% a 53% | 52 de 92 | 15 de 21 |
| **Con Launchpad, si lo dan tras cualquier fallo** | **55% a 65%** | **63 de 92** | **17 de 21** |
| Lo mismo, pagando su reinicio (25 $ en total) | 62% a 72% | 67 de 92 | 17 de 21 |

**No sé cuál de las dos filas del Launchpad es la buena.** La [ayuda](https://help.topstep.com/en/articles/18466040-topstep-challenges) lo limita a quien nunca ha aprobado «un Trading Combine o un Challenge»; [otra página suya](https://help.topstep.com/en/articles/15520357-topstep-labs) habla solo del Trading Combine. Pregunta a su soporte si pasar la primera ronda del Starter ya cuenta como aprobar. La simulación supone que el enlace llega a los pocos días.

**Si no te convence**, Topstep [devuelve la primera compra](https://help.topstep.com/en/articles/8284117-topstep-refund-policies) durante 14 días, siempre que no hayas pasado la primera ronda.

**También probé, sin mejora:** reservar para la segunda ronda solo las noches más fuertes. Con ningún filtro sube más de un punto en 60 días. Con un solo reto, el techo está en torno al 51%.

**Reglas que hay que respetar:**

- Solo 1 micro, y solo para quien nunca ha pagado a Topstep. Cada ronda dura 90 días como mucho, y la cuenta se cierra tras 30 días sin operar.
- Los días de IPC, IPP y empleo, el límite del M2K y del MYM baja a 0 entre las 8:25 y las 8:35 de Nueva York: cierra a las 8:15.
- Todo cerrado antes de las 16:10 de Nueva York. No uses VPN: está prohibida.
- **Cobra con Aeropay** si vives en EE. UU.: Topstep no pone comisión. La transferencia ACH cuesta 30 $, casi un tercio del premio. Fuera de EE. UU. solo hay transferencia internacional, también con 30 $.
- Mira si [tu país está admitido](https://help.topstep.com/en/articles/8284116-am-i-eligible-to-trade-with-topstep) antes de pagar.

**¿Y con un bot?** Topstep los admite por su API, pero cuesta 14,50 $ al mes y tiene que correr en tu ordenador. Para dos a cinco compras en total no compensa.

**Los retos mayores no compensan.** Con la misma señal, el de 500 $ (cuesta 49 $) se cobra entre un 5% y un 12% de las veces, y el de 1.500 $ (99 $), entre un 4% y un 11%, según los contratos y lo que rinda la señal: exigen ganar dos veces y media o tres lo que dejan perder. Para crecer tras el primer cobro, mejor la FTMO de 89 $ con el bot.

### La gratis de BrightFunded, en detalle

- Examen del 10%, con 5 días operados como mínimo. Pérdida diaria del 3% y total del 6%, que **sube con el beneficio abierto** hasta quedarse en el balance inicial.
- En el bot: «BrightFunded gratis de 1.000 - Examen» y, al aprobar, «Fondeada». En **modo rápido** (`InpAgresiva`, encendido de fábrica) arriesga alrededor de un 2,5% por operación en el examen y un 1% en la fondeada. Una pérdida completa termina el día.
- **Qué cambia el modo rápido:** cobrar en 60 días pasa de un 5% a un 12% y en 90 días, de un 20% a un 29%, si la rotura rinde como en 2025-2026. A cambio, cobrar en un año baja de un 48% a un 38%. Más allá de ahí no se puede: el límite diario es del 3%.
- También probé a acortar el stop de las noches a la mitad. Cobra un poco más en 60 días (16%), pero mucho menos en un año (29%).
- **El primer cobro llega 30 días después de tu primera operación fondeada**; luego, cada 14 días. Te quedas el 80%. El bot no se para solo a cobrar: apunta la fecha y pídelo tú.
- **Puede que no pueda operar.** Con 1.000 $ el oro no cabe, y el Nasdaq solo si un punto con 1 lote vale unos 5 $ o menos. BrightFunded no publica ese dato en una página que haya podido leer. Míralo en MT5: clic derecho en el símbolo → **Especificación → Tamaño del contrato**. Si no cabe, el panel dirá `CUENTA PEQUEÑA` y el bot no operará.
- [Acepta bots](https://help.brightfunded.com/en/articles/9241699-can-i-use-ea), pero su [lista de prácticas prohibidas](https://help.brightfunded.com/en/articles/9241704-which-strategies-are-prohibited-at-brightfunded) es ambigua con el software automático. Escribe antes al soporte y guarda la respuesta.
- En la fondeada descuentan lo ganado en operaciones abiertas o cerradas a menos de 5 minutos de una noticia importante. El bot no abre en esos minutos, pero un stop o un objetivo sí puede saltar ahí.

BrightFunded no da MT5 en EE. UU. ni en Emiratos.

### Otras firmas en las que casi todo se paga al aprobar

Reglas leídas en sus webs el 25/12/2026. El bot **todavía no** trae estas cuentas.

| | Pagas hoy | Pagas si apruebas | Cobra en 60 días | En 12 meses | Primer cobro | Pega principal |
|---|---|---|---|---|---|---|
| [PropFunding 4.000](https://docs.propfunding.com/start-here/quick-start-guide) | **0 $**, dos intentos | 20 $ | 8% | 35% | unos 80 $ | En el examen solo deja divisas: ni Nasdaq ni oro |
| [ForRealFunding 5.000](https://forrealfunding.com/pay-after-you-pass) | 10 $ | 68 $ | 31% a 47% | 56% a 81% | unos 170 $ | Firma nueva; opiniones enfrentadas |
| [Atmos Nova 10.000](https://help.atmosfunded.com/en/articles/13959447-nova-challenge) | 5 $ | 79 $ | 12% a 22% | 38% a 65% | unos 325 $ | Quejas de cobros denegados |

El simulador de esta tabla sale entre 1 y 4 puntos más optimista que el de arriba. Sin ninguna ventaja: ForRealFunding 21% y 39%; Atmos 7% y 24%. La cifra de PropFunding ya supone que no hay ventaja, porque no he encontrado ninguna estrategia de divisas que la tenga; sale de sus límites (10% fijo, dos intentos).

- **PropFunding** abrió hace unos meses. Según [sus estadísticas](https://propfunding.com/stats), de 8.527 cuentas gratis han aprobado 108 y ha pagado **398 $ en total**. No acepta residentes en EE. UU. No publica ninguna prohibición de los bots, pero sus condiciones los someten a su política: pregunta antes. El primer cobro es a los 14 días, desde un 2%.
- **ForRealFunding** acepta bots por escrito y dice admitir todos los países. El examen es de solo un 4%, con un 15% de pérdida máxima fija; la fondeada baja al 6% y al 3% diario, y el primer cobro llega a los 30 días. En la fondeada no se puede abrir ni cerrar a menos de 10 minutos de una noticia importante. En total son 78 $, más que la E8 de 5.000.
- **Atmos** acepta bots, pero en la fondeada no deja arriesgar más del 1% al día por símbolo, pide 7 días con al menos un 0,5% de ganancia, y hay usuarios que cuentan que les cerraron la cuenta por esa regla. Alrededor de un tercio de sus reseñas en Trustpilot son de una estrella.

**Descartada por lenta:** The5ers High Stakes de 2.500 cuesta 19 $, pero pide un 10% y luego un 5%: de 1% a 5% de probabilidad en 60 días.

## Qué firma elegir

Solo entran firmas con MT5 que aceptan un bot como este. Reglas y precios leídos en sus webs el 25/12/2026; cambian a menudo.

| | **E8 Pro de 6%** (la más rápida) | E8 Pro de 8% | The5ers Winter Plan (la más barata de 100.000) | FTMO 1-Step |
|---|---|---|---|---|
| Cuenta de 25.000 | unos 138 $ (90 $ con la oferta del 35%) | 148 $ (96 $) | | |
| Cuenta de 100.000 | unos 468 $ (304 $) | 488 $ (317 $) | 139 $ | 499 € |
| Examen | 6% | 8% | 10% y luego 5% | 10% |
| Pérdida diaria | 2,5% | 2,5% | 3% | 3% |
| Pérdida total | 6% fija | 8% fija | 10% fija | 10%, sube con el balance |
| Primer cobro | cualquier día, desde +1% | igual | a los 14 días, desde +0,5% | a los 14 días |
| Mejor día | en la fondeada, solo cuenta hasta el 2% | igual | menos del 50% del beneficio | hasta el 50% |
| Cuánto se cobra | la mitad del beneficio, y de eso el 80% | igual | hasta 1.000 $ al 80% la primera vez | el 90% |
| Cuenta en el bot | `E8_PRO_6`, luego `E8_PRO_6_FONDEADA` | `E8_PRO`, luego `E8_PRO_FONDEADA` | `THE5ERS_FASE1`, `FASE2`, `PRO` | `FTMO_1STEP` y su fondeada |
| Sistemas | rotura y noche | rotura y noche | rotura y noche (sin simular) | rotura y noche (sin simular) |
| Riesgo por operación | 2% en el examen (1,5% la noche del oro), 1,5% después | igual | 1% | 1% |

La de 6% se elige en la compra con **Customize account more → Drawdown 6%**. Los precios de esa opción los he calculado con los datos de su tienda; confírmalos antes de pagar.

Fuentes: [E8 Pro](https://help.e8markets.com/en/articles/15274219-e8-pro), [opción de 6%](https://help.e8markets.com/en/articles/8880316-what-is-the-custom-account), [cobros de E8 Pro](https://help.e8markets.com/en/articles/13653464-payout-request-from-e8-pro), [bots en E8](https://help.e8markets.com/en/articles/5515409-can-i-use-indicators-or-expert-advisors-when-trading-the-e8-account), [The5ers Winter Plan](https://the5ers.com/winter-plan/), [prácticas prohibidas de The5ers](https://the5ers.com/faqs/prohibited-trading-practices/).

**Antes de comprar:**

- **No compartas el bot.** E8 puede cerrar tu cuenta si ve a varios usuarios con el mismo, y The5ers prohíbe los que usan otros traders.
- The5ers exige tener el código fuente del bot. Lo tienes: es el `.mq5`. Aun así, escribe antes al soporte de la firma, explica qué hace y guarda la respuesta.
- **Si vives en EE. UU.**, E8 no ofrece MT5 allí. FTMO sí, en [ftmo.oanda.com](https://ftmo.oanda.com/). En The5ers, confírmalo antes: varias reseñas dicen que no.
- E8 paga solo por Rise o WorkMarket: comprueba que operan en tu país.
- **En E8, al cobrar por primera vez, el límite de pérdida sube al balance inicial.** Si cobras con +1%, te queda un 0,5% de margen y la cuenta casi se acaba ahí (en 100.000, unos 400 $). Si esperas a +4%, cobras unos 1.600 $ y queda un 2%.
- **Pregunta al soporte de E8 si el tope del 2% al día se aplica también en el examen.** Su [artículo de E8 Pro](https://help.e8markets.com/en/articles/15274219-e8-pro) lo pone solo en la cuenta fondeada y dice que el examen se puede aprobar en un día, pero el [artículo del tope](https://help.e8markets.com/en/articles/15319043-daily-profit-cap) no lo aclara. Si te dicen que sí, pon `InpTopeDia` en 2 durante el examen; baja algo (33% a 47% en 60 días).
- El cobro mínimo de E8 es de 100 $: en una cuenta de 25.000 basta con +1%; en una de 5.000 hace falta +5%. El bot ya lo tiene en cuenta al pararse.

### Cómo crecer después

1. **Demo** de 2 a 4 semanas, para ver que abre y cierra bien con ese bróker.
2. **Una** cuenta de 6%: de 25.000, o de 5.000 si es lo que puedes permitirte perder. Decide antes cuántas veces la recomprarías si la pierdes.
3. Al aprobar, cambia el tipo de cuenta a «E8 Pro de 6% - Fondeada» en los dos gráficos.
4. **El bot se para solo cuando ya puedes cobrar.** Al llegar a +1,1% cierra todo y avisa. Pide el cobro en la web de E8: hasta que lo descuenten, el bot no opera; después sigue solo y cuenta otro +1,1% desde ahí.
5. Para crecer, compra más cuentas **solo con dinero cobrado**. E8 [permite repetir las mismas operaciones](https://help.e8markets.com/en/articles/6929927-trading-policies-and-prohibited-trading-strategies) entre cuentas tuyas, con [un máximo de 500.000 $ fondeados](https://help.e8markets.com/en/articles/5515039-how-many-accounts-can-i-apply-for-at-once) en E8 Pro.

El primer cobro así es pequeño: unos 110 $ en una cuenta de 25.000, que cubre la cuota solo si compraste con la oferta. Si prefieres cobrar más aunque tarde más, sube `InpCobrar` (2 = unos 200 $, 4 = unos 400 $; tabla más abajo). Con 0 no se para.

Para recibir los avisos en el móvil, activa las notificaciones en **MT5 → Herramientas → Opciones → Notificaciones** con tu MetaQuotes ID.

Varias cuentas con el mismo bot ganan y pierden **a la vez**: multiplican el resultado, no reducen el riesgo. Nunca pongas posiciones opuestas en cuentas distintas; E8 lo prohíbe.

**Descartadas:** [Goat Funded Trader](https://help.goatfundedtrader.com/trading-rules.html), [Blueberry Funded](https://help.blueberryfunded.com/en/articles/9550892-do-you-allow-bots-and-ea-expert-advisor-trading) y [FundingPips](https://help.fundingpips.com/en/articles/8536000-what-are-the-forbidden-strategies) solo aceptan bots que hayas programado tú. BrightFunded los acepta, pero su examen de pago es más largo que el de E8; el gratis está arriba. [FundedNext](https://help.fundednext.com/en/articles/8020763-is-ea-allowed-in-fundednext) cobra aparte por usarlos y no los deja en cuentas de 50.000 o más.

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

Con `InpRiesgo` en 0, el bot elige el riesgo: 2% en el examen de E8 Pro, 1,5% en su fondeada, 2,5% en el examen gratis de BrightFunded (1,5% si apagas `InpAgresiva`), y 1% en lo demás. E8 [recomienda de 1% a 1,5%](https://help.e8markets.com/en/articles/9796251-which-trading-strategies-can-i-use-martingale-rrr-position-sizing), pero dice que es solo una recomendación. Si prefieres respetarla, pon `InpRiesgo` en 1,5. En el examen se para al perder un 2,2% en el día; el límite de E8 es el 2,5%. No llega a arriesgar todo el límite diario en una operación, que E8 sí [puede restringir](https://help.e8markets.com/en/articles/6929927-trading-policies-and-prohibited-trading-strategies). No lo uses en otros índices: se mueven con el Nasdaq y el riesgo se suma.

**Un salto brusco del precio puede pasar por encima del stop** y romper el límite de la firma. Ningún bot lo evita, y con el 2% queda menos margen: en 150 cuentas inventadas con saltos muy exagerados lo cruzaron 32, frente a 8 con el 1,5%. En las 22 roturas que pude repetir con precios reales de 5 minutos no pasó ninguna vez. **De noche también puede pasar:** desde agosto de 2024 hubo 5 saltos en el Nasdaq y 11 en el oro lo bastante grandes para cruzar el límite diario si pillan el precio junto al stop.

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

**La rotura en 25 años.** La repetí de forma aproximada con datos diarios desde 1999: casi cero en conjunto (+0,01R), negativa de 2009 a 2014 y buena desde 2022 (+0,11R de 2022 a enero de 2025, antes de los datos con los que la elegí). Depende de la época: puede dejar de funcionar.

### Las noches, desde 1999

Ganancia media por noche, en desviaciones diarias, ya descontados los costes:

| | Noches al año | Media | Años en positivo | Sin las 10 mejores noches |
|---|---|---|---|---|
| Nasdaq | 97 | +0,067 (t = 5,1) | 21 de 26 | +0,057 |
| Oro | 92 | +0,052 (t = 2,8) | 16 de 23 | +0,036 |

- **El Nasdaq es lo más sólido que he encontrado.** Gana en los siete tramos en que dividí los datos, también en el S&P 500, el Dow y el Russell, y en las noches **sin** señal no gana nada.
- **El oro es más dudoso.** De 2014 a 2019 quedó casi en cero y desde 2025 va muy por encima de lo normal. Por eso arriesga como mucho el 1,5%.
- **Es una ventaja pequeña.** Con costes cinco veces mayores que los supuestos (0,015% por operación) desaparece. Mira en la demo el spread de tu bróker a la 01:05.
- La encontré probando 1.944 combinaciones. Por azar saldrían 2 o 3 tan buenas; salieron 72, casi todas variantes de esta.

El bot compilado repite las noches de un cálculo independiente sobre precios reales desde el 20 de enero de 2025: 161 de 164 en el Nasdaq y 158 de 162 en el oro. Las siete que faltan tienen causa conocida: los días en que la cuenta simulada pasa del examen a la fondeada, horas que faltan en mis datos y el lunes tras el Viernes Santo, en que el bot no compra. Con los stops incluidos, el precio subió de media un 0,12% y un 0,17% por noche.

En esas pruebas la salida es a las 16:00 y no a las 16:25, porque con velas de una hora no se puede medir el minuto 25. En 48 días con datos de 5 minutos no hubo diferencia clara entre las dos.

### ¿Cuánto tarda en pagar?

Probabilidad de poder pedir el primer cobro en la cuenta de 6% (30.000 cuentas simuladas en la 4.00 y 8.000 en la 3.10; la rotura con semanas de 2025-2026 y las noches con tramos reales de 2008 a 2026):

| | Versión 3.10 | **Versión 4.00** |
|---|---|---|
| 60 días | 39% | **52%** |
| 60 días, si la rotura rinde la mitad | 33% | **45%** |
| 60 días, si la rotura no tiene ventaja | 25% | **35%** |
| 90 días | 31% a 50% | **41% a 61%** |
| 12 meses | 37% a 60% | **44% a 65%** |
| Pierde la cuenta sin cobrar (12 meses) | 40% a 63% | **35% a 56%** |

**Y si las noches rinden menos de lo medido** (en 60 días, según lo que rinda la rotura):

| | La rotura no tiene ventaja | Rinde la mitad | Rinde como en 2025-2026 |
|---|---|---|---|
| Las noches rinden lo medido | 35% | 45% | 52% |
| Rinden la mitad | 30% | 39% | 46% |
| No tienen ventaja | **25%** | 33% | 40% |

Ese 25% es lo que se cobraría **por pura suerte**, sin ninguna ventaja. Lo que aporta el bot es la diferencia.

**Con el bot real en los dos gráficos y precios reales**, desde el 20 de enero de 2025:

| | Versión 3.10 | **Versión 4.00** |
|---|---|---|
| Empezando cada día 1 de mes: cobra en 60 días | 15 de 22 | **15 de 22** |
| En 90 días | 17 de 21 | **17 de 21** |
| Pierde la cuenta sin cobrar | 5 de 23 | **4 de 23** |
| Empezando cada lunes: cobra en 60 días | 43 de 92 | **60 de 92** |

Fíate más de la primera tabla: empezando a primeros de mes no mejora, y los inicios semanales se solapan mucho. Además, este tramo es muy bueno para el oro y la rotura se eligió mirando 2025.

Según cuándo se pida el cobro (`InpCobrar`):

| Pedir el cobro al llegar a | En 60 días | Cobrado de media en un año, en una cuenta de 25.000 |
|---|---|---|
| **+1,1%** | 35% a 52% | 125 a 230 $ |
| +2% | 30% a 46% | 195 a 400 $ |
| +4% | 19% a 32% | 365 a 1.070 $ |

Son medias: entre 4 y 6 de cada 10 cuentas no cobran nada con +1,1%, y entre 4 y 7 con +4%. La cuota es de 138 $ (90 $ con la oferta), así que cobrar pronto **no** es lo que más dinero deja.

### Cómo subir la probabilidad pagando más cuentas

Con una sola cuenta ya no encuentro nada que mejore la cifra. Lo que sí la sube es tener más intentos. Probabilidad de cobrar **al menos una vez**:

| Plan | En 60 días | En 90 días | Con precios reales, empezando cada lunes (60 días) | Cuentas que pagas de media hasta el primer cobro o el día 60 |
|---|---|---|---|---|
| 1 cuenta | 35% a 52% | 41% a 61% | 60 de 92 | 1 |
| **1 cuenta, y otra si la pierdes** | **46% a 61%** | **63% a 78%** | 67 de 92 | 1,3 a 1,6 |
| 2 cuentas con los sistemas repartidos | 42% a 62% | 49% a 72% | 68 de 92 | 2 |
| 2 repartidas, y otra por cada una que pierdes | 54% a 69% | 71% a 85% | 76 de 92 | 2,5 a 3,1 |

- **Recomprar sale mejor que empezar con dos:** sube casi lo mismo y solo pagas la segunda si hace falta.
- **No ganas más por cuenta.** Cada una sigue dando de media entre 115 y 220 $ en un año (25.000, cobrando a +1,1%) y cuesta 138 $, o 90 $ con la oferta. Si la rotura no tiene ventaja, a precio completo **se pierde dinero** aunque cobres.
- **En una mala racha pagas bastantes más:** en 1 de cada 10 casos, 2 o 3 cuentas con el segundo plan y 4 o 5 con el último. Decide antes cuántas estás dispuesto a perder.
- Si ningún sistema tuviera ventaja, el segundo plan cobraría aún un 36% de las veces y el último un 46%: buena parte de la subida es comprar más intentos.

**Cómo repartir los sistemas.** Hace falta un MT5 por cuenta, cada uno en su carpeta:

- **Cuenta A:** el bot solo en el gráfico del Nasdaq, con todo por defecto.
- **Cuenta B:** el bot en el oro con todo por defecto, y en el Nasdaq con `InpNoche` apagado.

La rotura va en las dos, siempre en la misma dirección, y la noche del Nasdaq y la del oro quedan separadas.

No incluye saltos dentro del día ni las comisiones propias de E8, que no he podido comprobar.

### La duda que falta por resolver

Que la cifra sea 35% o 52% depende sobre todo de si la rotura tiene ventaja de verdad. Solo la he podido probar con velas de una hora desde agosto de 2024. Se puede comprobar en muchos más años con el historial de tu MT5, que trae además el spread real a la 01:05:

1. En el ordenador, con la demo abierta: **Ver → Símbolos** (Ctrl+U) y elige el Nasdaq.
2. Pestaña **Barras**, marco **H1**, desde el 1 de enero de 2012 hasta hoy. Pulsa **Solicitar** y luego **Exportar barras**.
3. Repite con el oro.

Según el bróker habrá más o menos años.

### Lo que probé y descarté

- **Power of Three y Judas Swing.** Reglas fijadas antes de ver los resultados: rango de Asia (20:00 a 00:00 de Nueva York), barrido entre las 2:00 y las 5:00 y cierre de una hora otra vez dentro; o rango de 2:00 a 8:00 y barrido entre las 8:00 y las 11:00. Stop tras el extremo; salida a 2R, en el otro lado del rango o a las 16:00; con y sin tendencia de 5 días. Desde el 20/1/2025, en euro, libra, oro y Nasdaq: **pierde 0,06R por operación en Londres (933) y 0,13R en Nueva York (1.003)** con salida a 2R. De 48 combinaciones, 35 pierden y ninguna gana de forma significativa. El euro en Londres parecía ganar (+0,10R), pero en 8 pares que no había mirado pierde en los 8. Con velas de 5 minutos, en 8 semanas, tampoco gana. Un [estudio con 18 años de oro](https://www.mql5.com/en/blogs/post/778873) llega a lo mismo: acierta el 50%. Después probé las dos juntas en el Nasdaq y [ahí sí hay algo, aunque con prueba débil](nasdaq.md). En la cuenta gratis de BrightFunded cobraría un 5% en un año operando los cuatro mercados, frente al 16% a 45% del bot actual.
- **Lo contrario: seguir la rotura de Londres.** El yen parecía ganar (+0,15R), pero en 8 pares nuevos pierde 0,06R.
- **Estrategias diarias de divisas** en 12 pares desde 2003: tendencia de 20 y 120 días, máximos de 55 días y dos de reversión. Ninguna gana de forma significativa.
- **Filtros para la rotura** (VIX, hueco de apertura, día de la semana, tendencia, día anterior). Ninguno aguanta en todas las épocas.
- **Comprar todas las noches**, sin mirar la señal. No gana nada.
- **Arriesgar más en las noches con señal más fuerte**, o mirar también el S&P 500, el Dow y el Russell. No mejora.
- **Operar por horas o sesiones** dentro del día, y la rotura en bonos. No es estable.
- **La rotura en criptomonedas.** En Ethereum parecía ganar (+0,09R en 10 años), pero en Bitcoin queda casi a cero y en Solana y Cardano pierde. Es casualidad.
- **Repartir el riesgo mejor dentro de una cuenta.** Ni el reparto perfecto, calculado con programación dinámica, da más de 3 o 4 puntos. Las reglas sencillas (arriesgar menos cerca de la meta, otro riesgo en la fondeada) no llegan a medio punto.
- **Quedarse comprado en el Nasdaq también durante la sesión** tras un día débil. En el Nasdaq parece ganar, pero en el S&P 500, el Dow y el Russell no.
- **Las mismas compras de noche en otros mercados:** plata, platino, cobre, petróleo, gas, euro, yen, libra, dólar australiano, bonos y bolsas de Japón, Europa y China. La plata y el Brent son positivos, pero muy justos después de costes.
- **Otros tipos de examen** (dos fases, 8% o 10% de objetivo). Con la misma ventaja, ninguno llega a la cuenta de 6% de E8 en 60 días.
- **Añadir Bitcoin** (tendencia, en máximos de 55 días). Ganó hasta 2024 y pierde desde 2025; no sube la probabilidad.
- **Bajar el riesgo cuando la cuenta va perdiendo.** Rompe menos cuentas, pero cobra más tarde.
- **Las mismas reglas diarias en plata, cobre, petróleo, bonos, euro, yen, platino, maíz y café.** No dan ventaja.
- **La cuenta sin examen de BrightFunded.** Cuesta alrededor del 3% del capital y cobra menos en 60 días.
- **E8 Classic y E8 One.** Solo con la rotura cobran en 60 días el 16% y el 3%, frente al 19% de E8 Pro de 6%, y pierden más cuentas.
- **Comprar caídas en el DAX y el Nikkei.** No dan ventaja.

### Corrección

La primera guía decía que el rebote perdía 0,09R por operación. El simulador cerraba las posiciones de las 22:45 a un precio demasiado bueno dentro de la vela de 1 hora. Corregido, pierde **0,13R**. Las cifras de arriba ya lo tienen en cuenta.

Prueba tú mismo con los datos de tu bróker: **Ver → Probador de estrategias**, modelado "Cada tick basado en ticks reales". El filtro de noticias no funciona en el probador.

## Pruebas

En MetaTrader 5 real (build 6416), sin cuenta conectada:

- Los tres archivos compilan con 0 errores y 0 avisos.
- El indicador dibuja la banda, los niveles, el panel y las flechas. Sus 22 señales de rotura sobre datos del Nasdaq son idénticas a las del emulador.
- **Sin probar**: órdenes reales y el Probador de estrategias, porque ambos exigen una cuenta. Hazlo en demo antes que nada.

`tests/probar.sh` compila los `.mq5` reales con un emulador de MQL5 y ejecuta más de 170 pruebas (10 de ellas con dos copias del bot, Nasdaq y oro, en la misma cuenta): frenos, objetivo, parada para cobrar, noticias, festivos, cambios de hora, reinicios, tamaño, las noches (comparadas una a una con un cálculo aparte), el sistema diario, que el indicador no repinta y que sus flechas coinciden con las señales del bot. El motor de niveles se edita en `tests/motor.inc` y se copia a los dos archivos con `tests/montar.py`. En un backtest con velas de 1 hora usa `InpMinutoCierre=59` e `InpMinutoNoche=0`, para que las salidas caigan al final o al principio de una vela.
