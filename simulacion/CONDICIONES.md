# Condiciones para aprobar

Fijadas por el usuario el 2026-12-28, antes de ejecutar el backtest. No se cambian después de ver los resultados, y tampoco las reglas de `fase2_reglas.py`.

Una regla se rechaza si falla una sola, en cualquiera de las dos versiones (todos los datos, o desde el 2018-02-01):

1. Gana dinero después de comisiones.
2. Gana más que comprar y aguantar BTC y ETH a partes iguales con la misma cantidad media invertida. La comparación con el 100 % invertido se enseña, pero no decide.
3. Gana en cada una de las dos mitades del periodo.
4. Hace al menos 30 operaciones entre las dos monedas.
5. Gana más que al menos el 98 % de 1.000 pruebas con compras en fechas al azar.

## Cómo se mide

- Cada regla tiene su cuenta de 10.000 € y opera BTC y ETH. Comisión del 0,1 % por lado.
- Orden en la apertura siguiente a la señal: se compra a la apertura más cara de las dos casas y se vende a la más barata.
- Tamaño: 0,5 % de la cuenta de ese momento entre la pérdida por unidad si salta el stop, con comisiones.
- El stop se vigila desde el día de la compra con el mínimo más bajo de las dos casas. Si el mínimo raro es de la vela semanal de Kraken, se supone que ocurrió el primer día de esa semana con la posición abierta. Se vende al stop, o a la apertura si ya abrió por debajo.
- Lo que siga abierto el último día se vende al cierre de ese día, con comisión.
- Peor caída: mayor bajada de la cuenta desde un máximo anterior, con valores al cierre de cada día.
- Cantidad media invertida: media diaria en euros del valor de las posiciones al cierre. La cartera de comprar y aguantar se escala para tener esa misma media.
- Pruebas al azar: mismo número de operaciones por moneda, stops, comisiones y tamaño que la regla. Las duraciones son las que la regla habría tenido sin stop, barajadas; el stop se aplica después igual que en la regla. Fechas al azar sin solaparse, dentro de los días en que la regla ya podía operar y con cierre fiable. Semilla fija: 2026.
