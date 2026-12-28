"""Seguimiento mensual de T1, T2 y R1 con dinero ficticio. Solo lee precios públicos: sin claves y sin órdenes.
Uso: python -m simulacion.seguimiento --huella HUELLA     revisión del mes
     python -m simulacion.seguimiento --ver-huella        huella de reglas, motor, condiciones y datos base
Salida 0: todo bien. Salida 1: revisión hecha, pero con alertas. Salida 2: revisión parada, sin calcular."""
import csv, hashlib, json, sys, tempfile, time
from pathlib import Path
from simulacion import fase1_datos as f1, fase3_backtest as f3
from simulacion.fase1_datos import CAMPOS, DAY, FUENTES, MONEDAS, dia
from simulacion.fase2_reglas import REGLAS

AQUI = Path(__file__).parent
BASE = AQUI / 'datos'
CARPETA = AQUI / 'seguimiento'
INICIO = '2026-12-28'   # las señales cuentan desde el cierre de este día
SEGUIDAS = [r for r in REGLAS if r[:2] in ('T1', 'T2', 'R1')]
CONGELADOS = [AQUI / x for x in ('CONDICIONES.md', 'fase1_datos.py', 'fase2_reglas.py', 'fase3_backtest.py', 'seguimiento.py')]


class Parada(Exception):
    """Algo impide fiarse del resultado: no se calcula nada."""


def ts(fecha): return int(f1.datetime.fromisoformat(fecha + 'T00:00:00+00:00').timestamp())
def sha(ruta): return hashlib.sha256(ruta.read_bytes()).hexdigest()


def huella():
    datos = sorted(p for p in BASE.glob('*.csv') if 'revision' not in p.name)
    return hashlib.sha256('\n'.join(f'{p.name} {sha(p)}' for p in CONGELADOS + datos).encode()).hexdigest()[:16]


def nuevas(carpeta, m, fuente):
    ruta = carpeta / f'{m}_{fuente}.csv'
    if not ruta.exists(): return []
    with open(ruta, encoding='utf-8') as f: return [[ts(r['fecha']), *(float(r[c]) for c in CAMPOS)] for r in csv.DictReader(f)]


def bajar(hoy):
    return {(m, x): f1.bajar_kraken(m, hoy) if x == 'kraken' else f1.bajar_coinbase(m, hoy - 700 * DAY, hoy) for m in MONEDAS for x in FUENTES}


def actualizar(carpeta, hoy, descarga):
    """Compara lo descargado con lo guardado y añade los días nuevos. Lo guardado nunca se reescribe. Devuelve (velas, alertas)."""
    velas, alertas = {}, []
    guardadas = {k: f1.leer(k[1], k[0]) + nuevas(carpeta, *k) for k in descarga}
    for k, filas in descarga.items():
        if not filas: raise Parada(f'{k[1]} no ha devuelto velas de {k[0]}')
        if filas[-1][0] >= hoy: raise Parada(f'{k[1]} {k[0]} incluye una vela sin cerrar')
    ultimo = max(v[-1][0] for v in guardadas.values())
    hasta = min(filas[-1][0] for filas in descarga.values())
    if hasta < hoy - DAY: alertas.append(f'Faltan datos recientes: solo hay velas de las dos casas hasta el {dia(hasta)}')
    for (m, x), filas in descarga.items():
        antes = {v[0]: v for v in guardadas[m, x]}
        cambios = [v[0] for v in filas if v[0] <= ultimo and v[0] >= guardadas[m, x][0][0] and (v[0] not in antes or antes[v[0]][1:5] != v[1:5])]
        if cambios: alertas.append(f'{x} ha cambiado precios ya guardados de {m} en {len(cambios)} días ({", ".join(map(dia, cambios[:5]))}). Se mantienen los guardados')
        anadir = [v for v in filas if ultimo < v[0] <= hasta]
        faltan = [t for t in range(ultimo + DAY, hasta + DAY, DAY) if t not in {v[0] for v in anadir}]
        if faltan: alertas.append(f'{x} no tiene {m} en {len(faltan)} días ({", ".join(map(dia, faltan[:5]))}). Quedan bloqueados')
        velas[m, x] = nuevas(carpeta, m, x) + anadir
    return velas, alertas


