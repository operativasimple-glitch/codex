# Reto de 10 $ de Topstep: estrategia guardada

Versión 1, del 25 de diciembre de 2026. Las reglas quedan fijas. Si algún día se cambian, será en una versión nueva y solo si gana a esta con las mismas pruebas.

## Reglas

1. Después de las 16:00 de Nueva York, mira **IWM**: (cierre − mínimo) ÷ (máximo − mínimo).
2. Si sale **menos de 0,30**, compra **1 M2K** a las 18:05 de Nueva York.
3. Si no, haz la misma cuenta con **DIA**. Si sale menos de 0,30, compra **1 MYM**.
4. Si ninguno da señal, no hagas nada. Nunca los dos a la vez.
5. Ganancia: 102 $ menos tu saldo. Pérdida: 98 $ más tu saldo.
6. Si sigue abierta, ciérrala a las **9:25**. Si a las 8:30 sale IPC, IPP o empleo, a las **8:15**.
7. Con señal en viernes, entra el domingo a las 18:05. No entres la noche antes de un festivo de EE. UU.

La [calculadora](index.html) hace estas cuentas. Los detalles del reto, el descuento y el segundo intento están en la [guía](../mt5/README.md#el-reto-de-10--de-topstep).

## Qué esperar

| Cobrar 100 $ al menos una vez, en 60 días | Probabilidad | Cada lunes desde el 20/1/2025 |
|---|---|---|
| Solo el Starter | 42% a 51% | 49 de 92 |
| Con Launchpad, si lo dan solo al fallar la primera ronda | 45% a 53% | 52 de 92 |
| Con Launchpad, si lo dan tras cualquier fallo | 55% a 65% | 63 de 92 |

El número bajo supone que la señal no vale nada; el alto, que rinde como desde 2001.

## Otras matemáticas que he probado

Mismos días para todos, de 2008 a 2026. Los modelos que aprenden solo ven años anteriores al que predicen. En esta prueba, la regla guardada cobra en 60 días un **49%**.

| Método | En 60 días | Diferencia |
|---|---|---|
| Bosque aleatorio, primera prueba | 52,8% | +3,6 |
| El mismo bosque con otras dos semillas | 50,2% | +0,4 y +1,2 |
| Boosting | 50,7% | +1,4 |
| Media de cuatro modelos | 50,0% | +0,8 |
| Regresión logística | 49,8% | +0,5 |
| **Regla guardada** | **49,0%** | |
| Regresión ridge | 48,1% | −0,9 |
| Vecinos parecidos | 46,8% | −2,5 |
| Casillas bayesianas | 45,2% | −4,2 |
| Regímenes ocultos, operar solo en calma | 41,1% | −7,9 |
| Operar de día en vez de noche (8 variantes) | 40% a 46% | −3 a −10 |
| Vender tras un día fuerte | 33,9% | −15,6 |
| Divisas y gas: tendencia y reversión (5 variantes) | 28% a 36% | −14 a −22 |

La diferencia va en puntos y es la media por años, así que puede no coincidir con la resta.

- **Ninguna mejora es fiable.** La mejor de unas 30 pruebas fue el primer bosque, y al cambiar la semilla casi desaparece. Con los precios barajados, donde no hay nada que aprender, la diferencia va de −3,8 a +1,8: ese es el tamaño del azar.
- **La mejor decisión posible en cada momento** (programación dinámica: operar o esperar según saldo, ronda y días que quedan) gana 1 punto en fechas reales. Aun así hace trampa, porque conoce de antemano cuánto rinde cada tipo de noche.
- **En el bot de MT5**, filtrar las noches del Nasdaq con la media de los cuatro modelos sube la probabilidad alrededor de 1 punto. No compensa la complicación, así que el bot no cambia.

## Por qué no sube más

En cada ronda hay que ganar 100 $ antes de perder 100 $. La probabilidad depende solo de cuánto se gana de media por noche frente a cuánto se mueve el precio:

| Ventaja media por noche, con 1 micro | Gana una ronda | Cobra con el Starter | Con Launchpad tras cualquier fallo |
|---|---|---|---|
| Sin ventaja, pagando costes | 48% | 42% | 55% |
| La señal guardada, unos 8 $ | 54% | 49% | 64% |
| La mejor señal encontrada, unos 13 $ | 57% | 52% | 68% |
| El doble de la mejor, 28 $ | 66% | 63% | 79% |

Llegar al 63% con un solo reto exigiría una ventaja dos veces mayor que la mejor que he medido en 25 años de datos. Un segundo intento sube mucho más que cualquier fórmula.

## Repetir las pruebas

En `pruebas/`, con Python y `pip install numpy pandas scikit-learn`:

```
python descargar.py       # precios de Yahoo
python datos.py           # la regla guardada, 2008-2026
python fechas_reales.py   # cada lunes y cada día 1 desde enero de 2025
python metodos.py         # siete métodos (unos 100 s)
python bosque.py semillas # también: forma, media, placebo
python otros.py           # divisas, gas y operar de día
python optima.py          # programación dinámica; optima_real.py, en fechas reales
python techo.py           # la tabla de arriba
```

Las velas de una hora de Yahoo solo cubren dos años, así que `fechas_reales.py` irá perdiendo los primeros meses. Yahoo también corrige alguna vela: al bajarlas de nuevo salieron 50, 53 y 64 de 92 en vez de 49, 52 y 63.
