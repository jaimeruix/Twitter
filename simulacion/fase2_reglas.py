"""Fase 2: las 5 reglas, fijadas antes de ver ningún resultado. Solo usan cierres, nunca máximos ni mínimos.
Uso: python -m simulacion.fase2_reglas   (cuenta señales; no calcula ganancias ni pérdidas)"""
from datetime import datetime, timezone
from statistics import mean, pstdev
from simulacion.fase1_datos import MONEDAS, SALTO_MAX, dia, revisar

INICIOS = {'todos los datos': 0, 'desde feb 2018': int(datetime(2018, 2, 1, tzinfo=timezone.utc).timestamp())}

# c: cierres hasta hoy incluido (c[-1] es el de hoy). d: días que lleva abierta la posición.
# Cada regla: días de historia que necesita, stop bajo el precio de compra, condición de entrada y de salida.
REGLAS = {
    'T1 cruce de medias': (100, 0.15, lambda c: mean(c[-20:]) > mean(c[-100:]), lambda c, d: mean(c[-20:]) < mean(c[-100:])),
    'T2 ruptura': (56, 0.15, lambda c: c[-1] > max(c[-56:-1]), lambda c, d: c[-1] < min(c[-21:-1])),
    'T3 impulso': (91, 0.15, lambda c: c[-1] > c[-91] * 1.10, lambda c, d: c[-1] < c[-91]),
    'R1 caída en tendencia alcista': (200, 0.10, lambda c: c[-1] <= c[-6] * 0.90 and c[-1] > mean(c[-200:]),
                                     lambda c, d: c[-1] > mean(c[-10:]) or d >= 10),
    'R2 caída exagerada': (20, 0.10, lambda c: c[-1] < mean(c[-20:]) - 2 * pstdev(c[-20:]), lambda c, d: c[-1] >= mean(c[-20:]) or d >= 20),
}


def cierres(filas):
    """Por día: (ts, cierre, sirve_para_medias, sirve_para_comprar). Solo mira lo que se sabía al cerrar ese día."""
    out, ref = [], None
    for f in filas:
        c = f['coinbase'][4] if f['coinbase'] else None
        roto = c is None or c <= 0 or any('imposible' in m or 'cero' in m for m in f['motivos'])
        roto = roto or bool(ref and abs(c / ref - 1) > SALTO_MAX)
        comprobado = not any(m.startswith('cierre ') for m in f['motivos'] + f['huecos']) and 'falta en kraken' not in f['motivos']
        out.append((f['ts'], c, not roto, not roto and comprobado))
        if not roto: ref = c
    return out


def senales(dias, regla):
    """Lista de (ts, 'comprar' | 'vender') al cierre de cada día; se ejecuta en la vela siguiente. No aplica el stop.
    Solo compra cuando la condición pasa de no cumplirse a cumplirse entre dos cierres fiables."""
    necesita, _, entra, sale = REGLAS[regla]
    c, antes, desde, out = [], None, None, []
    for ts, cierre, medias, comprar in dias:
        if not medias: continue
        c.append(cierre)
        if len(c) < necesita: continue
        if desde is not None and sale(c, (ts - desde) // 86400):
            out.append((ts, 'vender')); desde = None
        elif desde is None and comprar and antes is False and entra(c):
            out.append((ts, 'comprar')); desde = ts
        if comprar: antes = entra(c)
    return out


def main():
    for m in MONEDAS:
        todo = cierres(revisar(m))
        print(f"\n{m}: {sum(not x[3] for x in todo)} días sin compras por el cierre, {sum(not x[2] for x in todo)} fuera de las medias")
        for nombre, ini in INICIOS.items():
            dias = [x for x in todo if x[0] >= ini]
            print(f'  {nombre}: desde {dia(dias[0][0])}')
            for r in REGLAS:
                s = [t for t, q in senales(dias, r) if q == 'comprar']
                print(f"    {r:32} {len(s):3} compras, primera {dia(s[0]) if s else '-'}")


if __name__ == '__main__': main()
