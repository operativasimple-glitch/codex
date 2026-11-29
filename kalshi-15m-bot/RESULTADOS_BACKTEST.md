# Resultados del backtest: ¿es rentable y posible?

Fecha: 28-nov-2026. Datos reales:
- **precios bid/ask de Kalshi minuto a minuto** de los mercados ya liquidados;
- **velas de 1 min de Coinbase** para los indicadores.

Las salidas completas están en [`resultados/`](resultados/).

| activo | serie | mercados de Kalshi | días |
|---|---|---|---|
| BTC | KXBTC15M | 2 848 | 30 |
| ETH | KXETH15M | 1 328 | 14 |
| SOL | KXSOL15M | 1 328 | 14 |
| XRP | KXXRP15M | 1 328 | 14 |

Total: **6 832 mercados de 15 min** y más de 90 000 cotizaciones minuto a minuto.

## Veredicto

**Posible: sí. Rentable con indicadores técnicos: no.**

* **Técnicamente es viable.** La API pública funciona y el bot interpreta bien los mercados
  (strike, reglas, comisiones). Además, la liquidez es enorme: millones de contratos por
  ventana y un spread de 1 centavo.
* **El mercado ya sabe más que el indicador.** En los 4 activos y en todos los minutos de la
  ventana, el precio de Kalshi predice el resultado **mejor** que el modelo, con o sin
  indicador.
* **Ninguna de las 11 estrategias probadas gana de forma fiable tras comisiones.** Para contar
  como fiable, una estrategia necesita PnL > 0 con t ≥ 2 comprando 1 min después, y también en
  la mitad de datos que no se usó para calibrar.
* **Seguir la tendencia pierde dinero de forma consistente**, entre −3 y −12 centavos por
  contrato. Es justo lo que haría un bot que compra "sube" cuando el indicador dice "sube".

## 1. El mercado predice mejor que el modelo

Brier score en la 2ª mitad del periodo, la que no se usó para calibrar (más bajo = mejor):

| activo | mercado Kalshi | modelo sin indicador | modelo + indicador |
|---|---|---|---|
| BTC | **0.1593** | 0.1610 | 0.1607 |
| ETH | **0.1606** | 0.1664 | 0.1656 |
| SOL | **0.1537** | 0.1570 | 0.1570 |
| XRP | **0.1581** | 0.1613 | 0.1611 |

Esto se cumple en cada minuto de entrada (2, 4, 6, … 14) y en los cuatro activos. Además, el
mercado está bien calibrado: los contratos que cotizan a 0,30 $ ganan alrededor del 30 % de las
veces, con sesgos de ±1–3 centavos que no llegan a cubrir la comisión.

## 2. Estrategias: PnL por contrato tras comisiones

Compra 1 minuto después de la señal, para tener en cuenta la latencia realista. Entre paréntesis,
el estadístico t: |t| < 2 significa que el resultado no se distingue del azar.

| estrategia | BTC (30 d) | ETH (14 d) | SOL (14 d) | XRP (14 d) |
|---|---|---|---|---|
| Indicador puro: comprar a favor de la tendencia | **−0.057 (−2.9)** | **−0.061 (−2.0)** | −0.032 (−1.1) | **−0.123 (−4.3)** |
| Valor justo + indicador de tendencia (config inicial) | −0.016 (−1.7) | **−0.038 (−2.8)** | −0.001 (0.0) | −0.012 (−0.9) |
| Valor justo sin indicador, ventaja ≥ 5 ¢ | −0.005 (−0.5) | **−0.035 (−2.4)** | +0.010 (+0.7) | +0.002 (+0.1) |
| Valor justo + indicador calibrado (contrarian suave) | −0.006 (−0.6) | −0.023 (−1.6) | +0.009 (+0.6) | +0.007 (+0.5) |
| Indicador al revés (contrarian) | −0.001 (−0.2) | +0.017 (+1.4) | −0.011 (−1.0) | +0.004 (+0.3) |
| Comprar el favorito (0,80–0,95) desde el min 10 | −0.011 (−1.6) | −0.020 (−1.8) | −0.019 (−1.8) | −0.025 (−2.3) |
| Comprar el longshot (0,05–0,20) desde el min 10 | −0.005 (−0.7) | −0.008 (−0.8) | −0.006 (−0.6) | +0.007 (+0.7) |

Cómo leerlo:
* **Seguir la tendencia es la peor opción.** Con 10 contratos por operación, en BTC habría
  perdido unos **330 $ en 30 días** (584 operaciones). Cuando el indicador grita "sube", el
  precio de Kalshi ya lo refleja, y de más.
* **Los positivos sueltos no se repiten.** El contrarian sale positivo en ETH y negativo en
  SOL, y el valor justo al revés. Al probar 11 estrategias en 4 activos, que alguna salga
  positiva por azar es lo esperable. Juntando los 4 activos, el contrarian deja **+0,001 $ por
  contrato** en 5 640 operaciones: cero.
* **El coste de entrar es de unos 2–2,5 ¢ por contrato**: comisión de hasta 1,75 ¢ más medio
  spread. Para ganar hay que acertar sistemáticamente 2–3 puntos porcentuales más que el
  mercado, y ningún indicador lo consigue.

## 3. Lo que dice el backtest spot (30 días, 4 activos)

