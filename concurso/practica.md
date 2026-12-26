# Concurso gratis de Trading.com (cuenta de práctica, solo Estados Unidos)

Cada mes, los 50 primeros de la cuenta de práctica ganan **crédito para operar en una cuenta real**: 5.000 $, 2.500 $, 1.000 $, 500 $ del 4.º al 10.º y 100 $ del 11.º al 50.º. El crédito no se retira, pero **lo que ganes con él sí**. Leído el 25 y 26 de diciembre de 2026 en la [página del concurso](https://www.trading.com/us/forex-trading-competition) y sus condiciones.

## Lo que hay que saber

- La empresa es Trading.com Markets Inc., de Nueva York, registrada en la CFTC y miembro de la NFA (n.º 0516820).
- Gratis. Hace falta una **cuenta real validada**, con identidad y teléfono. Para concursar no piden depósito.
- Hay que apuntarse **cada mes**, en el icono de promociones, y se puede entrar en cualquier momento del mes.
- Gana quien tenga más rentabilidad sobre los 10.000 $ virtuales. No hay límite de pérdida ni mínimo de días.
- Quien gana un premio no puede ganar otro. Quien no gana puede repetir al mes siguiente.
- Una cuenta por persona. Dos participantes con la misma IP o en la misma casa quedan fuera.
- El premio llega en los 5 primeros días hábiles del mes siguiente.

**Lo que no está claro:** si el crédito se puede operar y la ganancia retirar sin haber metido nunca dinero. Las condiciones dan 3 meses para hacer el primer depósito (mínimo 50 $) o el crédito caduca. Pregúntalo a su soporte antes de contar con ese dinero. La retirada mínima es de 25 $.

## Qué hizo falta para ganar

| Mes de 2026 | Participantes | Puesto 10 | Puesto 50 |
|---|---|---|---|
| Junio | 1.200 | +48,0% | +17,3% |
| Julio | 1.241 | +56,8% | +18,0% |
| Agosto | 1.268 | +42,4% | +17,1% |
| Septiembre | 830 | +41,9% | +18,1% |
| Octubre | 675 | +34,3% | +10,9% |
| Noviembre | 542 | +56,6% | +9,5% |
| Diciembre, hasta el 25 | 426 | +32,3% | **+3,0%** |

## Plan

Las horas son de Nueva York; en hora central es una menos (el mes acaba a las 16:00).

1. EUR/USD, a mano, en la cuenta de práctica. Una sola operación abierta. Tamaño: 35 veces el saldo; con 10.000 $ son unos 3 lotes. La [terminal](../terminal/README.md) da el número.
2. Objetivo: lo que falte para la meta. **Meta de diciembre: +10%. De enero en adelante: +20%.** Si el puesto 50 se acerca, la terminal sube la meta.
3. Stop: perder el 25% del saldo. Si salta, se repite con el saldo que quede.
4. Al llegar a la meta, parar. El último día, mirar la tabla: si el puesto 50 te ha pasado, otra operación.
5. Final de diciembre: jueves 31, 17:00 de Nueva York. Final de enero: viernes 29, 17:00.

No hay dirección con ventaja: da igual comprar que vender. **Con dinero propio este plan es una mala idea.** Aquí tiene sentido porque el saldo es virtual y perderlo no cuesta nada.

## Convertir el crédito en dinero

Con 100 $ de crédito: la misma forma de operar, a mano, hasta ganar 26 $, y retirar. Si se gana más de eso y se sigue, la probabilidad baja: con 45 días, +26 $ sale el 61% de las veces y +50 $ el 44%.

## Qué esperar

15.000 intentos simulados por casilla, con velas de una hora del EUR/USD desde el 20 de enero de 2025, a cara o cruz y con el coste oficial de 1,2 pips:

| | Probabilidad |
|---|---|
| Llegar a +10% en los 4 días que quedan de diciembre | 63% |
| Llegar a +20% en enero | 63% |
| Ganar el crédito en diciembre o en enero | 87% |
| Tener 25 $ o más retirables en 60 días | **51%** |
| Lo mismo si los listones suben a +15% y +30% | 43% |
| Lo mismo si solo se juega enero | 26-30% |

Diciembre depende del momento: en la primera mitad del periodo sale el 71% y en la segunda el 56%. La simulación supone que las órdenes se cumplen a su precio, salvo huecos entre velas.

Se repite con `python practica.py` (necesita numpy).
