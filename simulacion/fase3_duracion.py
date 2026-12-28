"""Repite la condición 5 igualando la duración REAL media de las compras al azar con la de la regla.
Añadido después de ver los resultados: en la prueba original los stops acortaban más las compras al azar.
Uso: python -m simulacion.fase3_duracion T2"""
import sys
import simulacion.fase3_backtest as b
from simulacion.fase1_datos import MONEDAS
from simulacion.fase2_reglas import INICIOS, REGLAS
r=[x for x in REGLAS if x.startswith(sys.argv[1])][0]
for v,ini in INICIOS.items():
    Ms={m:b.mercado(m,ini) for m in MONEDAS}; ops={m:b.operar(M,r) for m,M in Ms.items()}
    h=b.cuenta(Ms,ops,REGLAS[r][1]); g=sum(x['ganancia'] for x in h); real=sum(x['salida']-x['entrada'] for x in h)/len(h)
    b.SEMILLA=2026; mejor = None
    for i in range(6,21):   # factor que mas acerca la duracion real media
        o={m:[(*x[:4],max(1,round(x[4]*i/10))) for x in l] for m,l in ops.items()}
        try: _,d=b.al_azar(Ms,o,r,300)
        except ValueError: break
        if mejor is None or abs(d-real)<abs(mejor[1]-real): mejor=(i/10,d,o)
    k,d,o=mejor; res=[]
    for s in range(2026,2036): b.SEMILLA=s; a,_=b.al_azar(Ms,o,r); res.append(sum(x<g for x in a)/10)
    print(v,'|',r,'| factor',k,'dias azar',round(d,1),'regla',round(real,1),'| semilla 2026:',res[0],'| 10 semillas',min(res),'a',max(res),'media',round(sum(res)/10,1))
