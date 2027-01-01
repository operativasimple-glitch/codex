# BOS y vuelta al FVG, en el Nasdaq

**La estrategia del vídeo de @tz.options, montada para TradingView.** En la apertura de Nueva York espera a que se rompa un máximo o un mínimo (BOS), y entra cuando el precio vuelve al hueco (FVG). El indicador te da la orden; no opera por ti.

**Es para aprender en demo, no para poner dinero.** Con reglas fijas queda en cero en el Nasdaq desde 2015. Para el dinero sigue valiendo [tu estrategia de la apertura](mi-estrategia.md).

![El indicador el 15 de diciembre de 2026, el mismo día de la captura del vídeo](bos-fvg.png)

Es el día de la captura, con precios reales. Él vendió en 637,70 con stop en 638,16. El indicador vende en 637,61 con stop en 638,25.

## La regla

Horas centrales de EE. UU. Velas de **1 minuto**.

1. **De 8:30 a 10:00, espera al BOS:** una vela cierra por debajo del último mínimo marcado, o por encima del último máximo. Un mínimo cuenta si es más bajo que las dos velas de cada lado.
2. **Busca el hueco (FVG)** que dejó ese movimiento, sin rellenar y en su mitad cara si vas a vender, o en la barata si vas a comprar.
3. **Orden limitada en el borde del hueco.** Si no entra en 30 minutos, se borra.
4. **Stop** al otro lado del hueco, con un poco de aire (0,3 ATR).
5. **Recoge la mitad a 5 veces el riesgo**, sube el stop a la entrada y recoge el resto a 10.
6. **Una al día.** Lo que siga abierto se cierra a las 14:55.

## Ponlo en TradingView

Una sola vez, desde el Mac:

1. Abre **`OANDA:NAS100USD`** en velas de **1 minuto**.
2. Abajo, en el **Editor de Pine**, borra lo que haya y pega [este texto](https://github.com/operativasimple-glitch/codex/raw/claude/elegant-hypatia-4923p9/mt5/BOS_FVG_TradingView.pine).
3. **Guardar** y **Añadir al gráfico**. En el móvil sale en **Indicadores → Mis scripts**.

**No uses `NQ1!` con el plan gratis:** los futuros llegan [con 10 minutos de retraso](https://tradingview.com/cme). `NAS100USD` sigue al mismo Nasdaq. Si los datos llegan tarde, el panel lo avisa.

**Pon la orden con dos mitades:** dos órdenes iguales en MetaTrader, cada una con medio tamaño; una con objetivo a 5 y otra a 10. Los precios de TradingView y los de tu bróker pueden variar un poco.

## Lo que ves

| En el vídeo | En el indicador |
|---|---|
| Líneas verdes y rojas | La apertura, más y menos 1/8 del ATR de 20 días. Coincide con las de sus dos capturas |
| BOS, FVG, entrada y recogidas | Igual, con etiquetas |
| Volumen por precio | A la derecha. En claro, los precios con poco volumen (LVN) |
| Call wall, gamma flip y put wall | Los escribes tú en los ajustes, en precio de QQQ. El indicador los pasa al Nasdaq |
| Más calls o más puts | Lo eliges tú en los ajustes, y el panel dice si va a favor de la orden |

**Los datos de opciones no salen solos:** TradingView no los da por minuto para QQQ. Hay páginas gratis con los muros, como [FlashAlpha](https://flashalpha.com/stock/qqq/gamma) o [QuantWheel](https://quantwheel.com/tools/gex/qqq), pero no coinciden entre sí. No he podido probar si ayudan, porque no hay historial gratis.

## Cómo ha ido

Minuto a minuto, desde 2015, con costes del 0,006% por operación. R es lo que arriesgas.

| | Operaciones | Gana | Media | Desde el 20/1/2025 |
|---|---|---|---|---|
| **Nasdaq** | 1.192 | 20% | **+0,02R** | **−0,13R** |
| Bolsa de EE. UU. (VTI) | 1.840 | 15% | −0,30R | −0,33R |
| Apple | 1.374 | 16% | −0,15R | −0,30R |
| Amazon | 1.444 | 20% | +0,06R | −0,10R |
| Tesla | 1.216 | 16% | −0,13R | −0,02R |

- **Falla 4 de cada 5.** En el Nasdaq llegó a perder **36 seguidas**. Arriesgando un 1%, eso se come cualquier cuenta de fondeo.
- **Los costes se llevan lo que gana.** Sin ellos daría +0,14R. El stop es tan corto que entrar y salir cuesta 0,12R cada vez.
- **Probé 432 versiones, cada una con 7 salidas:** velas de 1, 2 y 5 minutos, otras zonas y otros stops. En el Nasdaq gana el 16%, y la del medio pierde 0,09R.
- **Las mejores no se repiten:** las que más ganaban hasta enero de 2025 se quedan casi en cero después.
- **En diciembre de 2026, con QQQ de verdad:** seis operaciones en los días completos desde el 7. La del 15, +7,4R; las otras cinco, el stop. La captura enseña la buena.
- **Da tiempo desde el móvil:** tardar 3 minutos en poner la orden no cambia el resultado.

Eso no prueba que esa persona no gane: puede elegir mejor que una regla fija. Una captura de una semana tampoco prueba que gane.

**El Nasdaq de la tabla está reconstruido** con VTI, Apple, Amazon y Tesla, porque no hay velas gratis de 1 minuto desde 2015. Se parece mucho al de verdad: entre 0,92 y 0,99 según el año, donde 1 es idéntico. Con NQ real solo hay unas semanas: en velas de 2 minutos salieron 3 operaciones y ganaron 2, muy pocas para decir nada.

## Comprobado

- El indicador da las mismas operaciones que un programa aparte: 110 de 110, en QQQ, NQ, el Nasdaq reconstruido, Tesla y Amazon.
- No repinta: decide con la vela cerrada.
- **No lo he podido abrir en el propio TradingView.** Si te da un error, mándame el mensaje.
- La prueba se repite con [`pruebas/bos_fvg.py`](pruebas/bos_fvg.py).
