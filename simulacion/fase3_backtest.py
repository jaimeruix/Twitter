"""Fase 3: backtest de las 5 reglas con las condiciones de CONDICIONES.md. Solo dinero ficticio, sin órdenes.
Uso: python -m simulacion.fase3_backtest   (guarda resultados.json y operaciones.csv)"""
import csv, json, random
from pathlib import Path
from simulacion.fase1_datos import DAY, MONEDAS, RETRASO_MAX, SEMANA, dia, leer, leer_medianoches, revisar
from simulacion.fase2_reglas import INICIOS, REGLAS, cierres

CUENTA, RIESGO, COMISION = 10000.0, 0.005, 0.001
MIN_OPERACIONES, PRUEBAS, SUPERAR, SEMILLA = 30, 1000, 0.98, 2026


def mercado(m, ini):
    """Listas por día: fecha, apertura para comprar y vender (la peor de las dos casas), mínimo, cierre y fiabilidad."""
    noche, sem = leer_medianoches(m), {v[0]: v for v in leer('kraken_semanal', m)}
    M = {k: [] for k in ('ts', 'compra', 'venta', 'min', 'min_sem', 'cierre', 'medias', 'fiable')}
    filas = revisar(m)
    for f, (ts, c, medias, fiable) in zip(filas, cierres(filas)):
        if ts < ini: continue
        ap, mi, sm = [f['coinbase'][1]], f['coinbase'][3], None
        if f['kraken']: ap.append(f['kraken'][1]); mi = min(mi, f['kraken'][3])
        else:
            retraso, precio = noche.get(ts, (None, None))
            if retraso is not None and retraso <= RETRASO_MAX: ap.append(precio)
            if any(x.startswith('minimo semanal') for x in f['motivos']): sm = sem[ts // SEMANA * SEMANA][3]
        for k, v in zip(M, (ts, max(ap), min(ap), mi, sm, c, medias, fiable)): M[k].append(v)
    return M


def recorrer(M, e, fin, pct):
    """Posición comprada en la apertura del día e y con venta prevista en la apertura del día fin (o None: hasta el final).
    Devuelve (día de salida, precio, motivo)."""
    n, stop = len(M['ts']), M['compra'][e] * (1 - pct)
    for i in range(e, n if fin is None else fin):
        s = salta_stop(M, e, i, stop)
        if s: return i, s, 'stop'
    return (n - 1, M['cierre'][-1], 'final') if fin is None else (fin, M['venta'][fin], 'regla')


def salta_stop(M, e, i, stop):
    """Precio de venta si el día i salta el stop de una posición abierta el día e; si no, None."""
    if i > e and M['venta'][i] <= stop: return M['venta'][i]   # ya abrió por debajo
    minimo = M['min'][i]
    if M['min_sem'][i] is not None and (i == e or M['ts'][i] % SEMANA == 0): minimo = min(minimo, M['min_sem'][i])
    return stop if minimo <= stop else None


def operar(M, regla, con_stop=True):
    """Operaciones de una regla en una moneda: (entrada, salida, precio de salida, motivo, duración sin stop)."""
    necesita, pct, entra, sale = REGLAS[regla]
    n, c, hist, ops = len(M['ts']), [], [], []
    antes, pos, comprar, vender, pendientes = None, None, False, False, []
    for i in range(n):
        if vender: ops.append([pos[0], i, M['venta'][i], 'regla', i - pos[0]]); pos, vender = None, False
        if comprar: pos, comprar = (i, i - 1, M['compra'][i] * (1 - pct)), False
        if pos and con_stop:
            s = salta_stop(M, pos[0], i, pos[2])
            if s:
                ops.append([pos[0], i, s, 'stop', None]); pendientes.append((ops[-1], pos[1])); pos = None
        if not M['medias'][i]: continue
        c.append(M['cierre'][i]); hist.append(i)
        if len(c) < necesita: continue
        for p in pendientes[:]:   # cuánto habría durado sin stop: solo sirve para las pruebas al azar
            if sale(c, i - p[1]) and i + 1 < n: p[0][4] = i + 1 - p[0][0]; pendientes.remove(p)
        ultimo, es = i == n - 1, entra(c)
        if pos and sale(c, i - pos[1]): vender = not ultimo
        elif not pos and M['fiable'][i] and antes is False and es: comprar = not ultimo
        if M['fiable'][i]: antes = es
    if pos: ops.append([pos[0], n - 1, M['cierre'][-1], 'final', None])
    for o in ops:
        if o[4] is None: o[4] = n - o[0]
    return ops


def cuenta(Ms, ops, pct):
    """Aplica tamaño y comisiones en orden. ops: {moneda: [(entrada, salida, precio, motivo, ...)]}.
    Devuelve lista de operaciones con unidades y ganancia."""
    hechas, abiertas, cobrado = [], [], CUENTA
    for e, m, o in sorted(((o[0], m, o) for m in ops for o in ops[m]), key=lambda x: (x[0], x[1])):
        for h in abiertas[:]:
            if h['salida'] < e or (h['salida'] == e and h['motivo'] == 'regla'): cobrado += h['ganancia']; abiertas.remove(h)
        valor = cobrado
        for h in abiertas:   # se valoran al último cierre conocido
            p = h['compra'] if h['entrada'] == e else Ms[h['moneda']]['cierre'][e - 1]
            valor += h['uds'] * (p - h['compra'] * (1 + COMISION))
        p = Ms[m]['compra'][e]
        uds = valor * RIESGO / (p * pct + COMISION * (p + p * (1 - pct)))
        hechas.append({'moneda': m, 'entrada': e, 'salida': o[1], 'compra': p, 'venta': o[2], 'motivo': o[3], 'uds': uds,
                       'riesgo': valor * RIESGO, 'ganancia': uds * (o[2] * (1 - COMISION) - p * (1 + COMISION))})
        abiertas.append(hechas[-1])
    return hechas


def curva(Ms, hechas):
    """Valor de la cuenta y euros invertidos al cierre de cada día."""
    n = len(next(iter(Ms.values()))['ts'])
    v, inv = [CUENTA] * n, [0.0] * n
    for h in hechas:
        c = Ms[h['moneda']]['cierre']
        for i in range(h['entrada'], h['salida']):
            v[i] += h['uds'] * (c[i] - h['compra'] * (1 + COMISION)); inv[i] += h['uds'] * c[i]
        for i in range(h['salida'], n): v[i] += h['ganancia']
    return v, inv


def peor_caida(v):
    alto, peor = CUENTA, 0.0
    for x in v: alto = max(alto, x); peor = max(peor, 1 - x / alto)
    return peor


def aguantar(Ms):
    """Valor por euro puesto el primer día, mitad en cada moneda (con comisión de compra), y valor final ya vendido."""
    k = len(Ms)
    idx = [sum(M['cierre'][i] / (M['compra'][0] * (1 + COMISION)) for M in Ms.values()) / k for i in range(len(next(iter(Ms.values()))['ts']))]
    return idx, idx[-1] * (1 - COMISION)


def al_azar(Ms, ops, regla, veces=PRUEBAS):
    """Ganancia de cada prueba con fechas al azar. Devuelve (ganancias, duración real media en días)."""
    r, pct, necesita, out, dur = random.Random(SEMILLA), REGLAS[regla][1], REGLAS[regla][0], [], []
    for _ in range(veces):
        plan = {}
        for m, lista in ops.items():
            M, n, d = Ms[m], len(Ms[m]['ts']), [o[4] for o in lista]
            r.shuffle(d)
            libres = n - necesita - sum(d)
            if libres < 0: raise ValueError(f'{regla} {m}: las duraciones no caben')
            cortes, usado, plan[m], previo = sorted(r.randint(0, libres) for _ in d), 0, [], -1
            for hueco, x in zip(cortes, d):
                e = max(necesita + hueco + usado, previo); usado += x
                while e < n and not M['fiable'][e - 1]: e += 1
                if e >= n: continue
                fin = e + x if e + x < n else None
                s = recorrer(M, e, fin, pct); plan[m].append((e, *s)); previo = e + x
                dur.append(s[0] - e)
        out.append(sum(h['ganancia'] for h in cuenta(Ms, plan, pct)))
    return out, sum(dur) / len(dur)


def evaluar(Ms, regla):
    pct = REGLAS[regla][1]
    ops = {m: operar(M, regla) for m, M in Ms.items()}
    hechas = cuenta(Ms, ops, pct)
    v, inv = curva(Ms, hechas)
    idx, fin = aguantar(Ms)
    gana, media, mitad = v[-1] - CUENTA, sum(inv) / len(inv), len(v) // 2
    puesto = media / (sum(idx) / len(idx))
    azar, dur_azar = al_azar(Ms, ops, regla)
    superadas = sum(a < gana for a in azar) / len(azar)
    r = {'ganancia': gana, 'operaciones': len(hechas), 'aciertos': sum(h['ganancia'] > 0 for h in hechas),
         'por_moneda': {m: sum(h['ganancia'] for h in hechas if h['moneda'] == m) for m in Ms},
         'stops': sum(h['motivo'] == 'stop' for h in hechas), 'peor_operacion': min(h['ganancia'] for h in hechas),
         'peor_operacion_vs_riesgo': max(-h['ganancia'] / h['riesgo'] for h in hechas),
         'comisiones': sum(COMISION * h['uds'] * (h['compra'] + h['venta']) for h in hechas),
         'peor_caida': peor_caida(v), 'invertido_medio': media, 'invertido_max': max(inv),
         'mitades': [v[mitad - 1] - CUENTA, v[-1] - v[mitad - 1]], 'corte': dia(next(iter(Ms.values()))['ts'][mitad]),
         'aguantar_igual': puesto * (fin - 1), 'aguantar_igual_caida': peor_caida([CUENTA + puesto * (x - 1) for x in idx]),
         'azar_superadas': superadas, 'azar_mediana': sorted(azar)[len(azar) // 2], 'azar_98': sorted(azar)[int(len(azar) * SUPERAR)],
         'dias_media': sum(h['salida'] - h['entrada'] for h in hechas) / len(hechas), 'dias_media_azar': dur_azar}
    r['condiciones'] = [gana > 0, gana > r['aguantar_igual'], min(r['mitades']) > 0, len(hechas) >= MIN_OPERACIONES, superadas >= SUPERAR]
    return r, hechas


def main():
    res, filas = {}, []
    for version, ini in INICIOS.items():
        Ms = {m: mercado(m, ini) for m in MONEDAS}
        idx, fin = aguantar(Ms)
        res[version] = {'aguantar_100': {'ganancia': CUENTA * (fin - 1), 'peor_caida': peor_caida([CUENTA * x for x in idx])}, 'reglas': {}}
        for regla in REGLAS:
            r, hechas = evaluar(Ms, regla)
            res[version]['reglas'][regla] = r
            for h in hechas:
                ts = Ms[h['moneda']]['ts']
                filas.append([version, regla, h['moneda'], dia(ts[h['entrada']]), dia(ts[h['salida']]), h['motivo'],
                              *(round(h[k], 6 if k == 'uds' else 2) for k in ('compra', 'venta', 'uds', 'ganancia'))])
    res['aprobadas'] = [r for r in REGLAS if all(all(res[v]['reglas'][r]['condiciones']) for v in INICIOS)]
    aqui = Path(__file__).parent
    (aqui / 'resultados.json').write_text(json.dumps(res, indent=1, ensure_ascii=False) + '\n', encoding='utf-8')
    with open(aqui / 'operaciones.csv', 'w', newline='', encoding='utf-8') as f:
        w = csv.writer(f, lineterminator='\n')
        w.writerow(('version', 'regla', 'moneda', 'entrada', 'salida', 'motivo', 'compra', 'venta', 'unidades', 'ganancia')); w.writerows(filas)
    print(json.dumps(res, indent=1, ensure_ascii=False))


if __name__ == '__main__': main()
