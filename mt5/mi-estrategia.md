# Tu estrategia: la apertura de Nueva York

**Un solo gráfico, una sola orden, de 8:30 a 9:00 (hora de Chicago).** Se opera a mano en el S&P 500 y en tu propia cuenta. El [bot](README.md) va aparte y no cambia.

![El indicador en MetaTrader 5, con precios reales del 16 de noviembre de 2026](apertura.png)

*Así se ve a las 8:35. Ese día VTI marcó 1,52 y también fue roja: había que dejar la orden.*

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

## Cómo ver el volumen, gratis

MetaTrader no da el volumen real. [TradingView](https://www.tradingview.com) sí, con la cuenta gratis y también en el móvil:

1. Busca **VTI** y pon velas de **5 minutos**, solo con el horario normal de la bolsa.
2. Añade el indicador [Relative Volume at Time](https://www.tradingview.com/support/solutions/43000705489-relative-volume-at-time/). Pon **Anchor Timeframe** en 1 día y **Length** en 14.
3. A las 8:35, el número de la primera vela tiene que ser **1,3 o más**.

**Un aviso:** el volumen gratis de TradingView [es solo el de la bolsa Cboe](https://www.tradingview.com/support/solutions/43000473924), no el de todo el mercado. Puede no coincidir con el de mis pruebas. Para eso está el mes de demo: apunta el número cada día y lo comparamos.

## El indicador de MetaTrader

Te da los precios de la orden, el stop, el objetivo y los lotes, y te avisa a las 8:35, a las 9:00 y a las 14:00. No opera.

1. Descarga [`Apertura_Indicador.mq5`](https://github.com/operativasimple-glitch/codex/raw/claude/elegant-hypatia-4923p9/mt5/Apertura_Indicador.mq5).
2. En el Mac, dentro de MetaTrader 5: **Archivo → Abrir carpeta de datos → MQL5 → Indicators**. Suelta ahí el archivo.
3. En el **Navegador**, clic derecho en **Indicadores → Actualizar**.
4. Abre el S&P 500 (`US500`, `SPX500` o parecido) en **M5** y arrastra `Apertura_Indicador`.
5. Pon **Avisar también en el móvil** en `true` si quieres los avisos en el iPhone. El Mac tiene que estar encendido.

El panel dice siempre «solo si VTI pasa de 1.30»: eso y el color los compruebas tú. Las líneas grises son días sin volumen, que no cuentan.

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
| Hasta el 10 | Prepara TradingView con VTI y el indicador en MetaTrader, los dos gratis |
| Del 11 al 31 | Opera en demo **todos los días**, con volumen o sin él: así practicas unas 15 veces. Apunta volumen de VTI, color, entrada, stop y resultado |
| Al acabar | Separamos los días buenos del resto y miramos si tu número de TradingView coincide con el mío |

**Para** si pierdes 22R desde tu mejor momento: sería peor que lo peor de 19 años.

## De dónde salen los números

- Todo se repite con [`pruebas/apertura.py`](pruebas/apertura.py).
- **La regla del volumen la elegí mirando estos mismos datos.** Por eso cuento con la mitad para el futuro.
- Los precios largos son de VTI, no del S&P 500. En los 38 días en que tengo los dos, las primeras velas se movieron casi igual, pero el color no coincidió en 6. Por eso se exige el mismo color.
- El indicador coincide operación por operación con un cálculo aparte, también dentro de MetaTrader 5 con precios reales. No lo he probado en un Mac ni con tu bróker.
- En las velas que rompen por los dos lados, el indicador cuenta siempre pérdida, que es lo más prudente.

**¿Buscas más probabilidad en FTMO y puedes mirar a las 6:00?** Sigue guardada la de [oro y Nasdaq](oro-y-nasdaq.md): 46% en 12 meses.
