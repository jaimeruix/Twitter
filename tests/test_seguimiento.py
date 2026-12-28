"""El seguimiento tiene que parar o avisar cuando algo cambia. Sin red: las descargas son inventadas a partir de los datos base."""
import copy
import pytest
from simulacion import fase1_datos as f1, seguimiento as s
from simulacion.fase1_datos import DAY, FUENTES, MONEDAS

FIN = s.ts('2026-12-27')


def fuente(dias, cambio=None):
    """Descarga inventada: los últimos 60 días reales y `dias` nuevos que suben un 1 % diario."""
    d = {}
    for m in MONEDAS:
        for x in FUENTES:
            v = f1.leer(x, m)[-60:]
            for i in range(1, dias + 1):
                p = f1.leer('coinbase', m)[-1][4] * 1.01 ** i
                v.append([FIN + i * DAY, p / 1.01, p * 1.001, p / 1.011, p, 10.0])
            d[m, x] = v
    if cambio: cambio(d)
    return lambda hoy: copy.deepcopy(d)


def mes(tmp, dias, cambio=None, h=None): return s.revisar_mes(h or s.huella(), tmp, FIN + (dias + 1) * DAY + 3600, fuente(dias, cambio))


def test_dos_meses_normales_y_repetir_no_cambia_nada(tmp_path):
    c, t = mes(tmp_path, 40); assert c == 0 and 'TODO BIEN' in t
    antes = (tmp_path / 'estado.json').read_text()
    c, _ = mes(tmp_path, 40); assert c == 0 and (tmp_path / 'estado.json').read_text() == antes
    c, t = mes(tmp_path, 70); assert c == 0
    assert 'comprada el' in t   # una subida así tiene que disparar alguna compra


def test_nada_anterior_al_inicio(tmp_path):
    c, t = mes(tmp_path, 0); assert c == 0 and 'no hay nada que calcular' in t
    velas, _ = s.actualizar(tmp_path, FIN + 71 * DAY, fuente(70)(0))
    Ms, _ = s.mercados(velas, s.ts(s.INICIO))
    for x in s.cuentas(Ms, s.ts(s.INICIO)).values():
        assert all(o['entrada'] > s.INICIO for o in x['cerradas'] + x['abiertas'])


def test_reglas_cambiadas_para(tmp_path):
    c, t = mes(tmp_path, 5, h='0' * 16)
    assert c == 2 and 'REVISIÓN PARADA' in t and 'Han cambiado las reglas' in t and not (tmp_path / 'estado.json').exists()


@pytest.mark.parametrize('nombre', [p.name for p in s.CONGELADOS])
def test_la_huella_cambia_si_se_toca_cualquier_archivo(tmp_path, monkeypatch, nombre):
    antes, copias = s.huella(), []
    for p in s.CONGELADOS:
        q = tmp_path / p.name; q.write_bytes(p.read_bytes() + (b' ' if p.name == nombre else b'')); copias.append(q)
    monkeypatch.setattr(s, 'CONGELADOS', copias)
    assert s.huella() != antes


def test_precio_antiguo_cambiado_avisa_y_mantiene_el_guardado(tmp_path):
    mes(tmp_path, 10); antes = (tmp_path / 'BTC_kraken.csv').read_text()
    def cambio(d): d['BTC', 'kraken'][-3][4] *= 1.001
    c, t = mes(tmp_path, 10, cambio)
    assert c == 1 and 'ALERTA' in t and 'ha cambiado precios ya guardados de BTC' in t
    assert (tmp_path / 'BTC_kraken.csv').read_text() == antes


def test_velas_guardadas_tocadas_a_mano_para(tmp_path):
    mes(tmp_path, 10); p = tmp_path / 'ETH_coinbase.csv'; p.write_text(p.read_text().replace('10.0', '11.0', 1))
    c, t = mes(tmp_path, 20); assert c == 2 and 'modificado las velas' in t


def test_sin_red_para_y_no_pierde_nada(tmp_path):
    mes(tmp_path, 10); antes = (tmp_path / 'estado.json').read_text()
    def caida(hoy): raise OSError('sin conexión')
    c, t = s.revisar_mes(s.huella(), tmp_path, FIN + 21 * DAY, caida)
    assert c == 2 and 'No se han podido descargar' in t and (tmp_path / 'estado.json').read_text() == antes


def test_dia_perdido_y_datos_atrasados_avisan(tmp_path):
    def falta(d): del d['ETH', 'kraken'][-4]
    c, t = mes(tmp_path, 10, falta); assert c == 1 and 'kraken no tiene ETH en 1 días' in t and 'falta en kraken' in t
    def atraso(d): del d['BTC', 'coinbase'][-2:]
    c, t = mes(tmp_path / 'b', 10, atraso) if (tmp_path / 'b').mkdir() is None else None
    assert c == 1 and 'Faltan datos recientes' in t


def test_precio_disparatado_sale_en_el_resumen(tmp_path):
    def loco(d): d['BTC', 'kraken'][-2][4] = d['BTC', 'kraken'][-2][2] = 1e6
    c, t = mes(tmp_path, 10, loco); assert 'cierre difiere' in t and 'BTC' in t


def test_vela_sin_cerrar_para(tmp_path):
    c, t = s.revisar_mes(s.huella(), tmp_path, FIN + 10 * DAY + 3600, fuente(10)); assert c == 2 and 'sin cerrar' in t
