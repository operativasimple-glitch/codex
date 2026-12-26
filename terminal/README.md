# Mi terminal

Panel propio para el [reto de Topstep](../topstep/ESTRATEGIA.md) y el [bot de MT5](../mt5/README.md): señal de esta noche, diez mercados, resultado de las últimas noches con señal, agenda, la orden del día para los [concursos gratis](../concurso/README.md) y un laboratorio con un mapa 3D del movimiento por horas y las ideas ya probadas.

La página enseña todas las horas en **hora central de EE. UU.**, siempre una menos que en Nueva York. Si el aparato está en otra zona, pone también la suya.

## Página web

**https://operativasimple-glitch.github.io/codex/**

`.github/workflows/terminal.yml` baja los precios y actualiza la página cada 15 minutos con la bolsa abierta, de lunes a viernes, y algunas veces más por la noche. GitHub puede retrasarse unos minutos. La página abierta busca datos nuevos cada 5 minutos.

- En la rama principal solo está el archivo del horario, que GitHub exige tener ahí. La página y los datos salen de la rama `claude/elegant-hypatia-4923p9`: no la borres.
- En **Settings → Pages → Source** tiene que estar elegido **GitHub Actions**.
- La página es pública. Los saldos y resultados que escribes se guardan solo en el navegador de quien los escribe.
- GitHub apaga los horarios tras 60 días sin cambios en el repositorio. Se vuelven a encender en la pestaña **Actions**.
- Si Yahoo no responde, la página se queda con los datos anteriores y enseña su hora.

## A mano

1. Después de las 16:05 de Nueva York: `python3 actualizar.py`. Baja los precios de Yahoo y escribe `datos.json`. No hay que instalar nada.
2. Sube `index.html` y `datos.json` juntos. La página lee ese archivo; no baja precios por su cuenta.

Si falta la última sesión, la página lo avisa y manda a la calculadora.

Cada año hay que poner los festivos y las fechas del IPC, el IPP y el empleo al principio de `actualizar.py`. Las de datos llegan hasta abril de 2027, según [BLS](https://www.bls.gov/schedule/2027/home.htm).
