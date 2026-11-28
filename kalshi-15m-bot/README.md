# kbot: scalping en los mercados de 15 minutos de Kalshi

Bot en Python que opera los mercados **"¿sube o baja en los próximos 15 min?"** de Kalshi
(BTC `KXBTC15M`, ETH `KXETH15M`, SOL `KXSOL15M`, XRP `KXXRP15M`, …) usando un **indicador
técnico**. El indicador se calcula en Python o llega desde **TradingView** por webhook.

> ⚠️ **Antes de nada.** Esto es una herramienta experimental, no una recomendación financiera.
> Estos mercados duran 15 minutos, cobran comisión en cada operación y compiten contra
> bots profesionales con menos latencia. Un indicador clásico (RSI, MACD, EMA…) **casi nunca**
> tiene ventaja sostenida por sí solo. Por eso el bot trae backtests para medir si tu
> indicador aporta algo **antes** de arriesgar dinero. Arranca en **modo papel** por defecto.
>
> **Resultado de los backtests (nov-2026, 6 832 mercados reales):** el precio de Kalshi predice
> mejor que el modelo en todos los activos, y ninguna estrategia con indicadores gana de forma
> fiable tras comisiones. Seguir la tendencia pierde entre 3 y 12 centavos por contrato. El
> detalle está en [RESULTADOS_BACKTEST.md](RESULTADOS_BACKTEST.md).

---

## Cómo funciona

```
 Precio spot 1 min (Coinbase/Kraken/Binance)      TradingView (opcional)
            │                                         │ webhook JSON
            ▼                                         ▼
   Indicadores → score ∈ [-1, 1]  ◄──────── score de TradingView
            │
            ▼
   Probabilidad justa P(sube) = f(spot, strike, tiempo restante, volatilidad, score)
            │
            ▼
   Compara con el precio de Kalshi (YES/NO ask) − comisión
            │  ventaja ≥ min_edge
            ▼
   Gestión de riesgo → orden IOC (o simulada en papel) → liquidación y PnL
```

### Reglas del mercado (las usa el modelo)

Cada mercado de 15 min se resuelve **YES** si la **media de 60 segundos** del índice
CF Benchmarks (p. ej. BRTI para BTC) en el último minuto de la ventana es **≥ "precio a
batir"**. Ese precio a batir es la media de 60 s del minuto anterior a la apertura. La API lo
expone como `floor_strike`. El bot registra en el log las reglas (`rules_primary`) la primera
vez que ve cada serie para que puedas confirmarlas.

### El score del indicador

Cinco componentes sobre velas de 1 minuto, normalizados por la volatilidad y combinados con
pesos configurables:

| componente | idea | > 0 significa |
|---|---|---|
| `ema`  | EMA 9 vs EMA 21 | tendencia alcista |
| `macd` | histograma MACD 12/26/9 | aceleración alcista |
| `rsi`  | RSI 14 alrededor de 50 | fuerza compradora |
| `vwap` | precio vs VWAP móvil 60 min | por encima del precio medio |
| `mom`  | retorno de los últimos 5 min | momentum alcista |

Un peso **negativo** invierte el componente (p. ej. RSI como reversión a la media).

### Dos estrategias

* **`fair_value` (recomendada).** Calcula la probabilidad de que el precio acabe por encima
  del strike con un paseo aleatorio, teniendo en cuenta que liquida una media de 60 s. El
  indicador solo **inclina** esa probabilidad (`drift_weight`). Solo compra si
  `P − precio − comisión ≥ min_edge`. Así no paga 0,80 $ por algo que vale 0,75 $, aunque el
  indicador diga "sube".
* **`indicator`.** Lo que describes literalmente: si `score ≥ +umbral` compra YES (sube); si
  `score ≤ −umbral` compra NO (baja); siempre que el precio no supere `indicator_max_price`.

### Comisiones

