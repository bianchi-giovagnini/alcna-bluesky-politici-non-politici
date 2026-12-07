"""Distribuzioni dei gradi nei quattro strati della rete tra politici e non politici (gli stessi archi di H2b in analisi.py):
CCDF del grado uscente e del grado entrante, in scala log-log. Il grado è il numero di vicini distinti nel campione.
Uso (da Progetto/): python3 binario/code/gradi.py <cartella> it|en   (scrive <cartella>/fig5_gradi.pdf e binario/results/gradi.json)
"""
import json, sys
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from comune import *
OUT, LANG = sys.argv[1:3]; it = LANG == 'it'; T = lambda a, b: a if it else b
plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 8.5, 'legend.frameon': False, 'pdf.fonttype': 42, 'axes.edgecolor': '#52514e'})
# Strati e colori; nomi nella lingua della figura.
COL = {'like': '#2A8C82', 'risposte': '#C2412D', 'follow': '#52514E', 'citazioni': '#D39B1F'}
NM = {'like': T('Like', 'Likes'), 'risposte': T('Risposte', 'Replies'), 'follow': 'Follow', 'citazioni': T('Citazioni', 'Quotes')}
# Archi distinti tra utenti con classe P o N, senza autoanelli (edges() li toglie già).
lab = labels(); E = edges(); R = {}
f, axs = plt.subplots(1, 2, figsize=(7, 2.6), sharey=True)
for k in ('like', 'risposte', 'follow', 'citazioni'):
    d = E[k]; d = d[d.source.isin(lab.index) & d.target.isin(lab.index)]
    R[k] = {'archi': len(d), 'nodi': int(pd.concat([d.source, d.target]).nunique())}
    for ax, col, nm in zip(axs, ('source', 'target'), ('uscente', 'entrante')):
        v = np.sort(d.groupby(col).size().values); R[k][nm] = {'medio': float(v.mean()), 'mediano': float(np.median(v)), 'massimo': int(v[-1])}
        ax.loglog(v, 1 - np.arange(len(v)) / len(v), color=COL[k], lw=1.4, label=NM[k])
    print(k, R[k], flush=True)
for ax, t in zip(axs, (T('grado uscente k', 'out-degree k'), T('grado entrante k', 'in-degree k'))):
    ax.set_xlabel(t)
    for s in ('top', 'right'): ax.spines[s].set_visible(False)
axs[0].set_ylabel('P(K ≥ k)'); axs[1].legend(loc='lower left')
f.tight_layout(); f.savefig(f'{OUT}/fig5_gradi.pdf'); plt.close(f)
json.dump(R, open(f'{BASE}/binario/results/gradi.json', 'w'), indent=1)
