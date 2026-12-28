"""El filtro de datos tiene que cazar errores metidos a propósito y dejar pasar los días sanos."""
import random

from simulacion.fase1_datos import DAY, INICIO, SEMANA, bloquear_saltos, comparar, contrastar_antiguo


def velas(n=6): return [[i * DAY, 100.0, 105.0, 95.0, 101.0, 10.0] for i in range(1, n + 1)]


def motivos(kr, cb): return {f['ts'] // DAY: f['motivos'] for f in comparar(kr, cb) if f['motivos']}


def test_datos_sanos_no_se_bloquean():
    assert motivos(velas(), velas()) == {}


def test_caza_cada_tipo_de_error():
    kr, cb = velas(), velas()
    cb[0][4] = 101.6             # cierre 0,6 % distinto
    kr[1][2] = 99.0              # máximo por debajo de la apertura
    cb[2][5] = 0.0               # sin volumen
    kr[3][3] = 0.0               # precio cero
    del cb[4]                    # día perdido
    kr.append(list(kr[5]))       # día repetido
    m = motivos(kr, cb)
    assert set(m) == {1, 2, 3, 4, 5, 6}
    assert m[1][0].startswith('cierre difiere') and m[5] == ['falta en coinbase'] and m[6] == ['repetido en kraken']


def test_dia_que_falta_en_las_dos_tambien_se_ve():
    a, b = velas(), velas()
    del a[2], b[2]
    assert motivos(a, b) == {3: ['falta en kraken', 'falta en coinbase']}


def test_mismo_precio_falso_en_las_dos_se_bloquea():
    a, b = velas(), velas()
    for v in (a, b): v[3][2] = v[3][4] = 1e6
    assert [f['ts'] // DAY for f in bloquear_saltos(comparar(a, b)) if f['motivos']] == [4]


def antiguo(cambio=None):
    cb = [[INICIO + i * DAY, 100.0, 105.0, 95.0, 100.0, 10.0] for i in range(14)]
    noche = {INICIO + i * DAY: (5, 100.0) for i in range(15)}
    sem = [[INICIO + i * SEMANA, 100.0, 105.0, 95.0, 100.0, 70.0] for i in range(2)]
    if cambio: cambio(cb, noche, sem)
    f = contrastar_antiguo(cb, noche, sem)
    return ({i for i, x in enumerate(f) if x['motivos']}, {i for i, x in enumerate(f) if x['huecos']})


def test_tramo_antiguo():
    assert antiguo() == (set(), set())
    def cierre(cb, n, s): cb[3][4] = 101.0
    assert antiguo(cierre) == ({3}, set())
    def pico_coinbase(cb, n, s): cb[4][3] = 80.0       # se sabe el día
    assert antiguo(pico_coinbase) == ({4}, set())
    def pico_kraken(cb, n, s): s[0][3] = 80.0          # no se sabe: cae la semana
    assert antiguo(pico_kraken) == (set(range(7)), set())
    def kraken_parado(cb, n, s): n[INICIO + 5 * DAY] = (7200, 100.0)
    assert antiguo(kraken_parado) == (set(), {4, 5})   # cierre del 4 y apertura del 5
    def falta(cb, n, s): del cb[8]
    assert antiguo(falta) == ({8}, set(range(7, 14)))


def test_un_cierre_falso_no_bloquea_los_dias_siguientes():
    for falso in (1e6, 1.0):
        a, b = velas(10), velas(10)
        b[4][4] = falso
        assert [f['ts'] // DAY for f in bloquear_saltos(comparar(a, b)) if f['motivos']] == [5]


def test_la_regla_del_50_no_encadena():
    """Saltos enormes al azar, reales y falsos. Si un precio lleva ya 3 días limpios y estable, el siguiente no se bloquea."""
    regla = 'precio a más del 50 % del último cierre fiable'
    comprobados = 0
    for semilla in range(2000):
        r, a, b, p = random.Random(semilla), [], [], 100.0
        for i in range(60):
            if r.random() < .05: p *= r.choice((.3, 3))
            falso = r.choice((.01, 100)) if r.random() < .05 else 1
            v = [i * DAY, p * falso, p * falso * 1.01, p * falso * .99, p * falso, 10.0]
            a.append(v); b.append(list(v))
            if r.random() < .05: b[-1][4] = 1e6
        previos = [not f['motivos'] for f in comparar(a, b)]
        filas = bloquear_saltos(comparar(a, b))
        for i in range(3, 60):
            if all(previos[i - 3:i + 1]) and len({a[k][4] for k in range(i - 3, i + 1)}) == 1:
                comprobados += 1
                assert regla not in filas[i]['motivos']
    assert comprobados > 10000


def test_un_precio_nuevo_y_real_se_acepta_al_cuarto_dia():
    a, b = velas(12), velas(12)
    for v in a[4:] + b[4:]: v[1:5] = [x * 1.7 for x in v[1:5]]
    assert [f['ts'] // DAY for f in bloquear_saltos(comparar(a, b)) if f['motivos']] == [5, 6, 7]
