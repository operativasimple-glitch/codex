# Swing con lectura ICT: sesgo, ruptura y FVG

**Para operar a mano, en velas de 4 horas, oro y Bitcoin.** Miras el gráfico tres veces al día, unos cinco minutos. El indicador `ICT_Indicador.mq5` te dice qué orden poner, con qué stop y tamaño, y cuándo subirlo. No opera por ti.

![El indicador con precios reales del oro, el 7 de agosto de 2026](ict.png)

**Hay otra que ha ido mejor desde enero de 2025 y es más sencilla:** la [ruptura del oro](oro.md).

**Lo primero, claro:** gana en el pasado, pero no es segura. Acierta 1 de cada 3 veces en Bitcoin y casi la mitad en oro, y vive de unas pocas operaciones muy grandes. Apréndela en demo antes de poner dinero.

## La regla

Horas centrales de EE. UU. Solo se compra.

1. **Mira a las 8:00, a las 16:00 y a las 20:00.** A esas horas acaba de cerrar una vela de 4 horas.
2. **Sesgo alcista:** el precio está por encima de su media de 200 velas. Si no, no se hace nada.
3. **Ruptura de estructura (BOS):** una vela cierra por encima del máximo de las 20 anteriores.
4. **FVG:** esa ruptura deja un hueco. El mínimo de la tercera vela queda por encima del máximo de la primera, y la que rompe es la segunda o la tercera.
5. **Orden:** compra limitada (*Buy Limit*) en el borde de arriba del hueco. Si en 2 días de mercado no entra, se quita. Si sale un hueco nuevo antes, se cambia por ese.
6. **Stop:** justo debajo del mínimo de la primera vela (0,1 ATR más abajo) y nunca a menos de medio ATR de la entrada. ATR de 20 velas.
7. **Sin objetivo.** Cada vez que miras, el stop sube a 3 ATR por debajo del cierre más alto desde que entraste. Nunca baja. Sales cuando salta.
8. **Riesgo:** 1% por operación, y una sola por mercado.

## Qué esperar

Con comisiones y swap aproximados. R es lo que arriesgas en cada operación.

| | Bitcoin, 2016 a 2026 | Oro, 2025 y 2026 |
|---|---|---|
| Operaciones | 21 al año | 19 al año |
| Acierta | 33% | 46% |
| Media por operación | +0,52R | +0,59R |
| **Desde 2021** | **+0,27R** | |
| Quitando las 3 mejores | +0,26R | **−0,11R** |
| Peor caída | 13R | 9R |
| Peor racha | 13 pérdidas seguidas | 5 |
| Dura | unos 2 días | unos 3 días |

- **Son unas 3 o 4 operaciones al mes** entre los dos mercados, no una al día.
- **En Bitcoin, casi todo se ganó entre 2016 y 2020.** Desde entonces deja unos 5R al año: con 1% de riesgo, un 5%.
- **En oro son solo 28 operaciones** en dos años de subida fuerte, y tres de ellas hicieron toda la ganancia. Es poco para fiarse.
- **El FVG no es lo que gana.** Entrando al azar con el mismo sesgo y las mismas salidas sale +0,25R en Bitcoin y +0,54R en oro. Lo que paga es ir a favor de la tendencia y dejar correr. El FVG sirve para tener una entrada clara y un stop con sentido.

## Lo que la estropea

| Media por operación | Bitcoin | Oro |
|---|---|---|
| **La regla tal cual** | **+0,52R** | **+0,59R** |
| Recoger a 2 veces el riesgo | +0,10R | +0,19R |
| Recoger a 3 veces el riesgo | +0,15R | +0,44R |
| Seguir más cerca, a 2 ATR | +0,20R | +0,46R |
| Subir el stop a la entrada al ganar 1R | +0,51R | +0,61R |
| Entrar en la ruptura, sin esperar al FVG | +0,41R | +0,62R |

**El fallo caro es recoger pronto.** Subir el stop a la entrada no cambia nada: hazlo si te da tranquilidad.

## Y el day trading con ICT

Lo he probado en la bolsa de EE. UU. con velas de 5 y 15 minutos desde 2008, y **no lo recomiendo con dinero**:

