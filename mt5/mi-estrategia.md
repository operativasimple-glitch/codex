# Tu estrategia: la apertura de Nueva York

**Un solo gráfico, una sola orden, de 8:30 a 9:00 (hora de Chicago).** Se opera a mano en el S&P 500 y en tu propia cuenta. El [bot](README.md) va aparte y no cambia.

**Lo primero, claro:**

- **Gana poco a poco:** +0,21R de media en 707 operaciones desde 2008. R es lo que arriesgas en cada una.
- **Acierta el 44%.** Cuando gana, cobra el doble de lo que arriesga. Verás rachas malas: la peor fue de 22R.
- **Solo hay unas 3 señales buenas al mes.** El resto de los días, la apertura no da ventaja.
- **Empieza en demo.** Todavía no está probada con los precios ni el volumen de tu bróker.

## La regla

1. **8:30.** Se abre Nueva York. No toques nada durante 5 minutos.
2. **8:35.** Mira la primera vela de 5 minutos de **VTI**, el fondo que lleva toda la bolsa de EE. UU. Tiene que cumplir dos cosas:
   - Volumen de **1,3 veces lo normal** o más.
   - **El mismo color** que la primera vela del S&P 500.
3. **Si no cumple las dos, hoy no se opera.** Será lo normal.
4. **Si cumple, deja una orden** en el S&P 500:

| | Vela verde | Vela roja |
|---|---|---|
| Orden | Buy Stop en el máximo de la vela | Sell Stop en el mínimo |
| Stop (S/L) | El mínimo de la vela | El máximo |
| Objetivo (T/P) | El doble del riesgo | El doble del riesgo |

5. **La orden caduca a las 9:00.** Si el precio rompe antes por el otro lado, bórrala. Si no puedes estar mirando, la media baja de +0,21R a +0,17R.
6. **A las 14:00 cierra lo que siga abierto**, desde el iPhone. Si se te pasa, no es grave: hasta las 14:55 sale igual.

A las 9:00 has acabado. El stop y el objetivo trabajan solos.

## Desde el móvil

La app de MetaTrader del móvil no admite indicadores propios. Por eso se reparte así:

| Para qué | Dónde |
|---|---|
| Saber si hoy se opera | TradingView, con mi indicador |
| Calcular la orden y los lotes, practicar y llevar el diario | La página «Apertura de Nueva York» que te pasé en el chat |
| Poner la orden | La app de MetaTrader 5 |

### Preparar TradingView, una sola vez y desde el Mac

