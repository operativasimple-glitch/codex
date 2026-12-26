# La ruptura del oro

**Para operar a mano, swing, en velas de 4 horas.** De todo lo que he probado desde el 20 de enero de 2025, incluidos Power of Three y Judas Swing, es lo que mejor ha funcionado. El indicador `Oro_Indicador.mq5` te dice cuándo comprar, con qué stop, objetivo y tamaño. No opera por ti.

![El indicador en MetaTrader 5 con precios reales del oro, el 21 de agosto de 2026](oro.png)

**Cómo combinarla con el Nasdaq:** [oro y Nasdaq](oro-y-nasdaq.md). **Para operar la apertura de Nueva York:** [Tu estrategia](mi-estrategia.md).

**Lo primero, claro:**

- **Ahora mismo no toca comprar.** El 24 de diciembre de 2026 el oro cerró cerca de 3.647, por debajo de su media de 200 velas (3.752). La última señal fue el 3 de septiembre. Hasta que vuelva a subir, se practica con el pasado.
- **Son solo 68 operaciones, en dos años de oro muy alcista.** 60 fueron antes de abril de 2026. Puede dejar de funcionar.

## La regla

Horas centrales de EE. UU. Solo se compra.

1. **Mira a las 8:00, a las 12:00 y a las 20:00**, de domingo a las 20:00 a viernes a las 12:00. A esas horas acaba de cerrar una vela de 4 horas.
2. **Tendencia:** el precio está por encima de su media de 200 velas. Si no, no se hace nada.
3. **Ruptura:** desde la última vez que miraste, una vela ha cerrado por encima del máximo de las 20 anteriores, y el precio sigue por encima de ese máximo.
4. **Compra** a mercado en ese momento.
5. **Stop** a 1,5 ATR por debajo de la entrada (ATR de 20 velas). Suele ser un 1,1% del precio.
6. **Objetivo** al doble de esa distancia.
7. **No toques nada.** Sales en el stop o en el objetivo.
8. **Riesgo:** 1% por operación, y una sola a la vez.

## Qué ha hecho en este periodo

Con comisiones y swap aproximados. R es lo que arriesgas en cada operación.

| | 20 de enero de 2025 a 24 de diciembre de 2026 |
|---|---|
| Operaciones | 68 |
| Acierta | 51% |
| Media por operación | **+0,49R** |
| En 2025 | +0,44R |
| En 2026 | +0,60R |
| Quitando las 3 mejores | +0,42R |
| Peor caída | 5R |
| Peor racha | 4 pérdidas seguidas |
| Dura | la mitad, alrededor de 1 día; de media, 2,4 |

- **No sale igual cada mes.** Con el oro subiendo hubo de 3 a 8 operaciones al mes. En 6 de los 23 meses, ninguna; los tres últimos, seguidos.
- **Comprando al azar** con las mismas horas, media, stop y objetivo sale +0,14R. Esperar a la ruptura sí aporta.
- **La misma regla no gana en otros mercados:** plata 0,00R, Nasdaq +0,08R, S&P 500 −0,26R, Dow −0,34R. Es cosa del oro.
- **Vender al revés pierde:** −0,15R.

## Cuánto puede ser suerte

Probé unas 7.000 combinaciones de reglas y mercados. Entre tantas, alguna sale bonita por casualidad, así que hice esta prueba: coger las 100 mejores de 2025 en swing y ver qué hicieron en 2026. **Pasaron de ganar 0,53R a perder 0,10R.** Elegir solo por el resultado pasado no sirve.

Me quedo con esta por tres razones:

- Gana en los dos años, y también si cambias los números un poco (tabla de abajo).
- En oro a 4 horas ganó casi cualquier regla: la media de las 208 que probé fue +0,24R en 2025 y +0,16R en 2026. Lo que paga es la tendencia del oro.
- La misma idea en velas de un día gana desde 2001: +0,21R en 234 operaciones, aunque con años malos seguidos entre 2014 y 2018. Ojo: ahí, comprar al azar mientras el oro está sobre su media da +0,13R. **La mayor parte la pone la tendencia del oro, no la ruptura.**

**Cuenta con menos de la mitad**, unos +0,2R, y no con +0,49R.

## Perfeccionarla es no estropearla

| Media por operación | |
|---|---|
| **La regla tal cual** | **+0,49R** |
| Mirar solo a las 8:00 y a las 20:00 | +0,47R |
| Entrar 1 hora tarde | +0,41R |
| Entrar 2 horas tarde | +0,29R |
| Recoger a 1 vez el riesgo | +0,22R |
| Subir el stop a la entrada al ganar 1R | +0,34R |
| Stop más corto, a 1 ATR | +0,35R |
| No mirar la media de 200 | +0,31R |
| Objetivo a 3 veces el riesgo | +0,61R, pero con el doble de caída |
| Stop más largo, a 2 ATR | +0,53R |

**Los tres fallos caros:** recoger pronto, mover el stop a la entrada y llegar tarde. Las dos últimas filas no son una mejora clara: con 68 operaciones, esa diferencia es ruido.