def mercados(velas, inicio):
    """Datos base más los nuevos, pasados por el filtro y el motor congelados. Antes del inicio no se puede comprar."""
    Ms, dudosos = {}, []
    original = f1.DATOS
    with tempfile.TemporaryDirectory() as d:
        try:
            for p in BASE.glob('*.csv'): (Path(d) / p.name).write_bytes(p.read_bytes())
            for (m, x), filas in velas.items():
                f1.escribir(Path(d) / f'{m}_{x}.csv', ('fecha', *CAMPOS), [[dia(v[0]), *v[1:]] for v in f1.leer(x, m) + filas])
            f1.DATOS = Path(d)
            for m in MONEDAS:
                M = f3.mercado(m, 0)
                previo = max((i for i, t in enumerate(M['ts']) if t < inicio and M['fiable'][i]), default=0)
                M['fiable'] = [f and i >= previo for i, f in enumerate(M['fiable'])]   # el día previo solo sirve para ver si la señal es nueva
                Ms[m] = M
                dudosos += [(dia(f['ts']), m, '; '.join(f['motivos'] + f['huecos'])) for f in f1.revisar(m) if f['ts'] >= inicio and f['estado'] != 'ok']
        finally: f1.DATOS = original
    return Ms, dudosos


def cuentas(Ms, inicio):
    """Resultado de cada regla desde el inicio. Las operaciones 'final' son posiciones que siguen abiertas."""
    tiempos = Ms['BTC']['ts']
    if any(M['ts'] != tiempos for M in Ms.values()): raise Parada('BTC y ETH no tienen los mismos días')
    if tiempos[-1] <= inicio: return {}
    i0, out = tiempos.index(inicio) + 1, {}
    idx, fin = f3.aguantar({m: {k: v[i0:] for k, v in M.items()} for m, M in Ms.items()})
    for r in SEGUIDAS:
        h = f3.cuenta(Ms, {m: f3.operar(M, r) for m, M in Ms.items()}, REGLAS[r][1])
        if any(o['entrada'] < i0 for o in h): raise Parada(f'{r} tiene una compra anterior al inicio')
        v, inv = f3.curva(Ms, h)
        media = sum(inv[i0:]) / len(inv[i0:])
        ops = [{'moneda': o['moneda'], 'entrada': dia(tiempos[o['entrada']]), 'salida': dia(tiempos[o['salida']]), 'motivo': o['motivo'],
                'compra': o['compra'], 'venta': o['venta'], 'ganancia': round(o['ganancia'], 2)} for o in h]
        out[r] = {'saldo': v[-1], 'peor_caida': f3.peor_caida(v[i0:]), 'invertido_medio': media,
                  'aguantar_igual': media / (sum(idx) / len(idx)) * (fin - 1),
                  'cerradas': [o for o in ops if o['motivo'] != 'final'], 'abiertas': [o for o in ops if o['motivo'] == 'final']}
    return out


def texto(hoy, estado, alertas, res=None, dudosos=(), ultimo=None, desde=None):
    L = [f'# Seguimiento ficticio: revisión del {dia(hoy)}', '', f'**ESTADO: {estado}**', '']
    if alertas: L += ['## Alertas', ''] + [f'- {a}' for a in alertas] + ['']
    if res is None: return '\n'.join(L + ['No se ha calculado ningún resultado. Los números de la revisión anterior siguen siendo los últimos válidos.', ''])
    L += [f'Dinero ficticio, sin órdenes. Cuenta desde el cierre del {INICIO}. Última vela cerrada: {dia(ultimo)}.', '']
    if not res: return '\n'.join(L + ['Todavía no hay ninguna vela posterior al inicio, así que no hay nada que calcular.', ''])
    L += ['| Regla | Saldo | Ganancia | Peor caída | Operaciones cerradas | Aguantar la misma cantidad |', '|---|---|---|---|---|---|']
    for r, x in res.items():
        L.append(f"| {r} | {x['saldo']:.2f} € | {x['saldo'] - f3.CUENTA:+.2f} € | {x['peor_caida']:.1%} | {len(x['cerradas'])} | {x['aguantar_igual']:+.2f} € |")
    L += ['', '## Operaciones desde la revisión anterior', '']
    ops = [(r, o) for r, x in res.items() for o in x['cerradas'] if desde is None or ts(o['salida']) > desde]
    L += [f"- {r}: {o['moneda']}, comprada el {o['entrada']} a {o['compra']:.2f} € y vendida el {o['salida']} a {o['venta']:.2f} € ({o['motivo']}): {o['ganancia']:+.2f} €" for r, o in ops] or ['Ninguna cerrada.']
    L += ['', '## Posiciones abiertas', '']
    L += [f"- {r}: {o['moneda']}, comprada el {o['entrada']} a {o['compra']:.2f} €. Si se vendiera ahora: {o['ganancia']:+.2f} €" for r, x in res.items() for o in x['abiertas']] or ['Ninguna.']
    L += ['', '## Días dudosos desde la revisión anterior', '']
    L += [f'- {d}, {m}: {q}' for d, m, q in dudosos if desde is None or ts(d) > desde] or ['Ninguno.']
    for r, x in res.items():
        n = len(x['cerradas'])
        if n >= f3.MIN_OPERACIONES: L += ['', f"**{r} ha llegado a {n} operaciones.** " + ('No gana dinero: queda DESCARTADA.' if x['saldo'] <= f3.CUENTA else 'Toca repetir las 5 condiciones solo con datos nuevos.')]
    return '\n'.join(L + [''])


