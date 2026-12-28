# Informe del juez

**Veredicto: ninguna de las 5 reglas aprueba.** Fecha: 2026-12-28. Solo dinero ficticio; nada de esto es una recomendación de inversión.

## Qué se probó

- BTC y ETH en euros, velas diarias del 2017-12-28 al 2026-12-27, de Coinbase y contrastadas con Kraken.
- Cinco reglas, cada una con su cuenta ficticia de 10.000 €, un riesgo del 0,5 % por operación y una comisión del 0,1 % por lado.
- Reglas y condiciones se guardaron antes de ver resultados y no se han cambiado. Están en [fase2_reglas.py](fase2_reglas.py) y [CONDICIONES.md](CONDICIONES.md).

## Frente a comprar y aguantar

| | Ganancia, todos los datos | Ganancia, desde feb 2018 | Peor caída, todos / feb 2018 | Dinero invertido de media |
|---|---|---|---|---|
| Comprar y aguantar, 100 % | +18.331 € | +26.522 € | 87,7 % / 78,5 % | Todo |
| T1 cruce de medias | +5.212 € | +5.365 € | 19,8 % / 19,8 % | 696 € |
| T2 ruptura | +2.987 € | +2.987 € | 3,3 % / 3,3 % | 316 € |
| T3 impulso | +3.356 € | +3.356 € | 14,4 % / 14,4 % | 549 € |
| R1 caída en tendencia alcista | +596 € | +596 € | 2,6 % / 2,6 % | 40 € |
| R2 caída exagerada | -993 € | -857 € | 11,2 % / 9,8 % | 152 € |

Comprar y aguantar ganó mucho más, pero su cuenta llegó a caer casi un 88 %. Las reglas arriesgan muy poco dinero, por eso ganan y pierden menos. Con la misma cantidad media invertida, T1, T2, T3 y R1 ganaron más que aguantar, y R2 menos.

## Por qué se rechaza cada una

La condición que decide casi todo es la quinta: ganar más que el 98 % de 1.000 pruebas que compran en fechas al azar, con los mismos stops, comisiones y tamaño, y una duración parecida. Si comprar a ciegas da un resultado similar, el mérito no es de la regla.

| Regla | Azar superado, todos los datos | Azar superado, desde feb 2018 | ¿Pasa con el 98 %? | ¿Habría pasado con el 90 %? |
|---|---|---|---|---|
| T1 | 96 % | 97 % | No | **Sí** |
| T2 | 96 % | 95 % | No | **Sí** |
| T3 | 73 % | 76 % | No | No |
| R1 | 96 % | 96 % | No | **Sí** |
| R2 | 1 % | 1 % | No | No |

- **T1, cruce de medias.** Ganó, pero unas 4 de cada 100 pruebas a ciegas ganaron lo mismo o más, y solo se admitían 2. Casi todo viene de unas pocas subidas: sin sus 5 mejores operaciones habría perdido 384 €.
- **T2, ruptura.** Es la que más cerca quedó de convencer: ganó con caídas pequeñas. Aun así, entre 4 y 5 de cada 100 pruebas a ciegas la igualaron o superaron. Sin sus 5 mejores operaciones, la ganancia baja de 2.987 € a 740 €.
- **T3, impulso.** Una de cada cuatro pruebas a ciegas lo hizo igual o mejor. Su ganancia se explica por estar comprada mientras el mercado subía.
- **R1, caída en tendencia alcista.** Acertó 41 de 61 veces, pero cada acierto deja poco: 596 € en casi 9 años. Unas 4 de cada 100 pruebas a ciegas la igualaron.
- **R2, caída exagerada.** Perdió dinero. Compró caídas que siguieron cayendo, y la mitad de sus operaciones acabó en el stop. Falla cuatro de las cinco condiciones.

## El 90 % y el 98 %

**T1, T2 y R1 habrían aprobado con el límite del 90 %** que se propuso al principio, porque cumplen las otras cuatro condiciones. El usuario lo subió al 98 % antes de ejecutar nada.

La diferencia importa. Con cinco reglas inútiles e independientes, la probabilidad de que al menos una supere el 90 % por pura suerte es del 41 %. Con el 98 %, baja al 10 %. Por eso T1, T2 y R1 quedan como ideas por vigilar, no como reglas aprobadas.

## Límites de este informe

- La primera prueba al azar daba T2 por aprobada (99,8 % y 100 %). Sus compras duraban menos que las de la regla, 27 días frente a 37, y se había pedido una duración parecida. Al corregirlo, suspende. La corrección se hizo después de ver ese resultado y perjudica a T2.
- En T1 y T3 el azar sigue durando algo menos que la regla. Las dos suspenden también en la prueba original.
- BTC y ETH se eligieron hoy, sabiendo que han sobrevivido y subido. Eso favorece a las reglas que solo compran.
- No incluye impuestos ni el peor precio que se obtiene al vender deprisa.
- Lo que pasó entre 2018 y 2026 no dice lo que pasará después.
