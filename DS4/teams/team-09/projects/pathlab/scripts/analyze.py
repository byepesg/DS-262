"""Python 3 standard library for tables; matplotlib optional for figures."""
import csv, statistics as st
from collections import defaultdict
from pathlib import Path
root=Path(__file__).resolve().parents[1]; results=root/'resultados'
groups=defaultdict(list)
with (results/'muestras.csv').open(encoding='utf-8') as f:
    for r in csv.DictReader(f): groups[(r['familia'],int(r['lado']),r['algoritmo'])].append(r)
summary=[]
for (family,n,a),rows in groups.items():
    # One median per map; then summarize across maps with equal weight.
    seeds=defaultdict(list)
    for r in rows: seeds[r['semilla']].append(r)
    t=[st.median(int(r['tiempo_ns'])/1e6 for r in rr) for rr in seeds.values()]
    one=[rr[0] for rr in seeds.values()]
    d={'familia':family,'lado':n,'algoritmo':a,'mapas':len(seeds),'mediciones':len(rows),'mediana_ms':round(st.median(t),6),'min_mediana_ms':round(min(t),6),'max_mediana_ms':round(max(t),6)}
    for col in ('pasos','costo','explorados','frontera_maxima','capacidad_frontera'): d['mediana_'+col]=st.median(int(r[col]) for r in one)
    summary.append(d)
with (results/'resumen.csv').open('w',newline='',encoding='utf-8') as f:
    w=csv.DictWriter(f,fieldnames=list(summary[0]));w.writeheader();w.writerows(summary)
try:
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
except ImportError:
    print('Resumen generado; instala matplotlib si deseas regenerar figuras.'); raise SystemExit(0)
for metric,label,file in [('mediana_ms','Tiempo mediano (ms)','tiempos'),('mediana_explorados','Celdas exploradas','explorados'),('mediana_capacidad_frontera','Capacidad de frontera (referencias)','capacidad')]:
    fig,ax=plt.subplots(figsize=(5.5,3.1),layout='constrained')
    for a,marker in [('BFS','o'),('Dijkstra','s'),('A*','^')]:
        rows=sorted([r for r in summary if r['familia']=='obstaculos30' and r['algoritmo']==a],key=lambda r:r['lado'])
        ax.plot([r['lado'] for r in rows],[r[metric] for r in rows],marker=marker,label=a)
    ax.set(xlabel='Lado de la cuadrícula',ylabel=label,xticks=[20,50,100,200]);ax.grid(alpha=.25);ax.legend();fig.savefig(results/f'{file}.png',dpi=180);plt.close(fig)
