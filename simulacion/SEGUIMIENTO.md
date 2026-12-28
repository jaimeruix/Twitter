# Seguimiento con dinero ficticio

**Estado: activo desde el 2026-12-28**, con el OK del usuario. Una tarea programada hace la revisión el día 2 de cada mes.

## Qué se sigue

T1, T2 y R1, tal como están en `fase2_reglas.py` del commit `b44c13d`. Son reglas rechazadas en observación, no aprobadas.

- Tres cuentas ficticias nuevas de 10.000 €, una por regla. Mismos stops, comisiones, riesgo del 0,5 % y tratamiento de días dudosos.
- Empiezan sin posiciones. El histórico solo sirve para calcular las medias.
- Cuenta desde el cierre del 2026-12-28. La primera compra posible es en la apertura del 2026-12-29. No se añade nada anterior.
- Sin claves, sin cuentas en plataformas y sin código que envíe órdenes. Solo lee precios públicos.

## Revisión mensual

El día 2 de cada mes:

1. Bajar las velas cerradas de Kraken y Coinbase, y bloquear los días sospechosos.
2. Comprobar que las reglas y el motor siguen idénticos. Si algo cambió, parar y avisar.
3. Calcular las operaciones del mes. Lo ya anotado no se reescribe: si un precio antiguo cambia en la fuente, se anota aparte.
4. Entregar un resumen de una página: saldo, operaciones, posiciones abiertas, peor caída, días bloqueados y comparación con aguantar la misma cantidad.

Basta con una vez al mes porque las reglas usan velas ya cerradas: el resultado es el mismo que calculándolo a diario. Por eso no sirve como aviso para operar.

Cada revisión informa, no decide. No se cambia ninguna regla por un mes bueno o malo.

## Cuánto tiempo hace falta

Estimaciones a partir de las operaciones del backtest, suponiendo que el futuro se les parezca:

| | T1 | T2 | R1 |
|---|---|---|---|
| Operaciones al año | 4 | 6 | 7 |
| Años para llegar a 30 operaciones | 7,1 | 4,7 | 4,2 |
| Probabilidad de ir perdiendo tras 1 año, aunque la regla sea tan buena como en el backtest | 38 % | 18 % | 29 % |
| Lo mismo tras 5 años | 6 % | 1 % | 10 % |
| Probabilidad de superar el 98 % del azar tras 5 años, aunque sea así de buena | 13 % | 11 % | 21 % |
| Lo mismo tras 10 años | 22 % | 23 % | 39 % |

- **Primer año:** solo dice si el sistema funciona bien. Ganar o perder no significa casi nada.
- **Entre 4 y 7 años, con 30 operaciones:** primera conclusión útil, y sobre todo para descartar. Una regla que pierda a esas alturas casi seguro que no es tan buena como parecía.
- **Demostrar que gana por mérito propio:** probablemente más de 10 años. Con tan pocas operaciones, una regla buena y una con suerte se parecen demasiado.

## Decisiones fijadas de antemano

- Una regla se descarta si, al llegar a 30 operaciones nuevas, no gana dinero después de comisiones.
- Con 30 operaciones o más, se repiten las 5 condiciones usando solo datos nuevos, con la duración del azar igualada. El límite sigue en el 98 %.
- Nada de esto autoriza a usar dinero real.

## Cómo funciona

`python -m simulacion.seguimiento --huella e42deef89e2f8f07` hace la revisión y guarda `seguimiento/resumen_FECHA.md`. La huella identifica las reglas, el motor, las condiciones y los datos base. La tarea programada lleva su propia copia de la huella: si algo de eso cambia, no coincide.

| Qué pasa | Qué hace |
|---|---|
| Cambian reglas, motor, condiciones o datos base | Para, no calcula nada y avisa |
| Alguien toca las velas guardadas | Para, no calcula nada y avisa |
| Una operación ya anotada no sale igual | Para, no calcula nada y avisa |
| No se pueden descargar los datos | Para, no calcula nada y avisa |
| Una casa cambia un precio antiguo | Mantiene el guardado, calcula y avisa |
| Faltan días o se ha saltado una revisión | Calcula y avisa |

## Cómo pararlo

Apagar o borrar la tarea "Seguimiento ficticio T1, T2 y R1" en las tareas programadas de Claude, o pedirlo en la conversación. Lo ya guardado se conserva.