* Los cinco componentes (EMA, MACD, RSI, VWAP, momentum) se correlacionan **negativamente** con
  la parte del movimiento que el paseo aleatorio no explica. A 15 minutos, lo que ha subido
  tiende a corregir un poco, no a seguir subiendo.
* El ajuste óptimo del indicador sale **negativo** en los 4 activos (−0,05 a −0,09), y la mejora
  es mínima: 0,0002–0,0025 de log-loss.
* **Ojo con el "acierto" alto del indicador** (60 % en el minuto 2, 96 % en el minuto 12). Es
  engañoso: a esas alturas el score refleja el movimiento que ya ha ocurrido en la ventana, y
  ese movimiento ya está en el precio de Kalshi (un 0,95 $ también "acierta" el 96 %). Lo que
  importa es si el indicador acierta **más que el precio**, y no lo hace.

## 4. ¿Es fiable usar Coinbase como referencia?

Kalshi liquida con el índice CF Benchmarks (BRTI y equivalentes). Comparando el precio de
Coinbase con el valor de liquidación real:

| activo | diferencia mediana | p95 | Coinbase acierta el resultado |
|---|---|---|---|
| BTC | 0,9 pb | 3,2 pb | 97,1 % |
| ETH | 1,8 pb | 4,8 pb | 96,4 % |
| SOL | 1,9 pb | 5,2 pb | 97,3 % |
| XRP | 2,1 pb | 5,3 pb | 96,0 % |

Sirve como proxy, pero en el ~3–4 % de las ventanas que terminan muy pegadas al strike da el
resultado al revés. Cualquier estrategia de "último minuto" tendría que replicar el índice
exacto.

## 4b. Indicadores populares de TradingView, apostando con sus señales

Simulación con `backtest-tv`, exactamente como se haría con tu indicador:
- señales de un gráfico de 1 min de BTC durante 30 días (30-oct a 28-nov-2026);
- cada señal "sube" compra YES y cada "baja" compra NO en el mercado de 15 min abierto;
- precio real de Kalshi con 5 s de retraso, comisión incluida;
- una apuesta por ventana.

Salidas completas en `resultados/tv_*.txt`.

| indicador (señal) | apuestas | acierto | precio medio pagado | ventaja | PnL/contrato | t | PnL con 10 contratos |
|---|---|---|---|---|---|---|---|
| Cruce EMA 9/21 | 1 267 | **74,5 %** | 0,737 $ | +0,008 | −0,004 $ | −0,4 | −54 $ |
| Cruce MACD 12/26/9 | 2 021 | 65,5 % | 0,647 $ | +0,008 | −0,005 $ | −0,5 | −97 $ |
| RSI 14 sale de 30/70 (reversión) | 630 | 21,4 % | 0,214 $ | +0,001 | −0,010 $ | −0,7 | −61 $ |

**La lección clave: el acierto engaña.** El cruce de EMAs acierta 3 de cada 4 apuestas, pero
cuando da la señal el precio ya se ha movido y Kalshi cobra ese lado a 0,74 $ de media. El
acierto casi iguala al precio pagado (ventaja ≈ +1 ¢) y la comisión se lo come todo. En casi el 80 %
de sus apuestas el precio ya superaba 0,60 $. Ningún subgrupo (dirección, minuto de
la ventana, rango de precio) llega a t ≥ 2 de forma consistente en las dos mitades del periodo.

## 5. ¿Hay algún camino que pudiera funcionar?

No con indicadores sobre velas de 1 minuto. Las vías que usan los profesionales, y que este
backtest **no puede validar** con datos de 1 minuto, son:

1. **Velocidad.** Reaccionar en milisegundos a los exchanges que componen el índice, antes de
   que se mueva el libro de Kalshi. Requiere WebSocket, servidores cerca y competir contra
   creadores de mercado.
2. **Creación de mercado (maker).** Poner órdenes límite en el bid y el ask y cobrar el spread.
   Estas series tienen `fee_type = quadratic`; según el reglamento, las comisiones maker solo se
   aplican a mercados designados, pero hay que verificarlo. El riesgo es que te ejecuten justo
   cuando el precio se mueve en tu contra (selección adversa). Para estudiarlo hacen falta datos
   de libro de órdenes, no velas.

## Recomendación

* **No operar con dinero real** con la estrategia de indicador. Los datos dicen que pierde.
* La configuración por defecto queda con `drift_weight = 0`, de modo que el indicador no
  inclina la probabilidad. Si quieres usarlo igualmente, déjalo en **modo papel** y vuelve a
  ejecutar `backtest-kalshi` cada pocas semanas: los mercados cambian.
* Si quieres seguir investigando, lo siguiente sería capturar el libro de órdenes por WebSocket
  durante unos días para estudiar la vía maker. Es un proyecto distinto y más exigente.

## Reproducir

```bash
python -m kbot backtest-kalshi BTC --days 30
python -m kbot backtest-kalshi ETH SOL XRP --days 14
python -m kbot backtest BTC ETH SOL XRP --days 30
```

Limitaciones del backtest:
* usa el cierre de cada minuto como precio, sin modelar la profundidad del libro;
* asume 1 contrato por señal y una operación por mercado;
* el periodo de 2–4 semanas fue bajista para BTC (tasa de "sube" del 47,6 %).