Taker: `ceil_al_centavo(0,07 × M × contratos × P × (1 − P))`, donde `M` es el
`fee_multiplier` de la serie, que el bot lee de la API. Ejemplo: 100 contratos a 0,50 $ cuestan
1,75 $ de comisión. La comisión ya va restada en la ventaja que ves.

---

## Instalación

Requiere Python 3.11 o superior.

```bash
cd kalshi-15m-bot
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp config.example.toml config.toml
```

## Uso paso a paso

```bash
# 1. Ver qué series de 15 min existen ahora mismo en Kalshi (datos públicos, sin API key)
python -m kbot discover

# 2. Foto instantánea de cada activo: strike, spot, score, P(sube), precios y decisión
python -m kbot scan            # o: python -m kbot scan BTC ETH

# 3. ¿El indicador predice algo? Backtest con 14 días de velas de Coinbase
python -m kbot backtest BTC --days 14

# 4. Backtest con los precios REALES de Kalshi (bid/ask minuto a minuto) de los últimos 7 días
python -m kbot backtest-kalshi BTC --days 7

# 5. Bot en modo papel (sin dinero): opera de forma simulada y liquida con el resultado real
python -m kbot run

# 6. Resumen de operaciones
python -m kbot status
```

### Cómo leer el backtest

* **Brier / LogLoss**: cuanto más bajos, mejor. Compara "paseo aleatorio (sin indicador)" con
  "con indicador". Si la mejora es ~0, **el indicador es ruido**.
* El backtest calibra `vol_multiplier` y `drift_weight` con el 70 % inicial de los datos y
  evalúa en el 30 % final, que el ajuste no ha visto. Copia esos dos valores a `[model]` si la
  mejora fuera de muestra es positiva.
* La tabla **por componente** muestra qué indicador ayuda (correlación > 0) y cuál resta.
  Ajusta los `weights`; puedes poner a 0 los que no aporten.
* `backtest-kalshi` es la prueba definitiva. Descarga los mercados ya liquidados y sus precios
  bid/ask de cada minuto, y muestra cuatro cosas:
  1. **Quién predice mejor**: el Brier del precio de Kalshi frente al del modelo. Si el del
     mercado es más bajo, el mercado ya sabe más que tu indicador.
  2. **Calibración del mercado**: si los contratos a 0,30 $ ganan de verdad el 30 % de las veces.
  3. **Estrategias**: valor justo, indicador puro, indicador al revés, favorito y longshot, con
     su PnL por contrato tras comisiones. Cada una se prueba comprando en el mismo minuto y
     comprando 1 minuto después (latencia), y en la 2ª mitad del periodo (fuera de muestra). La
     columna `t` dice si el resultado se distingue de la suerte (hace falta |t| > 2).
  4. **Fiabilidad del proxy**: cuánto difiere el precio de Coinbase del índice con el que liquida
     Kalshi.

Los resultados obtenidos están en [RESULTADOS_BACKTEST.md](RESULTADOS_BACKTEST.md).

### Operar con dinero

1. Crea una cuenta en el **entorno demo** (demo.kalshi.co, dinero ficticio). Genera una API key
   en *Settings → API Keys* y guarda la clave privada `.pem` fuera del repositorio.
2. Rellena `.env` a partir de `.env.example` y cárgalo con `source .env`.
3. En `config.toml` pon `mode = "live"` y `environment = "demo"`, y ejecuta:
   `python -m kbot run --live`. Confirma con `SI`.
4. Comprueba en la web de demo que las órdenes YES/NO salen como esperas.
5. Solo después, y con límites pequeños, cambia a `environment = "prod"`.

**Parada de emergencia:** crea un archivo llamado `STOP` en la carpeta desde la que corre el
bot (`touch STOP`). Deja de abrir operaciones al instante. Bórralo para reanudar.

---

## Usar un indicador de TradingView

TradingView no permite leer indicadores por API, así que la integración funciona con **alertas
webhook**:

