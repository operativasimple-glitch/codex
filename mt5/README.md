# Tres Niveles: bot e indicador para MetaTrader 5

| Archivo | Qué hace |
|---|---|
| `TresNiveles_Indicador.mq5` | Dibuja L1, L2 y L3, el sesgo de cada nivel y las flechas de señal. No opera. |
| `TresNiveles_Bot.mq5` | Opera esas mismas señales con control de riesgo de prop firm. |

**Léelo antes de pagar un challenge:** con datos reales esta estrategia no mostró ventaja (ver [Resultados](#resultados)). El bot protege bien la cuenta, pero eso no la hace rentable. Úsalo en demo.

![El indicador en MetaTrader 5](indicador.png)

## La estrategia

Reconstruida a partir de las capturas. La fórmula original no es pública, así que los números son mi interpretación.

- **L3** = apertura del día ("valor justo"). **L1** y **L2** = apertura ± 1 sigma, con la volatilidad de los últimos 20 días.
- Cada nivel es una **zona** de ± 0,04 sigmas.
- **Sesgo**: L1 tira a la baja, L2 al alza, y ambos se corrigen con la tendencia de D1 (EMA 20) y H1 (EMA 100). L3 sigue la tendencia.
- **Entrada**: una vela entra en la zona y cierra fuera, a favor del sesgo. Una señal por nivel y día.
- **Stop**: detrás de la zona y de la mecha. **Objetivo**: el siguiente nivel. Al ganar 1 vez el riesgo, el stop pasa a la entrada.
- Sin martingala, sin grid, una posición a la vez, todo cerrado antes de acabar el día.

## Instalación

1. En MT5: **Archivo → Abrir carpeta de datos → MQL5**.
2. Copia el bot en `Experts` y el indicador en `Indicators`.
3. Abre cada archivo con doble clic (MetaEditor) y pulsa **F7** para compilar.
4. En MT5, abre el Nasdaq (`US100.cash` en FTMO) en **M5** y arrastra primero el indicador y luego el bot.
5. En el bot: elige tu **tipo de cuenta** y activa **Algo Trading**.

Para que funcione sin tu ordenador encendido hace falta un VPS. MT5 para móvil no ejecuta bots.

## Reglas de FTMO que aplica

Comprobadas en [ftmo.com](https://ftmo.com/en/trading-objectives/) el 24/12/2026. FTMO [permite EAs](https://ftmo.com/en/faq/which-instruments-can-i-trade-and-what-strategies-am-i-allowed-to-use/).

| Regla | 2-Step | 1-Step | Qué hace el bot |
|---|---|---|---|
| Objetivo | 10% y 5% | 10% | Cierra todo y se para al alcanzarlo |
| Pérdida diaria | 5% | 3% | Se para al 2% |
| Pérdida total | 10% fija | 10%, sube con el balance a cierre | Se para al 8% |
| Días mínimos | 4 | no hay | Los cuenta en el panel |
| Consistencia | no hay | mejor día ≤ 50% del beneficio | Corta el día al ganar 3% |
| Noticias (cuenta fondeada) | ± 2 min | ± 2 min | No entra ± 5 min; en "Fondeada" cierra antes |
| Abrir < 2 h antes de un cierre largo | prohibido | prohibido | No entra |
| Peticiones al servidor | 2.000/día | 2.000/día | Unas pocas al día |

- **2-Step Swing comprada desde el 17/12/2026** (algunos países): objetivos 10% y 6%, diaria 3%. Usa **Personalizada**.
- **1-Step fondeada**: usa **Personalizada** con objetivo 0, diaria 3, total 10, móvil sí, hora de reinicio 1 y cerrar antes de noticias sí.
- **Otra firma**: usa **Personalizada** y copia los valores de su web. No he podido comprobar las reglas oficiales de otras firmas.
- **Si vives en EE. UU.**, FTMO funciona como FTMO US, con condiciones propias que no he comprobado. Mira antes sus reglas y si ofrece MT5.
- FTMO puede denegar la cuenta si muchos usan el mismo EA. No compartas ni vendas este.

El riesgo por operación es 0,5% del balance inicial (en 100.000, unos 500). No uses el bot en varios índices a la vez: se mueven juntos y el riesgo se suma.

**Cuidado:** si salta un freno, el bot cierra **todas** las posiciones de la cuenta, también las manuales. Se cambia con `InpCerrarTodo`.

## Resultados

El código real del bot, sobre futuros (Yahoo Finance), con spread y deslizamiento. R = lo arriesgado en cada operación.

| Velas de 1 h, sep 2024 a dic 2026 | Nasdaq | S&P 500 | Dow | Russell | Oro |
|---|---|---|---|---|---|
| Media por operación | 0,00R | −0,07R | −0,16R | −0,20R | −0,04R |
| Operaciones | 183 | 154 | 150 | 139 | 194 |

- **En conjunto pierde**: −0,09R de media en 820 operaciones. En M5 solo hay 2 meses de datos (100 operaciones, −0,31R): pocos para concluir.
- **L1 y L2 pierden en los cinco mercados.** L3 queda en cero en conjunto (Nasdaq +0,23R en 89 operaciones, Russell −0,37R en 59). Puedes apagar niveles con `InpOperarL1/L2/L3`, pero elegir ahora lo que salió bien en el pasado no garantiza nada.
- **Challenge de FTMO** simulado con las operaciones del Nasdaq: en 12 meses llega al +10% el 9% de las veces, toca el freno del −8% el 15%, y el 76% sigue a medias.
- **Lo que dicen los vídeos**: es cierto que el precio toca un nivel unas 2 veces por cada una que cierra más allá (medido: de 1,7 a 2,2). Pero eso también pasa en un paseo aleatorio: después del toque, subir o bajar es casi una moneda al aire.

Prueba tú mismo con los datos de tu bróker: **Ver → Probador de estrategias**, modelado "Cada tick basado en ticks reales". El filtro de noticias no funciona en el probador.

## Pruebas

En MetaTrader 5 real (build 6416), sin cuenta conectada:

- Los dos archivos compilan con 0 errores y 0 avisos.
- El indicador dibuja niveles, panel y flechas. Sus 15 señales sobre datos del Nasdaq son idénticas a las del emulador.
- El bot carga en el gráfico y muestra su panel.
- **Sin probar**: órdenes reales y el Probador de estrategias, porque ambos exigen una cuenta. Hazlo en demo antes que nada.

`tests/probar.sh` compila los `.mq5` reales con un emulador de MQL5 y comprueba frenos, objetivo, noticias, reinicios, tamaño, que el indicador no repinta y que sus flechas coinciden con las señales del bot. El motor de niveles se edita en `tests/motor.inc` y se copia a los dos archivos con `tests/montar.py`.