1. Crea tu cuenta gratis en [TradingView](https://www.tradingview.com).
2. Abre un gráfico del S&P 500, por ejemplo `OANDA:SPX500USD`, en velas de **5 minutos**.
3. Abajo, abre el **Editor de Pine**, borra lo que haya y pega [este texto](https://github.com/operativasimple-glitch/codex/raw/claude/elegant-hypatia-4923p9/mt5/Apertura_TradingView.pine).
4. Pulsa **Guardar** y luego **Añadir al gráfico**.
5. En el móvil, entra con la misma cuenta. Está en **Indicadores → Mis scripts**.

Dice **COMPRA**, **VENDE** o **HOY NO SE OPERA**, y dibuja la orden, el stop y el objetivo. También marca si la ruptura es buena o parece un [Judas swing](#ruptura-o-judas-swing).

- **Sin avisos:** el plan gratis no suele incluir avisos de indicadores. Pon alarmas en el iPhone a las **8:35, 9:00 y 14:00**.
- **El volumen puede variar:** el gratis de TradingView [es solo el de la bolsa Cboe](https://www.tradingview.com/support/solutions/43000473924), no el de todo el mercado. Por eso hay un mes de demo: lo apuntas y lo comparamos.
- **Los precios también:** para la orden, usa el máximo y el mínimo que marque tu MetaTrader.

### Cada mañana

1. **8:35.** Mira TradingView. Si pone que no se opera, apúntalo en la página y ya está.
2. **Si hay señal,** escribe en la página el volumen de VTI y la vela de tu MetaTrader. Te da el tipo de orden, el precio, el stop, el objetivo y los lotes.
3. **Pon la orden** en MetaTrader: S&P 500 → **Nueva orden** → **Buy Stop** o **Sell Stop**.
4. **9:00.** Si no ha entrado, borra la orden.
5. **14:00.** Cierra lo que siga abierto.

## ¿Ruptura o Judas swing?

Se sabe cuando **cierra la vela de 5 minutos que rompe** la primera vela. TradingView, la página y el indicador del Mac lo dicen solos:

| Lo que ves | Qué es | Acaba en Judas en la primera hora |
|---|---|---|
| Cierra **fuera** | Ruptura | 36% de los días; 34% si hay señal |
| Asoma y cierra **dentro** | Posible Judas | 58% de los días; 49% si hay señal |
| Rompe un lado y luego cruza el otro | Judas confirmado | |

**Sirve para entender el gráfico, no para cambiar la orden:**

| Qué haces los días de señal | Media |
|---|---|
| **La regla tal cual** | **+0,21R** |
| Salirse si parece un Judas | +0,11R |
| Esperar a que cierre fuera y entrar ahí | +0,12R |

**Y operar el Judas no gana.** Ir contra la mecha pierde 0,23R de media (1.484 veces). Esperar a que se confirme y entrar al otro lado sale a −0,04R (1.961 veces). Se repite con [`pruebas/ruptura_o_judas.py`](pruebas/ruptura_o_judas.py).

## Tu cuenta de prueba

La tienes que crear tú, porque pide tus datos, aceptar sus condiciones y una contraseña. **No me la mandes.**

1. Entra en la [prueba gratis de FTMO con OANDA](https://ftmo.oanda.com/ftmo-free-trial/) y pulsa **Start Free Trial**. Es para mayores de 18 que vivan en EE. UU., salvo en 5 estados.
2. Elige MetaTrader 5. Te darán un número de cuenta, una contraseña y un servidor.
3. En la app de MetaTrader 5: **Ajustes → Nueva cuenta**, busca ese servidor y entra.
4. El S&P 500 se llama [`US500.sim`](https://ftmo.oanda.com/simulated-assets/).

Dura 14 días y se puede repetir, de una en una. La cuenta `MetaQuotes-Demo` que trae la app no sirve para el S&P 500.

## Practicar con días pasados

**En el móvil, sin cuenta:** la pestaña **Practicar** de la página enseña un día real a las 8:35. Eliges **Compro**, **Vendo** o **No opero** y ves cómo acaba. Hay 207 días desde el 21 de enero de 2025.

**En el Mac:** el indicador de MetaTrader hace lo mismo con los precios de tu bróker.

## El indicador para el Mac (opcional)

![El indicador en MetaTrader 5, con precios reales del 16 de noviembre de 2026](apertura.png)

*A las 8:35 de ese día: VTI marcó 1,5 y también fue roja, así que tocaba dejar la orden de venta.*

1. Descarga [`Apertura_Indicador.mq5`](https://github.com/operativasimple-glitch/codex/raw/claude/elegant-hypatia-4923p9/mt5/Apertura_Indicador.mq5).
2. En MetaTrader 5: **Archivo → Abrir carpeta de datos → MQL5 → Indicators**. Suelta ahí el archivo.
3. En el **Navegador**, clic derecho en **Indicadores → Actualizar**.
4. Abre el S&P 500 en **M5** y arrastra `Apertura_Indicador`.

- **Dice si la rotura es buena o parece un Judas**, en la última línea del panel y al pasar el ratón por la primera vela de cada día.
- **Escribe el volumen de VTI** en la casilla y pulsa **VERDE** o **ROJA**. Te dice si hay que poner la orden.
- **Los días pasados ya los trae:** lleva dentro el volumen y el color de VTI desde 2008. Así mide la regla exacta con los precios de tu bróker.
- **Guarda un diario** en `MQL5/Files/Apertura_diario.csv`, que se abre con Numbers o Excel.
- **Avisa** a las 8:25, 8:35, 9:00 y 14:00. Con **Avisar también en el móvil** en `true`, te llega al iPhone, pero el Mac tiene que estar encendido.
- **PRACTICAR** abre un día pasado al azar y tapa lo que viene después:

![Un día de práctica terminado, con +2,0R](practica.png)

## Qué ha hecho

Con comisión y deslizamiento aproximados:

| Periodo | Operaciones | Media |
|---|---|---|
| 2008 a 2011 | 153 | +0,20R |
| 2012 a 2015 | 165 | +0,48R |
| **2016 a 2019** | **145** | **−0,03R** |
| 2020 al 19/1/2025 | 169 | +0,16R |
| **Desde el 20/1/2025** | **75** | **+0,18R** |

- Desde enero de 2025 ha tenido **14 de 23 meses en verde**. Pero 2025 quedó a cero y la ganancia es toda de 2026.
- De 2016 a 2019 no ganó nada en cuatro años. Puede volver a pasar.
- Eligiendo los días al azar, en vez de por volumen, solo se llega a esa media 3 de cada 10.000 veces.

**El volumen lo es todo:**

| Volumen de la primera vela | Media | Operaciones |
|---|---|---|
| Cualquiera | +0,04R | 3.302 |
| Más de lo normal | +0,10R | 1.275 |
| Más de 1,15 veces | +0,17R | 934 |
| **Más de 1,3 veces** | **+0,21R** | **707** |
| Más de 2 veces | +0,22R | 207 |

No es una idea mía. Un [estudio con más de 7.000 acciones](https://ideas.repec.org/p/chf/rpseri/rp2498.html) encontró lo mismo: romper la primera vela solo compensa donde hay volumen fuera de lo normal. En cambio, quien ha probado la ruptura sin ese filtro en índices [se queda a cero tras los costes](https://kruegeralgorithms.com/en/research/opening-range-breakout-paper-replication), igual que yo.

## Cuánto puede cobrar

Probabilidad de cobrar al menos una vez. El número bajo cuenta con la mitad de la ventaja; el alto, con toda:

| Cuenta | 2 meses | 3 meses | 6 meses | 12 meses | Sin ninguna ventaja |
|---|---|---|---|---|---|
| **Topstep Starter, 10 $** | **39% a 44%** | 44% a 49% | igual | igual | 33% a 39% |
| FTMO 1-Step, 89 $, riesgo 1,5% | 0% | 1% a 2% | 9% a 14% | 27% a 40% | 17% en 12 meses |

- **La cuenta para esta estrategia es el [reto de 10 $](README.md#el-reto-de-10--de-topstep).** Paga 100 $ y se lleva con 1 micro del S&P 500 (`MES`).
- **En ese reto, el stop y el objetivo se recortan:** el stop, a lo que te quede para perder 100 $; el objetivo, a lo que te falte para ganar 100 $.
- **Los días que habla la Fed, cierra antes de las 12:55.** Topstep [no deja llevar ese micro](https://help.topstep.com/en/articles/18466040-topstep-challenges) de 12:55 a 13:05.
- Casi todo ese 39% a 44% lo pone el propio reto, con sus dos reinicios gratis. La estrategia añade unos pocos puntos.
- En FTMO hay pocas señales y se tarda. Es para más adelante.

## Lo que probé y no funciona

Casi 3.900 versiones con velas de 5 minutos: VTI desde 2008, y Apple, Amazon y Tesla desde 2020.

| Estrategia en la apertura | Resultado |
|---|---|
| Silver Bullet (FVG de 9:00 a 10:00) | Pierde en VTI; cerca de cero en las acciones |
| Barrida de un máximo o mínimo y FVG | Pierde en VTI; cerca de cero en las acciones |
| [BOS y vuelta al FVG o al LVN](bos-fvg.md), en velas de 1 minuto | Cero en el Nasdaq desde 2015; pierde en VTI |
| Judas en la apertura de las 8:30 | Pierde de 2008 a 2024; cero después |
| Ruptura y retest | Pierde en VTI |
| Retroceso al VWAP | Pierde en los cuatro |
| Cerrar el hueco de la noche | Entre 0 y +0,05R: demasiado poco |
| Seguir los movimientos más grandes de lo normal | Ganaba hasta 2024; pierde desde 2025 |
| Rango de 15 o 30 minutos | Peor que el de 5 |

**La ruptura en acciones sueltas tampoco:** con datos nuevos de 30 acciones muy movidas, entre octubre y diciembre de 2026, −0,04R.

**¿Y en el Nasdaq?** Se parece menos a VTI, y en los últimos dos meses la ruptura de todos los días dio +0,06R, frente a +0,37R en el S&P 500. Por eso esta va en el S&P 500.

## Enero

| Cuándo | Qué |
|---|---|
| Hasta el 10 | Prepara TradingView y la cuenta de prueba, y haz unos 30 días de práctica en la página |
| Del 11 al 31 | Mira la apertura **todos los días** y apúntala en el diario de la página, también cuando no se opera. Pon la orden en la cuenta de prueba solo si hay señal |
| Al acabar | Comparo tu volumen de TradingView con el mío. Serán unas 3 operaciones: sirven para coger la rutina, no para saber si gana |

**Para** si pierdes 22R desde tu mejor momento: sería peor que lo peor de 19 años.

## De dónde salen los números

- Todo se repite con [`pruebas/apertura.py`](pruebas/apertura.py).
- **La regla del volumen la elegí mirando estos mismos datos.** Por eso cuento con la mitad para el futuro.
- Los precios largos son de VTI, no del S&P 500. En los 38 días en que tengo los dos, las primeras velas se movieron casi igual, pero el color no coincidió en 6. Por eso se exige el mismo color.
- El indicador de MetaTrader coincide operación por operación con un cálculo aparte, y lo he probado en MetaTrader 5 con precios reales. No en un Mac ni con tu bróker.
- El de TradingView decide igual que otro cálculo en los 40 últimos días. Lo he ejecutado con un programa que imita a TradingView, no dentro de TradingView.
- La práctica de la página da el mismo resultado en las 74 operaciones que trae. Usa precios de VTI, no los de tu bróker.
- En las velas que rompen por los dos lados, el indicador cuenta siempre pérdida, que es lo más prudente.

**¿Buscas más probabilidad en FTMO y puedes mirar a las 6:00?** Sigue guardada la de [oro y Nasdaq](oro-y-nasdaq.md): 46% en 12 meses.