def revisar_mes(esperada, carpeta=CARPETA, ahora=None, descargar=bajar, inicio=INICIO):
    """Hace la revisión y guarda el resumen. Devuelve (código de salida, resumen)."""
    hoy = int(time.time() if ahora is None else ahora) // DAY * DAY
    carpeta.mkdir(exist_ok=True)
    ruta, estado = carpeta / f'resumen_{dia(hoy)}.md', carpeta / 'estado.json'
    try:
        if huella() != esperada: raise Parada(f'Han cambiado las reglas, el motor, las condiciones o los datos base: huella {huella()}, se esperaba {esperada}')
        previo = json.loads(estado.read_text(encoding='utf-8')) if estado.exists() else None
        rutas = [carpeta / f'{m}_{x}.csv' for m in MONEDAS for x in FUENTES]
        if previo is None and any(p.exists() for p in rutas): raise Parada('Hay velas guardadas, pero falta estado.json')
        if previo and any(not p.exists() or sha(p) != previo['velas'][p.name] for p in rutas): raise Parada('Alguien ha modificado las velas guardadas por el seguimiento')
        try: descarga = descargar(hoy)
        except Exception as e: raise Parada(f'No se han podido descargar los datos: {type(e).__name__}: {e}')
        velas, alertas = actualizar(carpeta, hoy, descarga)
        Ms, dudosos = mercados(velas, ts(inicio))
        res = cuentas(Ms, ts(inicio))
        for r, x in (previo or {}).get('cerradas', {}).items():
            if res.get(r, {}).get('cerradas', [])[:len(x)] != x: raise Parada(f'{r}: las operaciones ya anotadas no salen igual al recalcularlas')
        desde = ts(previo['ultimo']) if previo else None
        if desde and hoy - desde > 40 * DAY: alertas.append(f'La revisión anterior llegaba al {previo["ultimo"]}: se ha saltado alguna. Este resumen cubre todo el hueco')
    except Exception as e:
        alertas = [str(e) if isinstance(e, Parada) else f'Error inesperado: {type(e).__name__}: {e}']
        t = texto(hoy, 'ALERTA, REVISIÓN PARADA', alertas)
        ruta.write_text(t, encoding='utf-8')
        return 2, t
    for (m, x), filas in velas.items(): f1.escribir(carpeta / f'{m}_{x}.csv', ('fecha', *CAMPOS), [[dia(v[0]), *v[1:]] for v in filas])
    ultimo = Ms['BTC']['ts'][-1]
    estado.write_text(json.dumps({'ultimo': dia(ultimo), 'velas': {p.name: sha(p) for p in rutas}, 'cerradas': {r: x['cerradas'] for r, x in res.items()}}, indent=1, ensure_ascii=False) + '\n', encoding='utf-8')
    t = texto(hoy, 'ALERTA, REVISAR' if alertas else 'TODO BIEN', alertas, res, dudosos, ultimo, desde)
    ruta.write_text(t, encoding='utf-8')
    return (1 if alertas else 0), t


if __name__ == '__main__':
    if '--ver-huella' in sys.argv: print(huella()); sys.exit()
    if '--huella' not in sys.argv: sys.exit('Falta --huella')
    codigo, resumen = revisar_mes(sys.argv[sys.argv.index('--huella') + 1])
    print(resumen); sys.exit(codigo)
