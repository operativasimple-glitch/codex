# Concursos gratis

1. [**Trading.com**](practica.md): cada mes, solo para Estados Unidos. Empieza por este.
2. **FundedFast**, enero de 2027: es el resto de esta página.
3. [Otros](#otros-gratis), con menos valor.

# FundedFast, enero de 2027

Cuenta virtual de 100.000 $ durante un mes. Los 20 primeros cobran dinero real: 500, 250, 175, 125 y 100 $ los cinco primeros, 70 $ del 6.º al 10.º y 50 $ del 11.º al 20.º. Leído el 25 de diciembre de 2026 en las [reglas oficiales](https://app.fundedfast.com/legal/rules) y en la [página del concurso](https://fundedfast.com/trading-competition).

## Lo que hay que saber

- **Gratis**, para mayores de 18. Estados Unidos no está en su lista de países excluidos.
- **A mano.** Bots, EA y copia de operaciones están prohibidos. Una sola cuenta por persona.
- **No gana quien más gana, sino quien es más regular**: media diaria ÷ cuánto varían los días × raíz de los días operados.
- Para entrar en la clasificación: operar el 60% de los días (14 de 22), incluidos 3 de los 5 últimos, con 150 $ de riesgo como mínimo cada día y 4.000 $ en total.
- Límites: 1.500 $ de riesgo por operación, −2.000 $ al día y fuera al bajar de 88.000 $.
- El premio llega en USDT o USDC. PayPal o banco, si lo piden y la empresa acepta. Hay 14 días para contestar al correo del premio.
- La empresa es Memento Enterprises (Malta), nueva y sin regular. No he podido comprobar por mi cuenta que pague.

| Fecha | Qué |
|---|---|
| Lunes 4 de enero, 7:00 de Nueva York | Se abre la inscripción |
| Martes 12 de enero | Primer día que puntúa |
| Lunes 25 de enero, 16:00 | Último momento para apuntarse |
| Miércoles 10 de febrero | Final. Después, unos dos días hábiles de revisión y hasta cinco para pagar |

## Plan

1. Una operación al día en oro, de lunes a viernes, a las 8:00 de Nueva York. A las 10:00 sale casi igual.
2. **Buscar cada día solo lo que falta para llegar a 1 punto**, con 2.000 $ como máximo, y arriesgar 1.500 $. El primer día sale una ganancia de 1.450 $.
3. **Al llegar a 1 punto, arriesgar 200 $** para ganar 200 $ cada día hasta completar los 14. Si bajas de 1, vuelve al paso 2.
4. Escribe en la [terminal](../terminal/README.md) lo que has ganado o perdido cada día y te da la ganancia, el stop y el objetivo.
5. Cerrar antes de las 16:00, cuando se cuenta el día. El 10 de febrero, antes de las 15:00.

La dirección no aporta nada: probé cuatro reglas en oro, euro y plata y ninguna gana de forma fiable después de costes. El resultado sale de cuánto se busca y se arriesga cada día.

Subir el riesgo al ir por detrás tiene sentido aquí porque el dinero es virtual y no se debe nada al perder. **Con dinero propio, no.**

## Qué esperar

40.000 meses simulados por fila, con precios reales del oro desde el 20 de enero de 2025, a cara o cruz y con costes:

| Plan | Premio con el nivel de noviembre | Si sube un 25% | Si sube un 50% |
|---|---|---|---|
| Siempre 1.000 $ | 19% | 14% | 11% |
| 1.500 $, y 300 $ desde 1 punto (plan anterior) | 36% | 33% | 27% |
| **Solo lo que falta, y 200 $ desde 1 punto** | **47%** | **44%** | **27%** |

Casi todos los premios serían de 50 o 70 $.

El nivel sale de los 20 premiados de noviembre: con el [gráfico diario](https://fundedfast.com/trading-competition/november-2026-winners) y la fórmula de entonces, el cálculo reproduce su orden exacto. El último que cobró tenía 0,65 puntos. En la simulación uso la fórmula nueva, que deja el listón en 0,75. No se sabe cuánta gente habrá en enero ni cómo jugará.

Se repite con `python prueba.py` (planes de riesgo fijo) y `python ajuste.py` (el plan nuevo). Necesitan numpy.

## Otros gratis

| Qué | Cuándo | Por qué va detrás |
|---|---|---|
| [NinjaTrader Arena](https://arena.ninjatrader.com): concursos de un día con futuros simulados | 4, 5, 8, 12 y 13 de enero | Paga dinero de verdad, 300 o 400 $ al primero, pero no he podido ver cuántos premios hay ni las reglas completas: salen al entrar con cuenta |
| [OneStopProp](https://onestopprop.com): cuenta de prueba de 100.000 $ | Cada mes | El premio útil es una cuenta de 25.000 $. Sumando ganar y luego cobrar sale entre un 10 y un 23%. Hay quejas de premios y retiradas no pagados: no les compres nada |
| [Blue Guardian](https://blueguardian.com) | Apuntarse antes del 1 de enero, 3:00 de Nueva York | Entre un 1,5 y un 3% de cobrar en 60 días |

## Descartados

- **GoChamp**, de GoCharting: su página dice que no hay concursos nuevos.
- **The Leap**, de TradingView: no encontré edición para enero.
- **Audacity Capital**: el premio es una cuenta de prueba, no dinero.
