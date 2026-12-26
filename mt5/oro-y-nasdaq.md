# Otra opción a mano: oro y Nasdaq a las 6:00

**No es la estrategia principal.** Esa es [la apertura de Nueva York](mi-estrategia.md). Esta queda guardada por si algún día puedes mirar el mercado a las 6:00.

**Esto lo operas tú, en tu propia cuenta. El [bot](README.md) va aparte, en otra cuenta y con otras reglas.** Son dos operaciones que se vigilan en cuatro momentos del día, sin estar delante de la pantalla.

**Lo primero, claro:**

- **No sirve para cobrar en 60 días:** entre un 1% y un 3%. Está hecha para cobrar en 6 a 12 meses.
- Las reglas las elegí mirando los mismos dos años en que las he probado. Por eso doy también los números con mucha menos ventaja y sin ninguna.
- **Empieza en demo.** El oro ahora está bajo su media y no da señales; el Nasdaq sí.

## Tu día

Horas centrales de EE. UU. (la de Chicago). Encaja con tener ocupado de 10:00 a 17:00.

| Hora | Qué haces | Cuánto tardas |
|---|---|---|
| **6:00** | Nasdaq en H1: miras `Judas_Indicador`. Si dice «compra» o «vende», entras con el stop puesto | 5 minutos |
| **8:00** | Oro en H4: miras `Oro_Indicador`. Si dice «compra», entras con stop y objetivo puestos | 5 minutos |
| **14:00** | Si el Nasdaq sigue abierto, lo cierras. Se puede desde el iPhone | 1 minuto |
| **20:00** | Oro otra vez | 5 minutos |

- **¿Las 6:00 es muy pronto?** Puedes entrar hasta las 7:00 si el panel ya daba la señal a las 6:00. Sale igual: +0,60R.
- La mayoría de los días no hay nada que hacer. Son unas **6 operaciones al mes** entre las dos.
- El viernes a las 20:00 no se mira: el mercado está cerrado. El domingo a las 20:00, sí.

## Las dos operaciones

| | Oro, la base | Nasdaq, el complemento |
|---|---|---|
| Idea | Rompe el máximo de 20 velas de 4 horas y está sobre su media de 200 | Judas y Power of Three: barre un lado de Asia, vuelve y cruza la apertura de medianoche |
| Dirección | Solo compra | Compra o vende |
| Stop | 1,5 ATR | El extremo de la barrida |
| Salida | El doble del riesgo | A las 14:00 |
| Dura | De 1 a 3 días | El mismo día |
| **Riesgo** | **1,25% de la cuenta** | **0,5% de la cuenta** |
| Guía | [oro.md](oro.md) | [nasdaq.md](nasdaq.md) |

**Por qué las dos.** El oro gana cuando sube con fuerza y se queda callado cuando no: desde abril de 2026 solo ha dado 7 operaciones. El Nasdaq da de 1 a 5 al mes, también cuando el oro está parado. Y si el Nasdaq resulta ser solo suerte, con medio punto de riesgo apenas te resta.

## Qué ha hecho desde el 20 de enero de 2025

Con este horario, comisiones y swap aproximados. R es lo que arriesgas en cada operación.

| | Oro, a las 8:00 y a las 20:00 | Nasdaq, de 6:00 a 14:00 |
|---|---|---|
| Operaciones | 65 | 79 |
| Acierta | 51% | 53% |
| Media | +0,47R | +0,57R |
| En 2025 | +0,41R | +0,43R |
| En 2026 | +0,61R | +0,70R |

Las dos juntas, con el riesgo de arriba: **16 de 24 meses en verde**, y la peor caída, un 5,6% de la cuenta. Más de la mitad de la ganancia sale de cuatro meses en que el oro voló: septiembre y octubre de 2025, y enero y febrero de 2026.

**No cuentes con repetirlo.** Para el futuro uso +0,18R en el oro y +0,2R en el Nasdaq. En velas de un día, la regla del oro ha dado +0,17R de media desde el año 2000.

## Cuánto puede cobrar

Cuenta FTMO 1-Step de 10.000 (89 $), probabilidad de cobrar al menos una vez:

| | 2 meses | 3 meses | 6 meses | 12 meses |
|---|---|---|---|---|
| Si sigue como estos dos años | 3% | 14% | 59% | 93% |
| **Con lo que espero de verdad** | **1%** | **3%** | **17%** | **46%** |
| Si el Nasdaq es pura suerte | 0% | 2% | 12% | 34% |
| Si las dos son suerte | 0% | 1% | 4% | 14% |
| *Solo con el oro, lo que espero* | *0%* | *1%* | *10%* | *33%* |

El primer cobro sería de unos 400 $ de media.

**Con el bot en otra cuenta**, cobrar al menos una de las dos (178 $ en total):

