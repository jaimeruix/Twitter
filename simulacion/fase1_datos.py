"""Fase 1: descarga velas diarias de Kraken y Coinbase (EUR), las compara y bloquea los días sospechosos.
Solo lee datos públicos. Uso: python -m simulacion.fase1_datos [--descargar]
Sin --descargar usa la copia guardada en datos/, para que las fases siguientes trabajen siempre con lo mismo."""
import csv, sys, time
from datetime import datetime, timezone
from pathlib import Path
from engine.data import get, DAY

DATOS = Path(__file__).parent / 'datos'
MONEDAS = ('BTC', 'ETH')
FUENTES = ('kraken', 'coinbase')
CAMPOS = ('apertura', 'maximo', 'minimo', 'cierre', 'volumen')
# Límites fijados antes de comparar las fuentes. No se tocan después de ver los resultados.
MAX_DIF_CIERRE = 0.005   # apertura y cierre: 0,5 %
MAX_DIF_EXTREMO = 0.02   # máximo y mínimo: 2 % (los picos de un instante varían más entre casas)
SALTO = 0.15             # movimiento diario que se revisa; solo se bloquea si las fuentes no coinciden


def dia(ts): return datetime.fromtimestamp(ts, timezone.utc).strftime('%Y-%m-%d')


def bajar_kraken(m, hoy):
    par = {'BTC': 'XBTEUR', 'ETH': 'ETHEUR'}[m]
    r = get(f'https://api.kraken.com/0/public/OHLC?pair={par}&interval=1440')
    if r['error']: raise ValueError(r['error'])
    filas = next(v for k, v in r['result'].items() if k != 'last')
    return [[int(x[0]), *map(float, x[1:5]), float(x[6])] for x in filas if x[0] < hoy]


def bajar_coinbase(m, desde, hoy):
    out = []
    while desde < hoy:
        fin = min(desde + 299 * DAY, hoy - DAY)
        a, b = (datetime.fromtimestamp(t, timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ') for t in (desde, fin))
        filas = get(f'https://api.exchange.coinbase.com/products/{m}-EUR/candles?granularity=86400&start={a}&end={b}')
        # Coinbase ordena [fecha, mínimo, máximo, apertura, cierre, volumen]
        out += [[t, o, h, l, c, v] for t, l, h, o, c, v in filas if desde <= t <= fin]
        desde = fin + DAY
        time.sleep(0.3)
    return sorted(out)


def fallos_propios(v):
    """Errores que se ven mirando una sola vela."""
    _, o, h, l, c, vol = v
    if min(o, h, l, c) <= 0: return ['precio cero o negativo']
    out = []
    if h < max(o, c, l) or l > min(o, c): out.append('máximo o mínimo imposible')
    if vol <= 0: out.append('sin volumen')
    return out


def dif(a, b): return abs(a - b) / ((a + b) / 2)


def comparar(kr, cb):
    """Una fila por día natural: {ts, kraken, coinbase, motivos}. Con algún motivo, el día queda bloqueado."""
    datos, motivos = {}, {}
    for nombre, velas in zip(FUENTES, (kr, cb)):
        datos[nombre] = {}
        for v in velas:
            if v[0] in datos[nombre]: motivos.setdefault(v[0], []).append(f'repetido en {nombre}')
            datos[nombre][v[0]] = v
    todos = [t for d in datos.values() for t in d]
    filas = []
    for t in range(min(todos), max(todos) + DAY, DAY):
        k, c, mot = datos['kraken'].get(t), datos['coinbase'].get(t), motivos.get(t, [])
        for nombre, v in zip(FUENTES, (k, c)):
            mot += [f'falta en {nombre}'] if v is None else [f'{x} en {nombre}' for x in fallos_propios(v)]
        if k and c and min(k[1:5] + c[1:5]) > 0:
            for i, campo in enumerate(CAMPOS[:4], 1):
                d = dif(k[i], c[i])
                if d > (MAX_DIF_CIERRE if i in (1, 4) else MAX_DIF_EXTREMO):
                    mot.append(f'{campo} difiere {d:.2%}')
        filas.append({'ts': t, 'kraken': k, 'coinbase': c, 'motivos': mot})
    return filas


def escribir(ruta, cab, filas):
    with open(ruta, 'w', newline='', encoding='utf-8') as f:
        w = csv.writer(f, lineterminator='\n'); w.writerow(cab); w.writerows(filas)


def leer(fuente, m):
    with open(DATOS / f'{m}_{fuente}.csv', encoding='utf-8') as f:
        return [[int(datetime.fromisoformat(r['fecha'] + 'T00:00:00+00:00').timestamp()), *(float(r[c]) for c in CAMPOS)]
                for r in csv.DictReader(f)]


def descargar():
    hoy = int(time.time()) // DAY * DAY   # la vela de hoy no ha terminado: fuera
    DATOS.mkdir(exist_ok=True)
    for m in MONEDAS:
        kr = bajar_kraken(m, hoy)
        for fuente, velas in zip(FUENTES, (kr, bajar_coinbase(m, kr[0][0], hoy))):
            escribir(DATOS / f'{m}_{fuente}.csv', ('fecha', *CAMPOS), [[dia(v[0]), *v[1:]] for v in velas])


def main():
    if '--descargar' in sys.argv: descargar()
    for m in MONEDAS:
        filas = comparar(leer('kraken', m), leer('coinbase', m))
        malos = [f for f in filas if f['motivos']]
        escribir(DATOS / f'{m}_revision.csv', ('fecha', 'estado', 'motivos'),
                 [[dia(f['ts']), 'BLOQUEADO' if f['motivos'] else 'ok', '; '.join(f['motivos'])] for f in filas])
        print(f"\n{m}: {dia(filas[0]['ts'])} a {dia(filas[-1]['ts'])}, {len(filas)} días, {len(malos)} bloqueados")
        ambos = [f for f in filas if f['kraken'] and f['coinbase']]
        for i, campo in enumerate(CAMPOS[:4], 1):
            d = sorted((dif(f['kraken'][i], f['coinbase'][i]), f['ts']) for f in ambos)
            print(f'  {campo:9} dif. típica {d[len(d) // 2][0]:.3%}, 99 % por debajo de {d[int(len(d) * .99)][0]:.3%}, peor {d[-1][0]:.2%} ({dia(d[-1][1])})')
        for f in malos: print('  BLOQUEADO', dia(f['ts']), '; '.join(f['motivos']))
        for a, b in zip(ambos, ambos[1:]):
            s = [b[x][4] / a[x][4] - 1 for x in FUENTES]
            if max(map(abs, s)) > SALTO: print(f"  salto {dia(b['ts'])}: kraken {s[0]:+.1%}, coinbase {s[1]:+.1%}")
        for x in FUENTES: print(f"  {x}: {ambos[0][x][4]:.2f} -> {ambos[-1][x][4]:.2f} EUR, mín {min(f[x][3] for f in ambos):.2f}, máx {max(f[x][2] for f in ambos):.2f}, volumen mínimo {min(f[x][5] for f in ambos):.2f}")


if __name__ == '__main__': main()
