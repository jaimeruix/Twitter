"""Fase 1: descarga velas diarias en euros, contrasta Coinbase con Kraken y bloquea los días sospechosos.
Tramo reciente: vela diaria de Coinbase contra vela diaria de Kraken (Kraken solo da las últimas 720).
Tramo antiguo: vela diaria de Coinbase contra la primera operación de Kraken tras cada medianoche (apertura y
cierre) y contra la vela semanal de Kraken (máximo y mínimo).
Solo lee datos públicos. Uso: python -m simulacion.fase1_datos [--descargar]
Sin --descargar usa la copia guardada en datos/, para que las fases siguientes trabajen siempre con lo mismo."""
import csv, sys, time
from concurrent.futures import ThreadPoolExecutor
from threading import Lock
from datetime import datetime, timezone
from pathlib import Path
from engine.data import get, DAY

DATOS = Path(__file__).parent / 'datos'
MONEDAS = ('BTC', 'ETH')
FUENTES = ('kraken', 'coinbase')
CAB_MEDIANOCHE = ('fecha', 'segundos_tras_medianoche', 'precio')
CAMPOS = ('apertura', 'maximo', 'minimo', 'cierre', 'volumen')
# Límites fijados antes de comparar las fuentes. No se tocan después de ver los resultados.
MAX_DIF_CIERRE = 0.005   # apertura y cierre: 0,5 %
MAX_DIF_EXTREMO = 0.02   # máximo y mínimo: 2 % (los picos de un instante varían más entre casas)
SALTO_MAX = 0.5          # un máximo o mínimo a más del 50 % del último cierre fiable se bloquea aunque coincidan
DIAS_CONFIRMAR = 3       # días seguidos y parecidos entre sí tras los que un precio nuevo se da por real
RETRASO_MAX = 600        # si Kraken tarda más de 10 minutos en operar tras medianoche, ese precio no sirve para contrastar
INICIO = 1514419200      # 2017-12-28, jueves: las semanas de Kraken empiezan en jueves
SEMANA = 7 * DAY


PAR = {'BTC': 'XBTEUR', 'ETH': 'ETHEUR'}


def dia(ts): return datetime.fromtimestamp(ts, timezone.utc).strftime('%Y-%m-%d')


def kraken(ruta, tries=6):
    for n in range(tries):
        r = get(f'https://api.kraken.com/0/public/{ruta}')
        if not r['error']: return next(v for k, v in r['result'].items() if k != 'last')
        time.sleep(5 * (n + 1))
    raise ValueError(r['error'])


def bajar_kraken(m, hoy, minutos=1440):
    """Velas ya cerradas: su final no puede pasar de la medianoche de hoy."""
    return [[int(x[0]), *map(float, x[1:5]), float(x[6])] for x in kraken(f'OHLC?pair={PAR[m]}&interval={minutos}')
            if x[0] + minutos * 60 <= hoy]


def bajar_medianoches(hasta):
    """Primera operación de Kraken tras cada medianoche, de INICIO a hasta[m] incluido. Se puede interrumpir y seguir."""
    candado, tareas = Lock(), []
    for m in MONEDAS:
        ruta = DATOS / f'{m}_kraken_medianoche.csv'
        if not ruta.exists(): escribir(ruta, CAB_MEDIANOCHE, [])
        hechos = leer_medianoches(m)
        tareas += [(t, m) for t in range(INICIO, hasta[m] + DAY, DAY) if t not in hechos]

    def una(tarea):
        t, m = tarea
        x = kraken(f'Trades?pair={PAR[m]}&since={t}&count=1')
        with candado, open(DATOS / f'{m}_kraken_medianoche.csv', 'a', encoding='utf-8') as f:
            f.write(f'{dia(t)},{x[0][2] - t:.0f},{float(x[0][0])}\n' if x else f'{dia(t)},,\n')
        time.sleep(0.5)

    with ThreadPoolExecutor(4) as p: list(p.map(una, sorted(tareas)))
    for m in MONEDAS:
        escribir(DATOS / f'{m}_kraken_medianoche.csv', CAB_MEDIANOCHE,
                 [[dia(t), '' if r is None else f'{r:.0f}', '' if x is None else x] for t, (r, x) in sorted(leer_medianoches(m).items())])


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


def bloquear_saltos(filas):
    """Caza un precio disparatado aunque salga igual en las dos fuentes. La referencia es el último cierre de un día
    limpio. Para no bloquear en cadena si se queda vieja, se acepta un precio nuevo cuando aguanta tres días
    limpios seguidos y parecidos entre sí. Esos tres días quedan bloqueados."""
    def lejos(velas, ref): return max(v[2] for v in velas) > ref * (1 + SALTO_MAX) or min(v[3] for v in velas) < ref * (1 - SALTO_MAX)
    ref = nuevo = None   # nuevo: último cierre del posible precio nuevo
    seguidos = 0
    for f in filas:
        velas = [v for v in (f['kraken'], f['coinbase']) if v]
        if not velas: continue
        limpio, cierre = not f['motivos'], velas[-1][4]
        if ref and lejos(velas, ref):
            f['motivos'].append('precio a más del 50 % del último cierre fiable')
            if not limpio: nuevo, seguidos = None, 0
            else:
                seguidos = seguidos + 1 if nuevo and not lejos(velas, nuevo) else 1
                nuevo = cierre
            if seguidos == DIAS_CONFIRMAR: ref, nuevo, seguidos = cierre, None, 0
        elif limpio: ref, nuevo, seguidos = cierre, None, 0
    return filas


