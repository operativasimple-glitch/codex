# Operar a mano: una sola estrategia

**Comprar el Nasdaq la noche que sigue a un día débil.** Es lo más sólido que he encontrado y lleva unos 5 minutos al día. El indicador `Noche_Indicador.mq5` te dice si toca, dónde va el stop y con qué tamaño. No opera por ti.

**¿Prefieres algo más activo?** Está [la apertura de Nueva York](mi-estrategia.md), en el S&P 500. También la [ruptura del oro](oro.md), swing en velas de 4 horas, lo que mejor ha ido desde enero de 2025. Dentro del día está [Judas con Power of Three en el Nasdaq](nasdaq.md), con prueba más débil. Con lectura ICT, el [swing en oro y Bitcoin](ict.md). Esta regla de noche la puede llevar el bot.

![El indicador en MetaTrader 5 con precios reales del 15 de diciembre de 2026](noche.png)

## La regla

**Todas las horas son centrales de EE. UU.** (la de Chicago), siempre una menos que en Nueva York. El cambio de hora no altera nada.

1. **15:00.** Mira dónde ha cerrado el Nasdaq dentro de su recorrido del día (de 8:30 a 15:00). Si está en el 30% más bajo, esta noche se compra. Si no, no se hace nada.
2. **17:05.** Compra. Si la señal es del viernes, se entra el domingo a esa hora.
3. **Stop** a un movimiento diario normal por debajo de tu entrada (el indicador da el número). No se mueve.
4. **8:25 del día siguiente.** Cierra, vaya como vaya. Sin objetivo de ganancia.
5. **Riesgo:** 1% por operación. No se entra si la sesión siguiente es festiva o corta.

## Qué esperar

Desde 1999, aproximado con datos diarios y ya con costes. R es lo que arriesgas en cada operación.

| | |
|---|---|
| Operaciones | unas 70 al año, 6 al mes |
| Acierta | 57% |
| Ganancia media | +0,08R por operación |
| Años en positivo | 23 de 27 |
| Meses en positivo | 62% |
| Peor caída | −9,5R |
| Peor racha | 8 pérdidas seguidas |
| Tras 20 operaciones vas ganando | el 74% de las veces |
| Tras 100 | el 92% |

**Es una ventaja pequeña.** Arriesgando un 1% sale alrededor de un 5% al año. Con poco dinero propio no da para vivir: sirve para operar la cuenta de otro (Topstep, concursos) con una regla que ya dominas. Y es el pasado: la encontré tras probar muchas combinaciones y puede dejar de funcionar.

## Perfeccionarla es no estropearla

He medido lo que suele hacer la gente, en 507 noches del Nasdaq, S&P 500, Dow y Russell, de enero de 2025 a diciembre de 2026 (con velas de una hora, cerrando a las 8:00):

| | Media por operación |
|---|---|
| **La regla tal cual** | **+0,12R** |
| Recoger la ganancia pronto, a +0,3R | +0,02R |
| Recogerla a +0,5R | +0,04R |
| Entrar tarde, a las 21:00 | +0,02R |
| Entrar a las 2:00 | +0,05R |
| Cerrar una hora antes, a las 7:00 | +0,07R |
| Stop corto, a un tercio | +0,06R |
| Mover el stop a la entrada al ir ganando | +0,09R |

Ninguno de esos «arreglos» mejora la regla. Recoger pronto sube el acierto al 69%, pero se come casi toda la ganancia.

**Tras una pérdida, la siguiente señal es igual de buena** o algo mejor, desde 1999 y en los cuatro índices. No te la saltes ni dobles el riesgo.

## Qué plataforma

**MetaTrader 5 en el ordenador basta.** Trae gráficos, dibujo, indicadores propios y cuenta demo, todo gratis. No hace falta pagar TradingView.

- **Necesitas una demo con el Nasdaq.** La de MetaQuotes, la que viene por defecto, [parece que no lo trae](https://www.mql5.com/en/forum/428491), y los brókers de EE. UU. con MetaTrader suelen dar solo divisas.
- **Viviendo en EE. UU., usa la [prueba gratis de FTMO con OANDA](https://ftmo.oanda.com/ftmo-free-trial/).** Es para residentes en EE. UU. mayores de 18, va en MetaTrader 5, dura 14 días y se puede repetir sin límite, una cada vez. El Nasdaq se llama [`US100.sim`](https://ftmo.oanda.com/simulated-assets/). No paga dinero y no hace falta comprar nada.
- **Al acabar los 14 días,** abre otra y vuelve a poner el indicador. Tu cuaderno es el que lleva la cuenta de las señales.
- **En el móvil**, la app de MetaTrader sirve para comprar y cerrar con la misma cuenta, pero no enseña este indicador. La señal, el stop y las horas también salen en [tu terminal](https://operativasimple-glitch.github.io/codex/).

## Instalar el indicador

1. Descarga [`Noche_Indicador.mq5`](https://github.com/operativasimple-glitch/codex/raw/claude/elegant-hypatia-4923p9/mt5/Noche_Indicador.mq5).
2. En MetaTrader: **Archivo → Abrir carpeta de datos → MQL5 → Indicators**, y copia ahí el archivo.
3. Ábrelo con doble clic y pulsa **F7** (en algunos Mac, **fn + F7**). Abajo debe decir `0 errors`.
4. Vuelve a MetaTrader, abre el Nasdaq en **M30** y arrastra `Noche_Indicador` desde el Navegador.
5. Si dice que baja el historial, espera un minuto.

Las líneas verdes son noches ganadas; las rojas, perdidas; la de puntos es el stop. La hora de tu bróker la detecta solo, y enseña cada hora en la tuya (central) y en la del gráfico. Si te mudas, cambia `InpTuHora`: es tu diferencia con Nueva York.

## Plan

| Cuándo | Qué |
|---|---|
| Hasta el 3 de enero | Instálalo y repasa una por una las noches pasadas que dibuja: qué hizo el día antes, dónde entró, cuánto llegó a perder |
| Enero | Opera en demo **todas** las señales, unas 6. Apunta cada una |
| Desde febrero | Sigue en demo hasta sumar 20 señales |

**De cada señal apunta:** fecha, hora de entrada, precio, stop, precio de salida, resultado en R y si seguiste la regla (sí o no).

**Para pasar a dinero:** 20 señales seguidas cumpliendo la regla. No mires si ganaste: con 20, una de cada cuatro veces vas perdiendo aunque lo hagas perfecto. El primer paso barato es el [reto de 10 $ de Topstep](README.md#el-reto-de-10--de-topstep), que usa la misma idea en el Russell y el Dow. Lo que viene después está en el [plan para crecer](crecer.md).

## Comprobado

- El compilador de MetaEditor da 0 errores y 0 avisos.
- En seis mercados inventados y con precios reales de noviembre y diciembre de 2026 da las mismas noches, avisos y resultados que un cálculo aparte ([`tests/noche.py`](tests/noche.py)).
- Lo he abierto en un MetaTrader 5 de Windows dentro de Linux. **No lo he probado en un Mac ni con un bróker conectado**, así que el tamaño en lotes compruébalo la primera vez en demo.
