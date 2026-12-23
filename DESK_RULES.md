# Reglas de la mesa

Basadas en [checklists/risk-rules.md](checklists/risk-rules.md). Los números los eligió el usuario el 2026-12-23. El agente solo puede hacer una regla **más estricta** sin preguntar. Para relajarla, el usuario tiene que escribir el número nuevo.

## Modo

- Mercado: perpetuos. Las memecoins no se operan.
- Modo: **solo investigación y práctica**. Sin órdenes reales.
- Modo automático: **solo con dinero ficticio**, en el motor de `engine/`. Con dinero real, desactivado.
- Plataforma: sin decidir.

## Por operación

- Riesgo por operación: **2 % del efectivo para perpetuos**. Es la pérdida si el stop se ejecuta a su precio, sin contar comisiones ni deslizamiento.
- Toda orden lleva stop **desde que se coloca**, no después.
- El tamaño sale del stop: `tamaño = cuenta x riesgo % / distancia al stop`. Se calcula con `python examples/risk_calc.py`.
- Apalancamiento: **3x como máximo**.
- El stop tiene que saltar bastante antes de la liquidación. `risk_calc.py` lo comprueba.

## Por día y semana

- Pérdida diaria máxima: **4 % del efectivo para perpetuos**. Al alcanzarla, no se abren más operaciones hasta el día siguiente.
- Posiciones abiertas: **3 como máximo**. Por moneda: **1**.
- Aviso: 3 posiciones al 2 % suman un 6 % de riesgo. Si fallan todas el mismo día, se supera el límite diario del 4 %. El agente lo recuerda antes de abrir la tercera.
- Racha de pérdidas: tras **4** seguidas, la mitad del tamaño en las 10 operaciones siguientes.
- Revisión semanal: **3** cambios de reglas por semana como máximo, cada uno con los datos que lo justifican.

## Nunca

- Alejar un stop.
- Añadir dinero a una posición que va perdiendo.
- Operar en los 15 minutos alrededor de datos importantes de EE. UU. (IPC, empleo, FOMC), salvo que la estrategia esté hecha para eso.
- Dar a un agente una clave con permiso de retirada, una clave privada o una frase semilla.
- Desactivar una regla "solo por esta vez".

## Parada de emergencia

- `stop`: ninguna operación nueva. Las posiciones abiertas conservan sus stops.
- `flat`: cerrar todo ahora.
- `kill`: `flat` y, después, apagar todas las rutinas.