1. Abre `tradingview/kalshi_15m_signal.pine` en el editor Pine de TradingView y añádelo a un
   gráfico de **1 minuto** (p. ej. `COINBASE:BTCUSD`). Calcula el mismo score que el bot.
   Puedes modificarlo o sustituirlo por tu propio indicador, siempre que envíe un `score` entre
   -1 y 1.
2. En los ajustes del indicador pon el **Activo** (`BTC`) y un **Secreto**.
3. Crea una alerta con la condición **"K15 Score → Cualquier llamada a la función alert()"** y,
   en Notificaciones, la **URL del webhook** `https://TU-SERVIDOR/webhook`.
4. El bot debe ser accesible desde Internet: en un VPS, o en tu PC con un túnel como
   `cloudflared tunnel --url http://localhost:8080` o `ngrok http 8080`. Los webhooks
   requieren un plan de pago de TradingView.
5. En `config.toml`: `signal.source = "tradingview"` (solo TradingView) o `"both"` (media del
   score local y el de TradingView). Exporta `TV_WEBHOOK_SECRET` con el mismo secreto.
6. Repite la alerta para cada activo (un gráfico por activo).

Formato que acepta el bot:
`{"secret":"...","asset":"BTC","score":0.42,"price":91234.5,"time":1764370800000}`.

---

## Gestión de riesgo (sección `[risk]`)

| parámetro | por defecto | qué hace |
|---|---|---|
| `max_cost_per_trade` | 5 $ | coste máximo de una orden (incluida la comisión) |
| `max_cost_per_market` | 10 $ | gasto máximo en una misma ventana de 15 min |
| `max_trades_per_market` | 2 | entradas máximas por ventana |
| `max_open_cost` | 30 $ | exposición total abierta |
| `daily_loss_limit` | 25 $ | deja de operar ese día (UTC) al perder esto |
| `sizing` | `fixed` | `kelly` usa una fracción de Kelly sobre el saldo |

Además: no entra en el primer minuto ni en los últimos 45 s, exige un spread máximo, nunca
compra el lado contrario de una posición abierta (sería pagar comisión dos veces) y descarta el
activo si el precio spot y el strike difieren más de un 5 %, lo que delata un símbolo mal
configurado. Las órdenes son **IOC** (se ejecutan al instante o se cancelan), nunca quedan
colgadas.

## Archivos que genera (`data/`)

* `bot.log`: registro completo.
* `signals_AAAAMMDD.csv`: cada evaluación (spot, strike, score, P, precios, decisión).
* `trades_paper.csv` / `trades_live.csv`: operaciones liquidadas con su PnL.
* `ledger_*.json`: estado de las posiciones (permite reiniciar el bot sin perder nada).
* `cache/`: velas descargadas para los backtests.

## Limitaciones y cosas a verificar

* **Precio de referencia.** Kalshi liquida con el índice CF Benchmarks, que agrega varios
  exchanges. Coinbase es un buen proxy, pero puede diferir unos dólares. En los últimos
  segundos de una ventana muy ajustada eso importa.
* **Órdenes V2.** La API actual cotiza todo desde el lado YES: comprar NO se envía como
  `side="ask"` al precio YES (`1 − precio NO`). Está verificado contra el SDK oficial, pero
  **prueba primero en demo**.
* La lista `GET /markets` puede ir unos segundos retrasada. Por eso el bot vuelve a pedir cada
  mercado individualmente antes de decidir.
* Kalshi solo está disponible para residentes en EE. UU. (con algunas excepciones) y exige
  verificación de identidad.

## Tests

```bash
pip install pytest
python -m pytest -q
```

Cubren la firma RSA-PSS/Ed25519, el cuerpo de las órdenes V2, el modelo de probabilidad (con
una verificación Monte Carlo de la media de 60 s), las comisiones, la estrategia, el
dimensionado, el registro y liquidación, el webhook y los backtests con datos sintéticos.
