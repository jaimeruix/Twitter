"""Builds the single-file dashboard. All values are inserted as escaped text."""
import json
from datetime import datetime, timezone
from html import escape as h

NAMES = {'flow': 'Flujo de órdenes', 'momentum': 'Momento', 'volatility': 'Volatilidad', 'whales': 'Operaciones grandes'}
MARKS = ['Gana dinero antes de 2024', 'Gana dinero en el examen (desde 2024)', 'Mejor que comprar y mantener, según el riesgo', 'Mejor que el 95 % de señales al azar', 'Gana en 6 de 10 tramos']
D = lambda t: datetime.fromtimestamp(t, timezone.utc).strftime('%Y-%m-%d')


def num(x, d=0): return f'{x:,.{d}f}'.replace(',', ' ').replace('.', ',').replace(' ', '.')
def pct(x, d=1): return f'{"+" if x > 0 else ""}{num(100 * x, d)} %'
def table(head, rows, empty):
    if not rows: return f'<p class="mut">{h(empty)}</p>'
    return '<div class="scroll"><table><tr>' + ''.join(f'<th>{h(x)}</th>' for x in head) + '</tr>' + ''.join('<tr>' + ''.join(f'<td>{h(str(c))}</td>' for c in r) + '</tr>' for r in rows) + '</table></div>'
def tile(label, value, note): return f'<div class="tile"><div class="mut">{h(label)}</div><div class="big">{h(value)}</div><div class="mut">{h(note)}</div></div>'


