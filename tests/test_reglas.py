import random
from simulacion.fase1_datos import DAY
from simulacion.fase2_reglas import REGLAS, cierres, senales


def serie(n=900, semilla=1):
    r, p, out = random.Random(semilla), 100.0, []
    for i in range(n):
        p *= 1 + r.gauss(0.0005, 0.035); out.append((i * DAY, p, True, r.random() > .05))
    return out


def test_ninguna_regla_mira_al_futuro():
    d = serie()
    for r in REGLAS:
        todo = senales(d, r)
        assert todo
        for corte in range(150, 900, 37):
            assert senales(d[:corte], r) == [s for s in todo if s[0] < corte * DAY]


def test_nunca_compra_con_un_cierre_dudoso():
    d = serie(); malos = {x[0] for x in d if not x[3]}
    for r in REGLAS: assert not [t for t, q in senales(d, r) if q == 'comprar' and t in malos]


def test_solo_el_cierre_impide_comprar():
    def f(motivos=(), huecos=(), c=100.0): return {'ts': 0, 'coinbase': [0, 100, 105, 95, c, 1], 'motivos': list(motivos), 'huecos': list(huecos)}
    def compra(x): return cierres([f(), x])[1][3]
    assert compra(f(['minimo difiere 8.08%'])) and compra(f(['apertura difiere 1%']))
    assert compra(f(['maximo semanal difiere 9%, extremo de Kraken en día desconocido'], ['apertura sin precio de Kraken']))
    assert not compra(f(['cierre difiere 0.60%'])) and not compra(f(huecos=['cierre sin precio de Kraken'])) and not compra(f(c=200.0))
