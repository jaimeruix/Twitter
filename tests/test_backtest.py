"""Solo con precios inventados."""
import random
import pytest
from simulacion import fase3_backtest as b
from simulacion.fase1_datos import DAY
from simulacion.fase2_reglas import REGLAS, senales


def mk(precios):
    n = len(precios)
    return {'ts': [i * DAY for i in range(n)], 'compra': [precios[0], *precios[:-1]], 'venta': [precios[0], *precios[:-1]],
            'min': [min(a, c) for a, c in zip([precios[0], *precios[:-1]], precios)], 'min_sem': [None] * n, 'cierre': list(precios),
            'medias': [True] * n, 'fiable': [True] * n}


def azar(n=900, s=3):
    r, p, out = random.Random(s), 100.0, []
    for _ in range(n): p *= 1 + r.gauss(0.0005, 0.035); out.append(p)
    return mk(out)


def test_un_stop_normal_pierde_justo_el_medio_por_ciento_con_comisiones():
    M = mk([100.0] * 5 + [80.0] * 3)
    M['compra'][5] = M['venta'][5] = 100.0
    salida = b.recorrer(M, 2, None, 0.10)
    assert salida == (5, 90.0, 'stop')
    assert b.cuenta({'X': M}, {'X': [(2, *salida)]}, 0.10)[0]['ganancia'] == pytest.approx(-50)


def test_abrir_por_debajo_del_stop_pierde_mas():
    M = mk([100.0] * 5 + [80.0] * 3); M['compra'][5] = M['venta'][5] = 85.0
    s = b.recorrer(M, 2, None, 0.10)
    assert s == (5, 85.0, 'stop') and b.cuenta({'X': M}, {'X': [(2, *s)]}, 0.10)[0]['ganancia'] < -70


def test_minimo_semanal_dudoso_cae_en_el_primer_dia_abierto():
    M = mk([100.0] * 20)
    for i in range(7, 14): M['min_sem'][i] = 50.0
    assert b.recorrer(M, 9, 18, 0.10)[0] == 9     # comprada a mitad de semana
    assert b.recorrer(M, 3, 18, 0.10)[0] == 7     # ya abierta al empezar la semana
    assert b.recorrer(M, 14, 18, 0.10) == (18, 100.0, 'regla')


def test_sin_stop_opera_justo_donde_dice_la_fase_2():
    M = azar(); d = list(zip(M['ts'], M['cierre'], M['medias'], M['fiable']))
    for r in REGLAS:
        s = [(t // DAY + 1) for t, q in senales(d, r) if t < 899 * DAY]
        ops = b.operar(M, r, con_stop=False)
        assert [x for o in ops for x in ([o[0], o[1]] if o[3] == 'regla' else [o[0]])] == s


def test_con_stop_no_mira_al_futuro_y_coincide_con_recorrer():
    M = azar()
    for r in REGLAS:
        ops = b.operar(M, r)
        assert ops
        for o in ops:
            fin = o[0] + o[4]
            assert b.recorrer(M, o[0], fin if fin < 900 else None, REGLAS[r][1]) == tuple(o[1:4])
        corto = {k: v[:600] for k, v in M.items()}
        assert [o[:4] for o in b.operar(corto, r) if o[1] < 599] == [o[:4] for o in ops if o[1] < 599]


def test_las_cuentas_cuadran():
    Ms = {'A': azar(s=3), 'B': azar(s=4)}
    for r in REGLAS:
        h = b.cuenta(Ms, {m: b.operar(M, r) for m, M in Ms.items()}, REGLAS[r][1])
        v, inv = b.curva(Ms, h)
        assert v[-1] == pytest.approx(b.CUENTA + sum(x['ganancia'] for x in h))
        assert max(inv) < b.CUENTA


def test_azar_con_precio_plano_pierde_solo_comisiones():
    Ms = {'A': mk([100.0] * 900)}
    g, dur = b.al_azar(Ms, {'A': [(300, 320, 100.0, 'regla', 20)] * 5}, 'R2 caída exagerada', 50)
    assert all(-6 < x < -4 for x in g) and dur == 20   # 5 compras de unos 491 € al 0,2 %


def test_condiciones_fijadas():
    assert (b.RIESGO, b.COMISION, b.MIN_OPERACIONES, b.PRUEBAS, b.SUPERAR) == (0.005, 0.001, 30, 1000, 0.98)
