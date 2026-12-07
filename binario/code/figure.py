"""Figure: catena dell'esposizione (H2a) e pendenze entro utente (H3a).
Uso (dalla cartella principale): python3 binario/code/figure.py <cartella> it|en"""
import json, sys
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter
# Argomenti: cartella di uscita e lingua; i JSON si leggono da binario/results.
OUT, LANG = sys.argv[1:3]; it = LANG == 'it'; J = lambda f: json.load(open(f'binario/results/{f}.json')); T = lambda a, b: a if it else b
dec = lambda s: s.replace('.', ',') if it else s
# Colori e nomi dei due gruppi.
P, N, INK, G = '#2A8C82', '#8C9796', '#182A2A', '#e4e3df'; C = {'P': P, 'N': N}; NM = {'P': T('Politici', 'Political'), 'N': T('Non politici', 'Non-political')}
plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 8.5, 'legend.frameon': False, 'pdf.fonttype': 42, 'axes.edgecolor': '#52514e'})
# Stile comune degli assi; save scrive il PDF.
def clean(ax, g='x'):
    for s in ('top', 'right'): ax.spines[s].set_visible(False)
    ax.grid(axis=g, color=G, lw=.8); ax.set_axisbelow(True); ax.tick_params(length=0)
def save(f, n): f.tight_layout(); f.savefig(f'{OUT}/{n}.pdf'); plt.close(f)
pct = FuncFormatter(lambda v, _: f'{100 * v:.0f}%'); num = FuncFormatter(lambda v, _: dec(f'{v:g}'))
#H2a
R = J('H2a')['catena']; f, ax = plt.subplots(figsize=(4.6, 2.5)); K = ['rc', 'fo', 'f', 'li', 're']
for g in 'PN':
    y = [R[g]['quote'][k] if g == 'P' else 1 - R[g]['quote'][k] for k in K]; ax.plot(range(5), y, '-o', color=C[g], label=NM[g])
    for i, v in enumerate(y): ax.text(i, v + (.018 if g == 'P' else -.028), dec(f'{100 * v:.1f}'), ha='center', fontsize=7.5)
ax.axvspan(2, 3, color='#DDEAE8', alpha=.6); ax.set_xticks(range(5), T(['Feed RC', 'Follow', 'Feed F', 'Like', 'Risposte'], ['RC feed', 'Follows', 'F feed', 'Likes', 'Replies'])); ax.set_ylim(.25, .62); ax.yaxis.set_major_formatter(pct); ax.set_ylabel(T('quota di autori politici', 'share of political authors')); ax.legend(loc='upper left'); clean(ax, 'y'); save(f, 'b_h2a_catena')
#H3a
H = J('H3a'); ks = ['azione', 'originali', 'risposte', 'like', 'verso_politici', 'verso_non_politici']; L = T(['Almeno un\'azione', 'Post originali', 'Risposte', 'Like', 'Verso politici', 'Verso non politici'], ['Any action', 'Original posts', 'Replies', 'Likes', 'Towards political', 'Towards non-political'])
f, ax = plt.subplots(figsize=(4.6, 2.6)); ax.axvline(0, color=INK, lw=.8)
for i, k in enumerate(ks):
    for g, d in (('P', -.14), ('N', .14)):
        t = H['f'][g]['test'][f'durante_{k}']; e = 1.96 * t['null_sd']; ax.plot([-e, e], [i + d] * 2, color=G, lw=5, zorder=1); ax.scatter(t['obs'], i + d, s=30, color=C[g] if abs(t['z']) > 1.96 else 'white', edgecolor=C[g], zorder=3, label=NM[g] if i == 4 else None)
ax.xaxis.set_major_formatter(num); clean(ax); ax.set_xlabel(T('pendenza sulla quota politica vista nel feed F', 'slope on political share seen in the F feed'))
ax.set_yticks(range(6), L); ax.invert_yaxis(); ax.legend(loc='upper right'); save(f, 'b_h3a_pendenze')