| | 2 meses | 3 meses | 6 meses | 12 meses |
|---|---|---|---|---|
| Si todo sigue igual | 6% | 23% | 73% | 96% |
| **Con lo que espero de verdad** | **2%** | **8%** | **33%** | **60%** |
| Sin ninguna ventaja | 1% | 3% | 11% | 22% |

Tenerlas separadas ayuda: cuando una va mal, la otra no se entera.

**Para cobrar en 60 días**, lo mejor que hay sigue siendo el [reto de 10 $ de Topstep](README.md#el-reto-de-10--de-topstep): entre un 42% y un 51%.

## Reglas para no estropearla

1. **Una operación de cada a la vez.** Nada de repetir después de perder.
2. **No muevas el stop ni recojas antes.** En el oro, recoger a 1 vez el riesgo baja de +0,49R a +0,22R.
3. **Si no estabas a la hora, no persigas.** El oro, hasta 1 hora tarde. El Nasdaq, hasta las 7:00.
4. **No arriesgues más.** Con el oro al 2%, la peor caída que ya ha tenido (5R) te habría dejado sin cuenta.
5. **Para si pierdes 10R** en una de las dos desde su mejor momento.

## Qué he probado y no añade nada

- **Operar de 8:00 a 10:00**, con la apertura de Nueva York: 56 versiones con velas de 1 hora en el Nasdaq. De media, −0,07R. Con velas de 5 minutos sí sale una, en el S&P 500: [la apertura](mi-estrategia.md).
- **Mirar el oro también a las 12:00:** +0,49R en vez de +0,47R. No compensa.
- **Oro en velas de 2 horas**, para tener más señales: mirando a las 8:00 y a las 20:00, −0,09R.
- **Una segunda compra** cuando la primera va ganando: +0,45R. Más riesgo a la vez, sin mejorar.
- **La misma ruptura en otros 10 mercados:** solo el Nasdaq pasa de +0,1R.

## Qué ajustar en los indicadores

| Indicador | Ajuste | Valor |
|---|---|---|
| `Judas_Indicador` | Hora a la que cierras (`InpCierre`) | 14 |
| `Judas_Indicador` | Riesgo por operación (`InpRiesgo`) | 0.5 |
| `Oro_Indicador` | Segunda hora (`InpHora2`) | 8 |
| `Oro_Indicador` | Riesgo por operación (`InpRiesgo`) | 1.25 |
| Los dos | Avisar en el móvil (`InpPush`) | true |

El Mac tiene que estar encendido para que avisen. El tamaño en lotes te lo dice el panel.

## Tipo de cuenta

- En una cuenta FTMO ya fondeada, la normal **no deja pasar el fin de semana** ni ejecutar órdenes 2 minutos antes o después de las noticias. La de tipo [Swing](https://ftmo.oanda.com/faq/what-is-the-swing-account-type-and-how-does-it-work) sí. Durante el examen no hay ninguna de las dos restricciones.
- Esa página dice que la Swing existe también en la 1-Step, pero [la tabla de cuentas](https://ftmo.oanda.com/comparison-table/) solo la pone en la 2-Step. **Pregúntalo antes de pagar:** no se puede cambiar después.
- Si solo hubiera normal, cierra el oro el viernes: la media baja de +0,49R a +0,35R.

## Enero

| Cuándo | Qué |
|---|---|
| Hasta el 10 | Instala los dos indicadores en la prueba gratis de FTMO y ponles los ajustes de arriba |
| Enero | Practica con el pasado: **Ver → Probador de estrategias → Indicador**, en modo visual. Decide tú antes de mirar el panel. Haz 40 |
| Desde el 11 | A la vez, opera en demo todas las señales, con el riesgo de la tabla. Apunta cada una: hora, precio, stop y resultado |
| Con 10 en demo sin saltarte ninguna | Si ya tienes los 89 $, hablamos de la cuenta. Con el oro parado, puede tardar 2 o 3 meses |

Con 10 operaciones no se sabe si la estrategia gana. Lo que se ve es si **tú** la cumples.

## De dónde salen los números

- Las probabilidades, de [`pruebas/cuentas.py`](pruebas/cuentas.py): simula la cuenta hora a hora con los días reales barajados, el límite diario del 3%, el total del 10% y la regla del mejor día. Un segundo cálculo, hecho aparte y día a día, da lo mismo para las dos juntas, con 5 puntos arriba o abajo.
- Están hechas cerrando el Nasdaq a las 15:00 y mirando el oro tres veces, que sale casi igual. Cuentan con una cuenta Swing y no incluyen el redondeo de los lotes: con 10.000 $, en el oro puede cambiar algo el riesgo.
- Los precios son de futuros. Con tu bróker alguna operación puede cambiar.
