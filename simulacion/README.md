# Simulación BTC y ETH

**Solo dinero ficticio.** Sin claves, sin cuentas y sin código que envíe órdenes.

Cuenta ficticia de 10.000 €, pérdida máxima prevista del 0,5 % por operación (comisiones incluidas), comisión del 0,1 % por lado. Es independiente de `engine/`.

| Fase | Estado |
|---|---|
| 1. Datos | Aprobada |
| 2. Ideas | Propuesta, pendiente del OK del usuario |
| 3. Pruebas | Sin empezar |
| 4. Juez | Sin empezar |

## Fase 1

`python -m simulacion.fase1_datos` repite la revisión con la copia guardada en `datos/`. Con `--descargar` baja las velas de nuevo y completa los precios de medianoche que falten.

Datos del 2017-12-28 al 2026-12-27, 3.287 días por moneda. La serie principal es la vela diaria de Coinbase en euros.

| Tramo | Con qué se contrasta |
|---|---|
| 2017-12-28 a 2025-01-06 | Kraken: primera operación tras cada medianoche (apertura y cierre) y vela semanal (máximo y mínimo) |
| 2025-01-07 a 2026-12-27 | Kraken: vela diaria completa. Kraken solo ofrece las últimas 720 |

| | Ok | Bloqueados | Sin contrastar |
|---|---|---|---|
| BTC | 3.125 | 158 | 4 |
| ETH | 3.069 | 214 | 4 |

- Límites fijados antes de comparar: 0,5 % en apertura y cierre, 2 % en máximo y mínimo. También se bloquean días que faltan, se repiten, no tienen volumen o tienen precios imposibles.
- Un precio a más del 50 % del último cierre fiable se bloquea aunque coincida en las dos fuentes. Por debajo de ese 50 %, un error idéntico en las dos no se detecta.
- Si el extremo semanal raro es de Kraken, no se sabe qué día fue y se bloquea la semana entera.
- "Sin contrastar": Kraken tardó más de 10 minutos en operar tras medianoche.
- El resultado de cada día está en `datos/BTC_revision.csv` y `datos/ETH_revision.csv`. Los precios originales no se retocan.

## Fase 2

Reglas fijadas en `fase2_reglas.py` antes de ver ningún resultado. Solo compran, sin deuda, y solo usan precios de cierre.

| Regla | Compra | Vende | Stop |
|---|---|---|---|
| T1 cruce de medias | Media de 20 días por encima de la de 100 | Media de 20 por debajo de la de 100 | 15 % |
| T2 ruptura | Cierre por encima de los 55 cierres anteriores | Cierre por debajo de los 20 cierres anteriores | 15 % |
| T3 impulso | Cierre más de un 10 % por encima del de hace 90 días | Cierre por debajo del de hace 90 días | 15 % |
| R1 caída en tendencia alcista | Caída del 10 % o más en 5 días, por encima de la media de 200 | Cierre por encima de la media de 10, o 10 días | 10 % |
| R2 caída exagerada | Cierre por debajo de la media de 20 menos 2 desviaciones | Cierre en la media de 20 o por encima, o 20 días | 10 % |

- Se compra cuando la condición pasa de no cumplirse a cumplirse. Tras un stop hay que esperar a que deje de cumplirse.
- Una compra solo se descarta si el cierre de ese día no coincide, no se pudo comprobar o es imposible. Un máximo, mínimo o apertura dudoso no la impide.
- Cada resultado se dará con todos los datos y empezando el 2018-02-01. Una regla que solo funcione con la racha dudosa inicial se rechaza.