## Power of Three y Judas Swing

Probados desde el 20 de enero de 2025 en 25 mercados (índices, oro, plata, petróleo, divisas y cripto), con velas de 1 hora y costes:

| Media por operación | Power of Three | Judas Swing |
|---|---|---|
| Índices de EE. UU. | −0,18R | +0,01R |
| Oro y plata | −0,19R | −0,03R |
| Petróleo | −0,20R | −0,13R |
| Euro y libra | −0,03R | −0,02R |
| Otros 14 pares de divisas | −0,20R | −0,16R |
| Bitcoin y Ether | −0,10R | −0,01R |
| Versiones por mercado | 72 | 100 |

**La mejor versión de Judas engaña.** Entre las 0:00 y las 5:00 de Nueva York, en euro y libra, dio +0,40R en 59 operaciones y ganó los dos años. La misma regla en otros 14 pares: −0,14R en 515 operaciones. Eso es suerte, no ventaja.

**Juntas y solo en el Nasdaq sale otra cosa:** [la guía aparte](nasdaq.md). Ha ganado los dos años, pero con prueba más débil que esta.

Quien los opera a ojo hace más que estas reglas. Esto solo dice que las reglas, por sí solas, no han ganado aquí.

## Para una cuenta de fondeo

Probabilidad de cobrar en la cuenta de 10.000 de FTMO, 1-Step, solo con esta regla y arriesgando 1,5%:

| | En 2 meses | En 6 meses | En 12 meses |
|---|---|---|---|
| Si sigue igual | 3% | 36% | 74% |
| **Si queda la mitad de la ventaja** | **2%** | **19%** | **47%** |
| Si todo fue suerte | 1% | 7% | 16% |

- **No es para cobrar rápido.** Y si el oro no sube, no hay operaciones.
- El primer cobro sería de unos 500 a 650 $ de media.
- Un tercio de las operaciones pasa el fin de semana abierta. En FTMO eso pide el tipo de cuenta [Swing](https://ftmo.oanda.com/faq/what-is-the-swing-account-type-and-how-does-it-work).
- **No pagues una cuenta con esto todavía.** Primero, 20 operaciones en demo.

## Instalar

1. Descarga [`Oro_Indicador.mq5`](https://github.com/operativasimple-glitch/codex/raw/claude/elegant-hypatia-4923p9/mt5/Oro_Indicador.mq5).
2. En MetaTrader: **Archivo → Abrir carpeta de datos → MQL5 → Indicators**, y copia ahí el archivo.
3. Ábrelo con doble clic y pulsa **F7** (en algunos Mac, **fn + F7**). Abajo debe decir `0 errors`.
4. Abre `XAUUSD` en **H4** (en la prueba gratis de FTMO, `XAUUSD.sim`) y arrastra `Oro_Indicador`.
5. Para que avise al iPhone, pon `InpPush` en `true` y tu MetaQuotes ID en **Herramientas → Opciones → Notificaciones**. El Mac tiene que estar encendido.

La línea dorada es la media de 200; la azul, el máximo que hay que romper; las verdes y rojas, las operaciones pasadas.

**Solo con el iPhone** también se puede: gráfico en H4, media móvil simple de 200, ATR de 20 y la regla de arriba a mano.

## Plan para enero

| Cuándo | Qué |
|---|---|
| Hasta el 10 de enero | Instálalo y repasa una a una las operaciones pasadas que dibuja: dónde rompió, dónde iba el stop, cuánto duró |
| Enero | **Ver → Probador de estrategias → Indicador**, en modo visual, oro en H4. Decide tú antes de mirar el panel. Haz 50 |
| Cuando el oro vuelva a estar sobre su media | Opera en demo todas las señales, 20 seguidas. Apunta cada una |
| Después de esas 20 | Si no te has saltado ninguna, hablamos de una cuenta barata |

**Cuándo dejarla:** si pierdes 10R desde tu mejor momento, para. En dos años como estos, con la ventaja intacta pasaría 7 de cada 100 veces; sin ventaja, 69 de cada 100.

## Comprobado

- El compilador de MetaEditor da 0 errores y 0 avisos.
- En un MetaTrader 5 real, con precios reales del oro, da las mismas 66 operaciones, una a una, que la prueba aparte ([`tests/oro.py`](tests/oro.py)).
- **No lo he probado en un Mac, ni con un bróker conectado, ni en el Probador de estrategias.** El tamaño en lotes, compruébalo la primera vez en demo.
- Los precios son del futuro del oro, corregidos para parecerse al `XAUUSD`. Con tu bróker alguna operación puede cambiar.
- La media necesita 200 velas, así que la prueba empieza de hecho a mediados de febrero de 2025.
- Las tablas de la regla, los cambios, los otros mercados, Power of Three y Judas salen de [`pruebas/oro.py`](pruebas/oro.py), que baja los precios y tarda menos de un minuto. Yahoo solo da los dos últimos años: más adelante el resultado cambiará un poco. La prueba de suerte y la de FTMO las hice aparte.
