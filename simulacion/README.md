# Simulación BTC y ETH

**Solo dinero ficticio.** Sin claves, sin cuentas y sin código que envíe órdenes.

Cuenta ficticia de 10.000 €, pérdida máxima prevista del 0,5 % por operación (comisiones incluidas), comisión del 0,1 % por lado. Es independiente de `engine/`.

| Fase | Estado |
|---|---|
| 1. Datos | Aprobada |
| 2. Ideas | Aprobada |
| 3. Pruebas | Hecha: ninguna regla cumple las 5 condiciones |
| 4. Juez | Hecha: ninguna aprueba. Ver [INFORME.md](INFORME.md) |
| Seguimiento | Activo desde el 2026-12-28. Ver [SEGUIMIENTO.md](SEGUIMIENTO.md) |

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

## Fase 3

**Ninguna regla cumple las 5 condiciones.** Reglas, condiciones y motor se subieron en el commit `b44c13d`, antes de ejecutar. Detalle en `resultados.json` y `operaciones.csv`.

| Regla | Ganancia | Peor caída | Operaciones | Azar, prueba original | Azar, duración igualada |
|---|---|---|---|---|---|
| T1 cruce de medias | +5.212 € | 19,8 % | 37 | 98,2 % / 97,9 % | 95,8 % / 96,8 % |
| T2 ruptura | +2.987 € | 3,3 % | 57 | 99,8 % / 100 % | 96,1 % / 95,3 % |
| T3 impulso | +3.356 € | 14,4 % | 46 | 97,8 % / 97,6 % | 72,8 % / 76,3 % |
| R1 caída en tendencia alcista | +596 € | 2,6 % | 61 | 93,5 % / 92,8 % | 96,0 % / 96,0 % |
| R2 caída exagerada | -993 € | 11,2 % | 150 | 0,5 % / 0,6 % | 0,7 % / 1,1 % |

Ganancia, caída y operaciones: con todos los datos. Azar: todos los datos / desde febrero de 2018; hace falta un 98 %.

`resultados.json` da T2 por aprobada, pero esa prueba no cumplía lo pedido. El usuario exigió que las compras al azar duraran un tiempo parecido al de la regla, y duraban 27 días frente a 37, porque los stops las cortaban más. `fase3_duracion.py` lo corrige (media de 10 tiradas de 1.000 pruebas) y T2 no llega al 98 %. En T1 y T3 el azar sigue durando algo menos que la regla, porque las compras más largas no caben sin solaparse.
