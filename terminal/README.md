# Mi terminal

Panel propio para el [reto de Topstep](../topstep/ESTRATEGIA.md) y el [bot de MT5](../mt5/README.md): señal de esta noche, diez mercados, resultado de las últimas noches con señal, agenda, la orden diaria del [concurso gratis](../concurso/README.md) y un laboratorio con un mapa 3D del movimiento por horas y las ideas ya probadas.

1. Después de las 16:05 de Nueva York: `python3 actualizar.py`. Baja los precios de Yahoo y escribe `datos.json`. No hay que instalar nada.
2. Sube `index.html` y `datos.json` juntos. La página lee ese archivo; no baja precios por su cuenta.

Si falta la última sesión, la página lo avisa y manda a la calculadora.

Cada año hay que poner los festivos y las fechas del IPC, el IPP y el empleo al principio de `actualizar.py`. Las de datos llegan hasta abril de 2027, según [BLS](https://www.bls.gov/schedule/2027/home.htm).
