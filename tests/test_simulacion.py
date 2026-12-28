"""El filtro de datos tiene que cazar errores metidos a propósito y dejar pasar los días sanos."""
from simulacion.fase1_datos import comparar, DAY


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