def page(v):
    bt, acc = v['bt'], v['accounts']; pos, closed, tiles = [], [], []
    for k, a in acc.items():
        s, name = a['s'], {'motor': 'Motor', 'canal': 'Canal'}[k]
        last = s['curve'][-2][1] if len(s['curve']) > 1 else 1000
        dd = 1 - a['equity'] / s['peak']
        tiles.append(tile(f'{name}: dinero ficticio', f"{num(a['equity'], 2)} $", f"Último día {pct(a['equity'] / last - 1)} · bajo máximo {num(100 * dd, 1)} % · costes {num(s['fees'], 2)} $" + (' · PARADO por caída' if s['halted'] else '')))
        pos += [[name, m, 'Sube' if p['side'] > 0 else 'Baja', num(p['units'] * p['entry'], 0) + ' $', num(p['entry'], 4), num(p['stop'], 4), num(p['side'] * p['units'] * (p['last'] - p['entry']) - p['paid'], 2) + ' $'] for m, p in s['pos'].items()]
        closed += [[name, t[0], 'Sube' if t[1] > 0 else 'Baja', D(t[2]), D(t[3]), num(t[6], 2) + ' $'] for t in s['trades'][-8:]]
    tiles.append(tile('BTC comprado el mismo día', f"{num(v['bench'][-1][1], 2)} $" if v['bench'] else 'Sin datos aún', 'Referencia con 1.000 $'))
    tiles.append(tile('Mercados con datos', f"{v['markets']}", f"{len(v['failed'])} fallidos · respuesta mediana {v['latency'] or '-'} ms"))
    f = lambda x: '-' if x is None else num(x, 2)
    mods = [[NAMES[k], f"{n} mercados", num(bt['solo'][k]['final']) + ' $'] for k, n in v['active'].items()] + [['Arbitraje', f"{len(v['arb'])} monedas", 'Solo vigila'], ['Enrutador', 'Combina los módulos', num(bt['exam']['final']) + ' $']]
    ok = sum(bt['marks'])
    return f'''<!DOCTYPE html><html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Mesa simulada</title><style>
:root{{color-scheme:light;--bg:#f6f6f6;--s:#fff;--t:#191919;--m:#666;--g:#e3e3e3;--a:#257de0;--b:#f47230}}
@media(prefers-color-scheme:dark){{:root{{color-scheme:dark;--bg:#101010;--s:#191919;--t:#efefef;--m:#9c9c9c;--g:#333;--a:#338ced;--b:#e76624}}}}
*{{box-sizing:border-box}}body{{margin:0;background:var(--bg);color:var(--t);font:15px/1.5 system-ui,sans-serif}}main{{max-width:1040px;margin:auto;padding:24px 16px}}
h1{{font-size:24px;margin:0}}h2{{font-size:17px;margin:0 0 8px}}.mut{{color:var(--m);font-size:13px}}section,.tile{{background:var(--s);border:1px solid var(--g);border-radius:8px;padding:16px;margin-top:16px}}
.tiles{{display:grid;grid-template-columns:repeat(auto-fit,minmax(210px,1fr));gap:12px;margin-top:16px}}.tile{{margin:0}}.big{{font-size:26px;font-weight:600}}
.two{{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,420px),1fr));gap:0 16px}}.two section{{min-width:0}}.scroll{{overflow-x:auto}}table{{border-collapse:collapse;width:100%;font-size:13px;font-variant-numeric:tabular-nums}}th,td{{text-align:left;padding:6px 8px;border-bottom:1px solid var(--g);white-space:nowrap}}th{{color:var(--m);font-weight:500}}
.warn{{border-left:4px solid var(--b)}}svg{{width:100%;height:auto;display:block;touch-action:pan-y}}text{{fill:var(--m);font-size:12px}}@media(max-width:600px){{text{{font-size:24px}}#c text[text-anchor]{{display:none}}}}.key{{display:inline-block;width:16px;height:2px;vertical-align:middle;margin:0 6px 0 0}}#plot{{position:relative}}#tip{{position:absolute;top:8px;pointer-events:none;background:var(--s);border:1px solid var(--g);border-radius:6px;padding:6px 10px;font-size:13px;display:none}}ul{{margin:8px 0 0;padding:0;list-style:none}}
</style></head><body><main><h1>Mesa simulada</h1><div class="mut">Dinero ficticio. Sin conexión a ningún bróker. Actualizado {h(v['now'])}</div>
<div class="tiles">{''.join(tiles)}</div>
<section class="warn"><h2>{'Examen aprobado' if bt['passed'] else 'Examen suspendido: no usar con dinero real'}</h2><div>El motor cumple {ok} de 5 condiciones con datos históricos del {h(bt['date'])}.</div><ul>{''.join(f'<li>{"✓" if m else "✗"} {h(t)}</li>' for t, m in zip(MARKS, bt['marks']))}</ul></section>
<section><h2>Prueba histórica desde 2024: 1.000 $ iniciales</h2><div class="mut"><span class="key" style="background:var(--a)"></span>Motor, {num(bt['exam']['final'])} $ &nbsp; <span class="key" style="background:var(--b)"></span>Comprar y mantener los mismos mercados, {num(bt['hold']['final'])} $</div><div id="plot"><svg id="c" viewBox="0 0 960 300" role="img" aria-label="Valor del motor y de comprar y mantener desde 2024"></svg><div id="tip"></div></div>
<details><summary class="mut">Ver como tabla (mensual)</summary>{table(['Fecha', 'Motor', 'Comprar y mantener'], [[D(x[0]), num(x[1]), num(x[2])] for x in bt['curve'][::10]], '')}</details></section>
<section><h2>Posiciones simuladas abiertas</h2>{table(['Cuenta', 'Mercado', 'Apuesta', 'Tamaño', 'Entrada', 'Stop', 'Resultado'], pos, 'Ninguna todavía. Las entradas aparecen cuando termina el día.')}</section>
<div class="two"><section><h2>Señales más fuertes</h2><div class="mut">De -1 (baja) a +1 (sube). El motor entra a partir de {num(v['enter'], 2)}.</div>{table(['Mercado', 'Total', 'Flujo', 'Momento', 'Volat.', 'Grandes'], [[m, f(s), *(f(p[k]) for k in NAMES)] for m, s, p in v['signals']], 'Sin señales')}</section>
<section><h2>Módulos</h2><div class="mut">Última columna: 1.000 $ con ese módulo solo, desde 2024.</div>{table(['Módulo', 'Cobertura', 'Prueba'], mods, '')}</section>
<section><h2>Arbitraje entre exchanges</h2><div class="mut">Tras comisiones estimadas. No cuenta traslados ni profundidad.</div>{table(['Moneda', 'Comprar en', 'Vender en', 'Bruto', 'Neto'], [[a['coin'], a['buy'], a['sell'], pct(a['gross'], 3), pct(a['net'], 3)] for a in v['arb']], 'Sin datos')}</section>
<section><h2>Operaciones grandes recientes</h2><div class="mut">Desde {num(v['big_min'])} $, entre las últimas 1.000 de BTC, ETH y SOL en Binance. No identifica a nadie.</div>{table(['Moneda', 'Valor', 'Lado', 'Hora UTC'], [[b['coin'], num(b['usd']) + ' $', 'Compra' if b['side'] == 'buy' else 'Venta', datetime.fromtimestamp(b['ts'], timezone.utc).strftime('%H:%M:%S')] for b in v['big']], 'Ninguna en este momento')}</section></div>
<section><h2>Últimas operaciones simuladas cerradas</h2>{table(['Cuenta', 'Mercado', 'Apuesta', 'Abierta', 'Cerrada', 'Resultado'], closed, 'Ninguna todavía')}</section></main>
<script>const d={json.dumps(bt['curve'])},N='http://www.w3.org/2000/svg',s=document.getElementById('c'),tip=document.getElementById('tip'),L=48,R=12,T=12,B=28,W=960,H=300;
const ys=d.flatMap(r=>[r[1],r[2]]),lo=Math.floor(Math.min(...ys)/200)*200,hi=Math.ceil(Math.max(...ys)/200)*200,X=i=>L+i/(d.length-1)*(W-L-R),Y=v=>T+(hi-v)/(hi-lo)*(H-T-B);
const E=(t,a,x)=>{{const e=document.createElementNS(N,t);for(const k in a)e.setAttribute(k,a[k]);if(x)e.textContent=x;s.append(e);return e}};
const st=(hi-lo)/4;for(let i=0;i<5;i++){{const v=lo+st*i;E('line',{{x1:L,x2:W-R,y1:Y(v),y2:Y(v),style:'stroke:var(--g)'}});E('text',{{x:L-8,y:Y(v)+4,'text-anchor':'end'}},Math.round(v))}}
let y0='';d.forEach((r,i)=>{{const y=new Date(r[0]*1e3).getUTCFullYear();if(y!==y0){{E('text',{{x:X(i),y:H-8}},y);y0=y}}}});
[[2,'--b'],[1,'--a']].forEach(([k,c])=>E('path',{{d:d.map((r,i)=>(i?'L':'M')+X(i).toFixed(1)+' '+Y(r[k]).toFixed(1)).join(''),style:`fill:none;stroke:var(${{c}});stroke-width:2;stroke-linejoin:round`}}));
const x=E('line',{{y1:T,y2:H-B,style:'stroke:var(--m);display:none'}});
s.addEventListener('pointermove',e=>{{const b=s.getBoundingClientRect(),i=Math.max(0,Math.min(d.length-1,Math.round(((e.clientX-b.left)/b.width*W-L)/(W-L-R)*(d.length-1)))),r=d[i];x.setAttribute('x1',X(i));x.setAttribute('x2',X(i));x.style.display='';tip.replaceChildren();[[new Date(r[0]*1e3).toISOString().slice(0,10)],[Math.round(r[1])+' $','Motor','--a'],[Math.round(r[2])+' $','Comprar y mantener','--b']].forEach(([v,n,c])=>{{const q=document.createElement('div');if(c){{const k=document.createElement('span');k.className='key';k.style.background=`var(${{c}})`;q.append(k)}}const g=document.createElement(n?'b':'span');g.textContent=v;q.append(g);if(n)q.append(' '+n);tip.append(q)}});tip.style.display='block';const p=X(i)/W*b.width;tip.style.left=(p>b.width/2?p-tip.offsetWidth-12:p+12)+'px'}});
s.addEventListener('pointerleave',()=>{{tip.style.display='none';x.style.display='none'}});</script></body></html>'''
