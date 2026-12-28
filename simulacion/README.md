# Simulación BTC y ETH

**Solo dinero ficticio.** Sin claves, sin cuentas y sin código que envíe órdenes.

Cuenta ficticia de 10.000 €, pérdida máxima prevista del 0,5 % por operación, comisión del 0,1 % por lado. Es independiente de `engine/`.

| Fase | Estado |
|---|---|
| 1. Datos | Hecha, pendiente del OK del usuario |
| 2. Ideas | Sin empezar |
| 3. Pruebas | Sin empezar |
| 4. Juez | Sin empezar |

## Fase 1

`python -m simulacion.fase1_datos` repite la comparación con la copia guardada en `datos/`. Con `--descargar` baja datos nuevos y sustituye esa copia.

- Velas diarias en euros de Kraken y Coinbase, del 2025-01-07 al 2026-12-27. Kraken solo ofrece los últimos 720 días cerrados.
- Límites fijados antes de comparar: 0,5 % de diferencia en apertura y cierre, 2 % en máximo y mínimo. También se bloquean días que faltan, se repiten, no tienen volumen o tienen precios imposibles.
- El resultado de cada día está en `datos/BTC_revision.csv` y `datos/ETH_revision.csv`.
- Bloqueados: 7 días de BTC y 3 de ETH. Los datos originales se conservan sin retocar.
