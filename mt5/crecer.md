# Plan para crecer: de una cuenta a varias

**Se puede crecer, pero no cobrar todos los meses.** Con una cuenta se cobra 1 o 2 meses al año, y con cuatro, 2 o 3. Cuando llega, el cobro es grande. Para tener un sueldo mensual hay que guardar los cobros y repartirlos.

Todo sale de cuentas simuladas con noches reales de 2006 a 2026. No es una promesa.

## La estrategia

Las dos operaciones de noche que mejor han aguantado, sin nada más. Horas centrales de EE. UU.:

| | Compra a las 17:05 si… | Stop | Cierra |
|---|---|---|---|
| **Nasdaq** | la sesión cerró en el 30% más bajo de su recorrido | 1 movimiento diario normal | 8:25 |
| **Oro** | subió más de 1,5 movimientos normales en 5 días, o está a menos del 1% de su máximo de 55 días | **2** movimientos normales | 8:25 |

- **Riesgo:** 1,5% por operación. Si salen las dos la misma noche, 1,25% cada una: FTMO no deja perder más de un 3% al día.
- **Empieza solo con el Nasdaq** en la demo de enero ([guía](a-mano.md)). El oro se añade cuando el Nasdaq ya te salga sin pensar.
- **Con el oro, el stop ancho importa.** Con velas de una hora de 2025 y 2026, a 1 movimiento normal saltaba el 25% de las noches y dejaba +0,06; a 2 salta el 4% y deja +0,16. Lo elegí mirando esos mismos meses, así que cuenta con algo menos.

## Los pasos

| Paso | Cuesta | Para pasar al siguiente |
|---|---|---|
| 0. Demo de FTMO con OANDA | 0 $ | 20 señales cumpliendo la regla |
| 1. [Reto Starter de Topstep](README.md#el-reto-de-10--de-topstep) | 10 $ | Cobrar los 100 $: 42% a 51% en 60 días. Si puedes ahorrar 89 $ por tu cuenta, sáltatelo |
| 2. FTMO 1-Step de 10.000 | 89 $ | Primer cobro, de unos 360 $ de media |
| 3. FTMO de 25.000 y luego de 50.000 | 229 $ y 359 $ | Pagarlas con cobros, nunca con dinero tuyo |
| 4. FTMO de 100.000, hasta cuatro | 579 $ cada una | Es el tope: [400.000 $ por persona](https://ftmo.oanda.com/faq/how-many-accounts-can-i-have/) |

**La regla del bote:** de cada cobro, la mitad se guarda y la otra mitad compra la cuenta más grande que alcance. Si una cuenta se pierde, se recompra con el bote.

Precios leídos en [FTMO con OANDA](https://ftmo.oanda.com/) el 26/12/2026. FTMO publica también el cobro medio de sus traders en todo el mundo: 587 $ con la cuenta de 10.000 y 5.246 $ con la de 100.000. Son solo los que cobran.

## Cuánto deja cada cuenta

Media al mes, ya descontadas las recompras. El número bajo supone que queda la mitad de la ventaja medida; el alto, toda:

| Cuentas | Media al mes | Meses al año con cobro | Un año normal | Un año malo (1 de cada 10) |
|---|---|---|---|---|
| 1 de 10.000 | 31 a 69 $ | 1 a 2 | 84 a 783 $ | −89 $ |
| 1 de 25.000 | 78 a 173 $ | 1 a 2 | 205 a 1.956 $ | −229 $ |
| 1 de 50.000 | 159 a 348 $ | 1 a 2 | 488 a 3.927 $ | −359 $ |
| 1 de 100.000 | 324 a 698 $ | 1 a 2 | 1.073 a 7.866 $ | −579 $ |
| **4 de 100.000** | **1.321 a 2.823 $** | 2 a 3 | 7.165 a 31.820 $ | −2.316 a 0 $ |

Si la ventaja desapareciera, un año normal acabaría en pérdida. Las cuatro cuentas hacen lo mismo, así que ganan y pierden a la vez.

## Cuánto se tarda

Empezando con 89 $ y una cuenta de 10.000:

| | Ha cobrado alguna vez | Se quedó sin cuenta ni dinero | Tiene 100.000 o más fondeados |
|---|---|---|---|
| 6 meses | 7% a 13% | 3% a 8% | 0% |
| 12 meses | 23% a 44% | 12% a 27% | 0% |
| 24 meses | 43% a 73% | 20% a 46% | 1% a 4% |
| 36 meses | 49% a 78% | 22% a 53% | 4% a 12% |

**Con dinero para un segundo intento** (178 $), cobrar alguna vez en 36 meses sube a entre el 68% y el 93%. Es lo que más ayuda.

**Otra forma de verlo**, con las fechas en su orden y otro programa: de 478 inicios entre 2006 y 2024, cobró en 12 meses el 34% y en 24 el 78%. Con velas reales de una hora, empezando cada lunes de 2025, en 6 meses el 73% de 49. Ese periodo ha sido mejor de lo normal.

**¿Más rápido?** El [bot completo](README.md#si-vives-en-ee-uu) añade una operación de día: cobra en 6 meses entre el 16% y el 36% de las veces, y en 12 meses entre el 30% y el 58%. Su operación de día solo está comprobada en 2025 y 2026. Lo que más sube la probabilidad es tener, en otra cuenta, [la estrategia a mano](mi-estrategia.md).

## Otras cuentas que he comparado

Probabilidad de cobrar al menos una vez por cada cuenta comprada, sin ventaja y con toda, en un cálculo aparte. Arriesgan más que el plan de arriba, porque en Topstep hay 90 días para aprobar:

| Cuenta | Precio | Cobra |
|---|---|---|
| **FTMO de 10.000** | 89 $ | **11% a 58%** |
| [Topstep de límite fijo](https://help.topstep.com/en/articles/15520357-topstep-labs), 25.000 | 75 $ | 1% a 8% |
| La misma, 50.000 | 149 $ | 3% a 22% |
| La misma, 100.000 | 199 $ | 4% a 26% |

FTMO gana porque no tiene plazo y pide ganar lo mismo que deja perder; Topstep pide el doble. La de 100.000 de Topstep puede servir más adelante para no depender de una sola firma.

**¿Y añadiendo el [swing ICT](ict.md) a mano?** Desde 2016 habría subido la probabilidad de cobrar en 12 meses, pero empezando entre 2021 y 2024 no cambia nada. Por eso el plan sigue siendo solo las noches.

**¿Y la [ruptura del oro](oro.md)?** Desde enero de 2025 ha ido mejor que las noches, pero son 68 operaciones y todas con el oro en tendencia alcista. De momento, en demo.

## Lo que hay que saber

- **Para cobrar en FTMO** piden el [formulario fiscal W-9 y una cuenta bancaria de EE. UU.](https://ftmo.oanda.com/faq/how-do-i-withdraw-my-reward/) a tu nombre. Míralo antes de pagar.
- **El mejor día no puede pasar del 50% de la ganancia**, ni para aprobar ni para cobrar.
- **Los cobros son ingresos** y se declaran. Guarda una parte.
- **Sin incluir:** saltos de precio en fin de semana más allá del stop, ni cerrar antes de una noticia de las 7:30.
- **Más cuentas no arreglan una estrategia que falla.** Si tras 40 señales pierdes más de 4 veces lo que arriesgas en una, para y revisa: con la ventaja intacta eso pasa 2 de cada 100 veces.

Se repite con [`pruebas/crecer.py`](pruebas/crecer.py), que baja los precios y tarda menos de un minuto.
