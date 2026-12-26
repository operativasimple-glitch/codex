# Judas y Power of Three en el Nasdaq

**Para operar a mano, dentro del día, con una sola decisión a las 6:00 de la mañana (hora central).** El indicador `Judas_Indicador.mq5` dibuja el rango de Asia y la apertura de medianoche, y te dice si se compra, se vende o no se hace nada. No opera por ti.

![El indicador en MetaTrader 5 con precios reales del Nasdaq, el 11 de diciembre de 2026 a las 6:00](nasdaq.png)

**Cómo combinarla con el oro:** [oro y Nasdaq](oro-y-nasdaq.md). **Para operar la apertura de Nueva York:** [Tu estrategia](mi-estrategia.md).

**Lo primero, claro:**

- **Power of Three solo pierde en el Nasdaq.** Judas solo queda casi en cero. Juntas sí han ganado desde enero de 2025.
- **La prueba es débil:** 79 operaciones, y la regla la elegí mirando esos mismos meses. Cuenta con un tercio de lo que verás abajo.
- **Noviembre y diciembre de 2026 van en negativo** (−3,3R en 7 operaciones).
- **Con el horario nuevo del Nasdaq, desde el 6 de diciembre, solo ha habido una operación** (+0,2R). Aún no se puede saber si le sienta bien.
- **Solo demo por ahora.**

## La idea

1. **Acumulación:** durante la noche de Asia el precio se queda en un rango.
2. **Manipulación (el Judas):** después de la medianoche de Nueva York barre un lado de ese rango y engaña.
3. **Distribución:** vuelve, cruza la apertura de medianoche y se va hacia el otro lado. Ahí se entra.

## La regla

Horas centrales de EE. UU. Gráfico de 1 hora.

1. **Asia:** marca el máximo y el mínimo de 19:00 a 23:00.
2. **Medianoche de Nueva York:** marca el precio de apertura de las 23:00.
3. **Barrida:** después de las 23:00, el precio se sale de Asia por un lado y se aleja de la línea de las 23:00 al menos 0,1 ATR (ATR diario de 14 días).
4. **Vuelta:** una vela de 1 hora cierra al otro lado de la línea de las 23:00.
5. **A las 6:00 miras.** Entras a mercado solo si ya pasó todo eso, el precio sigue al lado bueno de la línea y no ha tocado el stop:
   - Barrió **por abajo** y volvió arriba: **compra**.
   - Barrió **por arriba** y volvió abajo: **vende**.
   - Si barrió los dos lados antes de volver, **nada**.
6. **Stop** en el extremo de la barrida. Suele estar a unos 145 puntos.
7. **Sin objetivo.** Cierra a las 15:00 si no ha saltado el stop. Si a esa hora no puedes, a las 14:00 sale casi igual: pon `InpCierre` en 14 y te avisará entonces.
8. **Riesgo:** 1% por operación.

Hay señal **una vez cada 6 días** de mercado, más o menos: 3 o 4 al mes.

## Qué ha hecho en este periodo

Con comisión y spread aproximados. R es lo que arriesgas en cada operación.

| | 20 de enero de 2025 a 23 de diciembre de 2026 |
|---|---|
| Operaciones | 79 |
| Acierta | 51% |
| Media por operación | **+0,59R** |
| En 2025 | +0,50R |
| En 2026 | +0,67R |
| Quitando las 3 mejores | +0,39R |
| Compras / ventas | +0,47R / +0,79R |
| Peor caída | 5R |
| Peor racha | 5 pérdidas seguidas |
| Meses en positivo | 16 de 24 |

## Por separado y juntas

| Media por operación en el Nasdaq | | Ganan los dos años |
|---|---|---|
| Power of Three clásico, 42 versiones | −0,24R | ninguna |
| Judas Swing solo, 58 versiones | +0,05R | 33% |
| Juntas, entrando en cada señal a cualquier hora | +0,28R en 184 | sí |
| **Juntas, mirando solo a las 6:00** | **+0,59R en 79** | sí |
| Seguir la línea de las 23:00 sin manipulación | −0,06R en 360 | no |

La última fila importa: ponerse del lado de la línea sin que haya habido engaño no gana nada. **Lo que aporta es la barrida.**

## Cuánto puede ser suerte

- **Probé las 278 versiones parecidas** (otra hora de mirar, otro inicio de Asia, otra distancia, con y sin objetivo). Ganan el 93%. De media, +0,25R en 2025 y +0,18R en 2026.
- **Las 10 mejores de 2025 hicieron +1,02R ese año y solo +0,13R en 2026.** Elegir la más bonita no sirve.
- **El azar daría una igual de buena el 14% de las veces**, y eso sin contar las miles que descarté antes. Lo normal es pedir menos del 5%. No llega.
- **En los otros índices gana menos:** S&P 500 +0,21R, Dow +0,23R, Russell +0,01R. Los tres juntos, +0,30R en 2025 y −0,01R en 2026.
- **No funciona en otros mercados.** Una versión parecida, entrando en cada señal, pierde en oro, plata y petróleo, y en el euro desde 2020.

**Cuenta con unos +0,2R por operación**, no con +0,59R.

## Perfeccionarla es no estropearla