def contrastar_antiguo(cb, medianoche, semanal):
    """Tramo sin velas diarias de Kraken. medianoche: {ts: (retraso, precio)}. semanal: velas de Kraken.
    'huecos' son las comprobaciones que no se pudieron hacer: ese día queda SIN CONTRASTAR."""
    por_dia, sem = {v[0]: v for v in cb}, {v[0]: v for v in semanal}
    filas = []
    for t in range(cb[0][0], cb[-1][0] + DAY, DAY):
        c = por_dia.get(t)
        mot = ['falta en coinbase'] if c is None else [f'{x} en coinbase' for x in fallos_propios(c)]
        huecos = []
        for campo, i, cuando in (('apertura', 1, t), ('cierre', 4, t + DAY)):
            retraso, precio = medianoche.get(cuando, (None, None))
            if retraso is None or retraso > RETRASO_MAX: huecos.append(f'{campo} sin precio de Kraken')
            elif c and dif(c[i], precio) > MAX_DIF_CIERRE: mot.append(f'{campo} difiere {dif(c[i], precio):.2%}')
        s = t // SEMANA * SEMANA
        dias = [por_dia[d] for d in range(s, s + SEMANA, DAY) if d in por_dia]
        if s not in sem or len(dias) < 7: huecos.append('sin semana completa para máximo y mínimo')
        elif c:
            for campo, i, f in (('maximo', 2, max), ('minimo', 3, min)):
                propio, ajeno = f(d[i] for d in dias), sem[s][i]
                if dif(propio, ajeno) <= MAX_DIF_EXTREMO: continue
                # Si el extremo raro es de Coinbase se sabe qué día fue. Si es de Kraken no, y cae la semana entera.
                if f(propio, ajeno) == ajeno: mot.append(f'{campo} semanal difiere {dif(propio, ajeno):.2%}, extremo de Kraken en día desconocido')
                elif dif(c[i], ajeno) > MAX_DIF_EXTREMO and f(c[i], ajeno) == c[i]: mot.append(f'{campo} difiere {dif(c[i], ajeno):.2%} de la semana de Kraken')
        filas.append({'ts': t, 'kraken': None, 'coinbase': c, 'motivos': mot, 'huecos': huecos})
    return filas


def revisar(m):
    """Todos los días de una moneda, con tramo, estado y motivos. Es lo que usan las fases siguientes."""
    kr, cb = leer('kraken', m), leer('coinbase', m)
    corte = kr[0][0]
    # La semana del corte necesita sus días posteriores para comparar máximos y mínimos.
    viejo = [f for f in contrastar_antiguo([v for v in cb if v[0] < corte + SEMANA], leer_medianoches(m), leer('kraken_semanal', m)) if f['ts'] < corte]
    nuevo = [{**f, 'huecos': []} for f in comparar(kr, [v for v in cb if v[0] >= corte])]
    filas = bloquear_saltos(viejo + nuevo)
    for f in filas:
        f['tramo'] = 'antiguo' if f['ts'] < corte else 'reciente'
        f['estado'] = 'BLOQUEADO' if f['motivos'] else 'SIN CONTRASTAR' if f['huecos'] else 'ok'
    return filas


def escribir(ruta, cab, filas):
    with open(ruta, 'w', newline='', encoding='utf-8') as f:
        w = csv.writer(f, lineterminator='\n'); w.writerow(cab); w.writerows(filas)


def leer(fuente, m):
    with open(DATOS / f'{m}_{fuente}.csv', encoding='utf-8') as f:
        return [[int(datetime.fromisoformat(r['fecha'] + 'T00:00:00+00:00').timestamp()), *(float(r[c]) for c in CAMPOS)]
                for r in csv.DictReader(f)]


def leer_medianoches(m):
    with open(DATOS / f'{m}_kraken_medianoche.csv', encoding='utf-8') as f:
        return {int(datetime.fromisoformat(r['fecha'] + 'T00:00:00+00:00').timestamp()):
                (float(r['segundos_tras_medianoche']), float(r['precio'])) if r['precio'] else (None, None) for r in csv.DictReader(f)}


def descargar():
    hoy = int(time.time()) // DAY * DAY   # la vela de hoy no ha terminado: fuera
    DATOS.mkdir(exist_ok=True)
    hasta = {}
    for m in MONEDAS:
        kr = bajar_kraken(m, hoy)
        hasta[m] = kr[0][0]
        for nombre, velas in (('kraken', kr), ('kraken_semanal', [v for v in bajar_kraken(m, hoy, 10080) if v[0] >= INICIO]),
                              ('coinbase', bajar_coinbase(m, INICIO, hoy))):
            escribir(DATOS / f'{m}_{nombre}.csv', ('fecha', *CAMPOS), [[dia(v[0]), *v[1:]] for v in velas])
    bajar_medianoches(hasta)


def main():
    if '--descargar' in sys.argv: descargar()
    for m in MONEDAS:
        filas = revisar(m)
        escribir(DATOS / f'{m}_revision.csv', ('fecha', 'tramo', 'estado', 'motivos'),
                 [[dia(f['ts']), f['tramo'], f['estado'], '; '.join(f['motivos'] + f['huecos'])] for f in filas])
        for tramo in ('antiguo', 'reciente'):
            x = [f for f in filas if f['tramo'] == tramo]
            print(f"\n{m} {tramo}: {dia(x[0]['ts'])} a {dia(x[-1]['ts'])}, {len(x)} días, " +
                  ', '.join(f"{sum(f['estado'] == e for f in x)} {e}" for e in ('ok', 'BLOQUEADO', 'SIN CONTRASTAR')))


if __name__ == '__main__': main()
