# Concursos gratis

1. [**Trading.com**](practica.md): cada mes, solo para Estados Unidos. Empieza por este.
2. **FundedFast**, enero de 2027: es el resto de esta página.
3. [Otros](#otros-gratis), con menos valor.

# FundedFast, enero de 2027

**Las horas de esta guía son de Nueva York.** En hora central es una menos: el oro se opera a las 7:00. La [terminal](https://operativasimple-glitch.github.io/codex/) ya las da en hora central.

Cuenta virtual de 100.000 $ durante un mes. Los 20 primeros cobran dinero real: 500, 250, 175, 125 y 100 $ los cinco primeros, 70 $ del 6.º al 10.º y 50 $ del 11.º al 20.º. Leído el 25 de diciembre de 2026 en las [reglas oficiales](https://app.fundedfast.com/legal/rules) y en la [página del concurso](https://fundedfast.com/trading-competition).

## Lo que hay que saber

- **Gratis**, para mayores de 18. Estados Unidos no está en su [lista de países excluidos](https://app.fundedfast.com/legal/terms). Miran el país del perfil y el de la conexión con la que te apuntas.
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

La [terminal](../terminal/README.md) hace las cuentas: escribe lo ganado o perdido cada día y te da la orden.

1. **Ahora: crear la cuenta y entrar en la ronda de práctica.** Es gratis, no da premios y tiene las mismas reglas.
2. **Entrar en el concurso el viernes 22 de enero.** Quedan 14 días y bastan 9 operados, con 3 de los 5 últimos. El lunes 25 es el último día para entrar.
3. **Arriesgar 1.980 $ en oro, a las 8:00 de Nueva York, en dos entradas de 990 $** con el mismo stop y el mismo objetivo. La ganancia buscada es justo la que falta para 0,95 puntos: el primer día, 1.200 $ entre las dos. Si se pierde, la app para la cuenta hasta el día siguiente. No elimina.
4. **Al llegar a la meta, días pequeños:** una entrada con 170 $ de riesgo, durante una hora, hasta completar los días que faltan.
5. **El martes 2 de febrero, mirar la clasificación** y escribir en la terminal los puntos del puesto 20. Si ha subido, la terminal vuelve a pedir una operación grande.
6. Cerrar siempre antes de las 16:00, cuando se cuenta el día. El 10 de febrero, antes de las 15:00.

**Por qué mejora.** Sin saber hacia dónde irá el precio, arriesgar 2.000 $ para ganar 1.200 $ sale bien unas 6 de cada 10 veces, y arriesgar lo mismo para ganar 2.000 $, 5 de cada 10. Todo consiste en necesitar poco: entrar tarde pide menos días operados, y con menos días hace falta menos ganancia para los mismos puntos.

Arriesgar tanto tiene sentido aquí porque el dinero es virtual y no se debe nada al perder. **Con dinero propio, no.**

## Qué esperar

12.000 concursos simulados por casilla, con precios reales del oro desde el 20 de enero de 2025, a cara o cruz y con costes:

| Plan | Nivel de noviembre | Si sube un 25% | Si sube un 50% | El doble |
|---|---|---|---|---|
| **Este, entrando el 22 de enero** | **68%** | **58%** | **47%** | **28%** |
| Este, entrando el primer día | 65% | 58% | 45% | 26% |
| Este, con el doble de coste | 66% | 55% | 43% | 26% |
| Este, sin mirar el puesto 20 | 65% | 63% | 7% | 0% |
| El anterior: 1.500 $, 14 días, meta de 1 punto | 47% | 45% | 27% | 6% |

Casi todos los premios serían de 50 o 70 $: de media, unos 30 $ por concurso contando los que no cobran.

El nivel sale de los 20 premiados de noviembre: con el [gráfico diario](https://fundedfast.com/trading-competition/november-2026-winners) y la fórmula de entonces, el cálculo reproduce su orden exacto. El último que cobró tenía 0,65 puntos. En la simulación uso la fórmula nueva, que deja el listón en 0,75. No se sabe cuánta gente habrá en enero ni cómo jugará. Si muchos hacen esto mismo, el listón subirá.

**Lo que no funcionó: adivinar el oro.** Probé cuatro métodos que aprenden solo del pasado con lo que hacen antes otros siete mercados (euro, plata, bonos, Nasdaq, petróleo, yen y S&P 500). El mejor acierta la dirección el 53% de 314 días y no se distingue del azar. Antes probé cuatro reglas en oro, euro y plata, con el mismo resultado.

Se repite con `python metodo.py` (plan nuevo), `python ajuste.py` (el anterior) y `python prueba.py` (riesgo fijo). Necesitan numpy.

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
