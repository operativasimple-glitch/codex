# Bot para Atlas Funded (Access 5.000 $) en un Mac

Programa que opera solo en la cuenta **Access** de Atlas, que en EE. UU. va por TradeLocker. Cuesta 5 $ entrar y 52 $ solo si apruebas (leído el 26/12/2026 en [Atlas](https://www.atlasfunded.com/access)).

## Ponerlo en marcha

1. En el Mac abre **Terminal** (Cmd + espacio y escribe «Terminal»).
2. Pega esta línea y pulsa Intro:

   ```
   curl -fsSL https://raw.githubusercontent.com/operativasimple-glitch/codex/claude/elegant-hypatia-4923p9/atlas/bot_atlas.py -o ~/bot_atlas.py && python3 ~/bot_atlas.py
   ```

   Si el Mac dice que faltan las «herramientas de línea de comandos», acepta, espera a que se instalen y pega la línea otra vez.
3. Te pide el correo, el servidor y la contraseña de TradeLocker. Vienen en el correo que te manda Atlas. La contraseña no se ve al escribirla.
4. La primera noche elige **1. Solo mirar**. Dice lo que haría y no manda nada. Si todo sale normal, páralo con Control + C, vuelve a pegar la línea y elige **2. Operar de verdad**.
5. Te pregunta si quieres que **arranque solo**. Si dices que sí, al iniciar sesión en el Mac se abre una ventana con el bot, con lo último que elegiste. Para eso la contraseña se guarda en el Llavero del Mac, nunca en un archivo.
6. Deja la ventana abierta, el Mac enchufado y la tapa abierta. No hace falta estar delante.

Si solo bajas la tapa, el bot se queda en pausa y sigue al abrirla. Si apagas el Mac, arranca al volver a iniciar sesión; si no elegiste el arranque automático, pega la línea otra vez. Para quitarlo, pega la línea y contesta «No» a esa pregunta: borra también la contraseña del Llavero.

**Horas en que tiene que estar abierto** (Nueva York): de domingo a jueves, de 19:00 a 9:30 del día siguiente. De 11:00 a 15:45, de lunes a viernes, también conviene.

Si se corta internet o se apaga el Mac, el stop y el objetivo siguen puestos en TradeLocker, pero la operación no se cierra a su hora. Al arrancar de nuevo sigue donde estaba. Solo deja funcionar un bot por cuenta en ese Mac. No operes a mano en esa cuenta mientras funciona.

## Qué hace

| Cuándo (Nueva York) | Qué | Sale |
|---|---|---|
| Domingo a jueves, 19:05 (20:05 en verano) | Compra Nasdaq si la última sesión fue débil; si no, oro si viene fuerte | 9:20 (8:20 los días de datos fuertes y los jueves) |
| 11:00 a 14:00 | Nasdaq a favor, si una hora cierra fuera de lo normal del día | 15:45 |

- Una operación abierta como mucho, siempre con stop y objetivo. Hay noches sin señal.
- **Prueba:** busca +3,1% y arriesga hasta un 2,2% por operación. Al llegar para y te avisa.
- **Fondeada:** no gana más de un 0,56% al día, porque Atlas no deja que un día pase del 20% de la ganancia. Al juntar un 2,3% y tres días buenos deja de operar y te dice desde cuándo pedir el cobro.
- Cierra todo antes de tocar los límites de Atlas: 5% al día y 10% desde el máximo en la prueba; 3% y 6% en la fondeada.

Los avisos salen en la ventana y se guardan en la carpeta `BotAtlas` de tu usuario.

## Qué esperar

Con el código del bot sobre velas reales de una hora, empezando en 60 fechas entre mayo de 2025 y octubre de 2026:

- Aprueba la prueba el 90%.
- **Cobra en 60 días el 48%** (57% en la primera mitad de las fechas, 40% en la segunda). Desde la versión 1.2 el stop con la cuenta fondeada es del 1,8%; con el 1,35% de antes salía el 43%. Las fechas se solapan, así que el margen de error es grande.
- Si las señales dejaran de tener ventaja, cobraría entre el 21% y el 29%.

Cuentas con todo incluido (5 $ por intento, 52 $ por aprobado, 90% de la ganancia para ti), con un cálculo más rápido sobre las mismas velas. El primer número es sin ninguna ventaja; el segundo, con las señales:

| Plazo | Cobra algo | Cobrado de media | Gastado de media | Te queda de media |
|---|---|---|---|---|
| 2 meses | 37% a 46% | 57 a 69 $ | 68 a 75 $ | −18 a +1 $ |
| 3 meses | 56% a 72% | 101 a 130 $ | 81 a 96 $ | +6 a +49 $ |
| 6 meses | 84% a 99% | 241 a 318 $ | 130 a 164 $ | +77 a +188 $ |

El primer cobro sale entre 125 y 150 $. Supone volver a empezar cada vez que se rompe la cuenta y que **Atlas paga siempre, cosa que no se puede asegurar**: [Prop Firm Match no la tiene verificada](https://propfirmmatch.com/unlisted-prop-firms/atlas-funded) y no está regulada. Hay quejas de cobros rechazados, así que lee sus [reglas](https://www.atlasfunded.com/trading-rules) antes de pagar los 52 $.

## Lo que no he podido comprobar

- **No lo he probado en una cuenta de TradeLocker de verdad**, solo contra un servidor de mentira hecho con su [documentación oficial](https://public-api.tradelocker.com/). Por eso la primera noche es «Solo mirar».
- Un usuario avisó en público de que, tras un cambio de bróker, la demo de Atlas rechazaba órdenes mandadas por programa. Si te pasa, el bot lo dice y no opera.
- El arranque automático lo he probado con un Mac y un Llavero simulados, no en un Mac de verdad.
- Las fechas de los datos económicos están puestas hasta abril de 2027. Después sale todos los días a las 8:20.

## Pruebas

`python3 atlas/prueba.py` pone el bot en 24 cuentas simuladas de 45 días, la mitad con cortes de red, reinicios y órdenes sin respuesta. Comprueba que nunca abre dos operaciones, repite una señal, deja una sin stop, cierra tarde ni toca los límites.
