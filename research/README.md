# Estudio: la idea de la operación 1

Fecha: 2026-12-23. **Conclusión: no hay ventaja demostrada. No pasar a dinero real con esta estrategia.**

Reglas fijadas antes de ver resultados: ver la cabecera de [backtest_breakout.py](backtest_breakout.py). Datos diarios al contado de Yahoo Finance, comisión del 0,05 % y deslizamiento del 0,05 % por lado. R = lo que se arriesga en una operación.

| Prueba | Operaciones | Aciertos | Media por operación | 1.000 $ pasan a |
|---|---|---|---|---|
| Solo cortos, BTC y ETH, todo el histórico | 328 | 33 % | -0,065 R | 640 $ |
| Cortos y largos, todo el histórico | 888 | 36 % | +0,002 R | 737 $ |
| Cortos y largos, últimas 100 | 100 | 33 % | -0,070 R | 855 $ |
| Últimas 100, con ejecución en velas horarias | 100 | 36 % | +0,016 R | 875 $ |
| Cortos y largos, desde 2021 | 496 | 30 % | -0,156 R | 326 $ |

El stop de 1,5 ATR parecía mejor en BTC y ETH (471 operaciones, +0,243 R), pero se eligió después de ver los datos. En 6 monedas no usadas antes, desde 2021: 758 operaciones, -0,008 R. La mejora no se confirma.

## Límites

- Precio al contado, no el del perpetuo. Funding aproximado: 0,03 % al día para largos, 0 para cortos.
- En velas diarias, si se tocan stop y objetivo el mismo día, cuenta el stop. [checks.py](checks.py) lo contrasta con velas horarias de los dos últimos años.
- Las monedas se mueven juntas: las operaciones no son independientes.
- La señal usa días completos. La operación 1 se planteó a mitad de día.

## Repetirlo

`python research/backtest_breakout.py`, `python research/checks.py` y `python research/fresh_coins.py`. Las cifras cambian un poco al llegar datos nuevos.

# Segundo estudio: tres estrategias lentas

Fecha: 2026-12-23. Reglas y cinco condiciones para aprobar escritas antes de ver resultados: ver la cabecera de [slow_strategies.py](slow_strategies.py). Cartera de BTC y ETH, examen de 2024-01-01 a 2026-12-22. **Ninguna aprueba.**

| Estrategia | 1.000 $ en el examen | Caída máxima | Operaciones | Mejor que señales al azar | Otras monedas en positivo |
|---|---|---|---|---|---|
| A tendencia (media de 200 días) | 1.012 $ | 20 % | 12 | 51 % | 1 de 6 |
| B canal (55 y 20 días) | 1.396 $ | 14 % | 28 | 89 % (hacía falta 95 %) | 5 de 6 |
| C momento (90 días) | 1.107 $ | 14 % | 15 | 68 % | 2 de 6 |
| Comprar y mantener | 872 $ | 68 % | | | |

B cumple cuatro de cinco condiciones. Es candidata a práctica simulada, no a dinero real. Son pocas operaciones, y al probar tres ideas es más fácil que una salga bien por suerte. Las monedas elegidas son las que han sobrevivido hasta hoy, lo que favorece los resultados.