| Primer FVG de la mañana, a favor de la tendencia | 2008 a 2017 | 2018 a 2026 |
|---|---|---|
| Velas de 5 minutos | +0,02R | 0,00R |
| Velas de 15 minutos | +0,12R | +0,02R |

**Cuidado con las pruebas que veas por ahí.** Mi primera versión daba +0,13R y +0,17R, positiva casi todos los años. Era un fallo: con dos huecos en la misma mañana, la prueba elegía el segundo sabiendo ya que el primero no se iba a llenar. Decidiendo como en directo, la ventaja casi desaparece.

Tampoco ganan, con reglas fijas: Order Block, OTE, Turtle Soup, barrida de liquidez con cambio de estructura, Power of Three, Judas Swing y Midnight Open. Eso no prueba que nadie gane con ICT; prueba que las reglas solas no bastan.

## Para una cuenta de fondeo

**No sube de forma fiable la probabilidad de cobrar.** Probabilidad de cobrar en 12 meses en FTMO, con la mitad de la ventaja y con toda:

| Empezando… | Solo las noches del bot, 1-Step | Noches y este swing al 1%, 2-Step |
|---|---|---|
| entre 2016 y 2024 | 23% a 46% | 43% a 61% |
| entre 2021 y 2024 | 25% a 41% | 19% a 40% |

En los años buenos de Bitcoin ayudaba mucho; en los recientes, nada. **El examen, con el bot; esto, en demo** hasta que lo domines.

- Este swing deja operaciones abiertas el fin de semana. En FTMO eso pide el tipo de cuenta [Swing](https://ftmo.oanda.com/faq/what-is-the-swing-account-type-and-how-does-it-work).
- El bot, si llega a su freno, cierra también lo que hayas abierto tú.

## Instalar

1. Descarga [`ICT_Indicador.mq5`](https://github.com/operativasimple-glitch/codex/raw/claude/elegant-hypatia-4923p9/mt5/ICT_Indicador.mq5).
2. En MetaTrader: **Archivo → Abrir carpeta de datos → MQL5 → Indicators**, y copia ahí el archivo.
3. Ábrelo con doble clic y pulsa **F7** (en algunos Mac, **fn + F7**). Abajo debe decir `0 errors`.
4. Abre `XAUUSD` y `BTCUSD` en **H4** (en la prueba gratis de FTMO llevan `.sim` al final) y arrastra `ICT_Indicador` a los dos.
5. Para que avise al iPhone, pon `InpPush` en `true` y tu MetaQuotes ID en **Herramientas → Opciones → Notificaciones**. El Mac tiene que estar encendido.

La banda azul es el FVG; la línea de puntos de encima, la ruptura; la verde o roja, la operación. El resumen del panel cuenta el spread, pero no el swap.

**Solo con el iPhone** también se puede: gráfico en H4, media móvil simple de 200 y ATR de 20, y la regla de arriba a mano.

## Practicar rápido

A 3 o 4 operaciones al mes se aprende despacio. El **Probador de estrategias** de MetaTrader reproduce el pasado, gratis:

1. **Ver → Probador de estrategias → Indicador**, elige `ICT_Indicador`, oro o Bitcoin, H4, y marca el modo visual.
2. Para cada vez que haya ruptura, decide tú la orden y el stop **antes** de mirar el panel.
3. Haz 50. Apunta en cada una si coincidiste con el panel y cuántos R sacó.

**Para pasar a dinero:** 50 en el probador y 10 seguidas en demo sin saltarte la regla. No mires si ganaste: con un tercio de aciertos, 10 operaciones no dicen nada.

## Comprobado

- El compilador de MetaEditor da 0 errores y 0 avisos.
- En un MetaTrader 5 real, con precios reales del oro, da las mismas operaciones que la prueba aparte ([`tests/ict.py`](tests/ict.py)), que también lo compara en seis mercados inventados.
- **No lo he probado en un Mac, ni con un bróker conectado, ni en el Probador de estrategias.** El tamaño en lotes, compruébalo la primera vez en demo.
- Los números salen de [`pruebas/ict.py`](pruebas/ict.py), que baja los precios y tarda alrededor de un minuto.