| Media por operación en el Nasdaq | |
|---|---|
| **La regla tal cual** | **+0,59R** |
| Entrar una hora tarde, a las 7:00 | +0,60R |
| Mirar a las 4:00 o a las 5:00 | +0,54R |
| Mirar a las 7:00 | +0,43R |
| Mirar a las 8:00 | +0,11R |
| Mirar a las 9:00 | +0,15R |
| Mirar a las 10:00 | +0,06R |
| Objetivo a 1 vez el riesgo | +0,15R |
| Objetivo a 2 veces | +0,42R |
| Objetivo a 3 veces | +0,45R |
| Cerrar a las 14:00 | +0,57R |
| Cerrar a las 11:00 | +0,46R |
| Subir el stop a la entrada al ganar 1R | +0,59R |
| Costes el triple | +0,55R |

**Los dos fallos caros:** recoger pronto y buscar señales nuevas después de las 7:00. Llegar tarde a una señal que ya estaba a las 6:00 no hace daño.

## Para una cuenta de fondeo

Probabilidad de cobrar en FTMO, 1-Step, solo con esta regla y arriesgando 1%:

| | En 2 meses | En 6 meses | En 12 meses |
|---|---|---|---|
| Si sigue igual | menos del 1% | 21% | 66% |
| **Si queda un tercio de la ventaja** | **menos del 1%** | **6%** | **23%** |
| Si todo fue suerte | menos del 1% | 3% | 9% |

- **No sirve para cobrar en 60 días.** Tiene pocas operaciones al mes.
- Se cierra el mismo día, así que no paga noches ni fines de semana.
- A las 7:30 salen muchas noticias de EE. UU. con la operación abierta. En una cuenta ya fondeada, mira antes la regla de noticias de la firma.

## Frente a las otras

| Desde enero de 2025 | Estilo | Operaciones | Media | Ahora mismo |
|---|---|---|---|---|
| [Ruptura del oro](oro.md) | Swing, 1 a 3 días | 68 | +0,49R | Sin señales: el oro está bajo su media |
| **Judas en el Nasdaq** | Dentro del día | 79 | +0,59R | Da señales, pero los dos últimos meses pierde |
| Rotura del bot en el Nasdaq ([README](README.md)) | Dentro del día, de 10:00 a 13:00 | 192 | +0,14R | Da señales |

La del oro tiene más respaldo, porque la misma idea en velas de un día gana desde 2001. Esta no se puede comprobar antes de 2025: no hay precios nocturnos gratis más antiguos.

## Instalar

1. Descarga [`Judas_Indicador.mq5`](https://github.com/operativasimple-glitch/codex/raw/claude/elegant-hypatia-4923p9/mt5/Judas_Indicador.mq5).
2. En MetaTrader: **Archivo → Abrir carpeta de datos → MQL5 → Indicators**, y copia ahí el archivo.
3. Ábrelo con doble clic y pulsa **F7** (en algunos Mac, **fn + F7**). Abajo debe decir `0 errors`.
4. Abre el Nasdaq (`US100`, `NAS100` o parecido) en **H1** y arrastra `Judas_Indicador`.
5. Para que avise al iPhone, pon `InpPush` en `true` y tu MetaQuotes ID en **Herramientas → Opciones → Notificaciones**. El Mac tiene que estar encendido a las 6:00.

La caja azul es Asia; la línea dorada, la apertura de medianoche de Nueva York; las líneas verdes y rojas, las operaciones pasadas. El panel ya habla en hora central.

**Solo con el iPhone** también se puede: gráfico en H1, una línea en el precio de las 23:00 y otras dos en el máximo y el mínimo de 19:00 a 23:00. Ojo con el reloj del gráfico: en muchos brókers va 8 horas por delante de la tuya. Ahí Asia va de 3:00 a 7:00, la línea es la apertura de las 7:00, se mira a las 14:00 y se cierra a las 23:00.

## Plan para enero

| Cuándo | Qué |
|---|---|
| Hasta el 10 de enero | Instálalo y repasa una a una las operaciones pasadas que dibuja: qué lado barrió, cuándo volvió, dónde iba el stop |
| Enero | **Ver → Probador de estrategias → Indicador**, en modo visual, Nasdaq en H1. Decide tú a las 6:00 antes de mirar el panel. Haz 40 |
| Enero a junio | En demo, todas las señales. Son 3 o 4 al mes. Apunta cada una |
| Después de 20 en demo | Mira si no te has saltado ninguna y cómo va el horario nuevo. Aún no demuestra que gane: sin ninguna ventaja, 20 operaciones acaban en verde casi la mitad de las veces |

**Cuándo dejarla:** si pierdes 10R desde tu mejor momento, para. Si la regla siguiera igual, pasaría 8 de cada 100 veces en dos años.

## Comprobado

- El compilador de MetaEditor da 0 errores y 0 avisos.
- En un MetaTrader 5 real, con precios reales del Nasdaq, da las mismas 79 operaciones, una a una, que la prueba aparte ([`tests/judas.py`](tests/judas.py)). No repinta.
- **No lo he probado en un Mac, ni con un bróker conectado, ni en el Probador de estrategias.** El tamaño en lotes, compruébalo la primera vez en demo.
- Los precios son del futuro del Nasdaq. Con tu bróker alguna operación puede cambiar.
- Las tablas salen de [`pruebas/judas.py`](pruebas/judas.py), que baja los precios y tarda menos de un minuto. Yahoo solo da los dos últimos años: más adelante el resultado cambiará un poco. Entrar tarde, los otros mercados y la caída de 10R los medí aparte.
