# Motor de trading simulado

**Solo dinero ficticio.** No hay código que envíe órdenes a un bróker, y cualquier modo distinto de `paper` da error.

**Examen del 2026-12-23: suspendido, 3 de 5 condiciones.** Desde 2024, 1.000 $ pasan a 1.036 $, con una caída máxima del 30 %. Comprar y mantener los mismos mercados da 1.314 $. Solo supera al 25 % de las pruebas con señales cambiadas de fecha. No usar con dinero real.

| Parte | Qué hace |
|---|---|
| `data.py` | 45 criptomonedas (Binance) y 40 acciones (Yahoo), más precios de Coinbase y Kraken. Sin claves |
| `signals.py` | Flujo de órdenes, momento, volatilidad y operaciones grandes |
| `router.py` | Combina señales y lleva tamaño, stops, límites y posiciones |
| `backtest.py` | Prueba histórica con condiciones fijadas de antemano |
| `paper.py` | Actualiza las cuentas ficticias, vigila el arbitraje y crea `dashboard.html` |

Uso: `python -m engine.backtest`, `python -m engine.paper` y `python -m pytest tests/test_engine.py`. Solo necesita Python; las pruebas, pytest. Ajustes en `config.json`.

## Límites

- Las "ballenas" son una aproximación por tamaño medio de operación. No identifica carteras ni instituciones.
- Flujo de órdenes y operaciones grandes no tienen datos de acciones.
- El arbitraje solo vigila. Las comisiones son estimaciones y faltan traslados y profundidad.
- Trabaja con días completos: una entrada aparece en la cuenta al día siguiente. No sirve para intradía.
- Los mercados se eligieron hoy, así que faltan los que quebraron. Eso favorece los resultados.
- Precios de cripto al contado, con funding aproximado. No incluye dividendos ni impuestos.
- `halt_drawdown` (20 %) para las entradas de la cuenta ficticia. Las pruebas históricas no lo aplican.
- El flujo de órdenes por separado salió mejor (1.548 $), pero se vio después de mirar los datos. No cuenta como prueba.
