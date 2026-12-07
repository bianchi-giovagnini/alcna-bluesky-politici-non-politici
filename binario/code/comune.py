"""Funzioni comuni dello studio politici / non politici. Due classi: P = sinistra o destra ufficiale, N = neutrale ufficiale;
gli utenti Unclear sono esclusi (vedi etichette.py)."""
import glob, os, sys
import numpy as np, pandas as pd
from scipy.stats import norm
# Percorsi relativi alla cartella del progetto (due livelli sopra questo file); i dati ricevuti stanno in ProjectData/.
BASE = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))  # Progetto/
ROOT, RES, OUT = f'{BASE}/ProjectData/student_group_2', f'{BASE}/results', f'{BASE}/binario/results'
# features.py e backboning.py stanno in code/.
sys.path.insert(0, f'{BASE}/code')
L5 = ['left', 'right', 'neutral', 'Unclear', 'outside']
# Come le etichette ufficiali diventano P o N.
VARIANTI = {'principale': {'left': 'P', 'right': 'P', 'neutral': 'N'}}
# Numero di istanze di ogni modello nullo.
N = 1000

# Etichette ufficiali convertite in P/N secondo la variante; gli utenti senza classe vengono tolti.
def labels(var='principale'):
    lab = pd.read_json(f'{ROOT}/political_annotations.jsonl', lines=True).set_index('did').label
    return lab.map(VARIANTI[var]).dropna()

# z-score dell'osservato rispetto alla distribuzione nulla; p dalla normale standard.
def ztest(obs, null, side='two'):
    null = np.asarray(null, float); z = (obs - null.mean()) / null.std()
    p = norm.sf(z) if side == 'greater' else norm.cdf(z) if side == 'less' else 2 * norm.sf(abs(z))
    return dict(obs=float(obs), null_mean=float(null.mean()), null_sd=float(null.std()), n_null=len(null), z=float(z), p=float(p), side=side)

# Riga compatta per i riepiloghi stampati.
def fmt(t): return f"oss {t['obs']:+.4f}  nullo {t['null_mean']:+.4f} ± {t['null_sd']:.4f}  z = {t['z']:+.1f}"

# Permutazione che rimescola gli indici solo dentro ogni strato.
def perm_within(rng, strata):
    order = np.lexsort((rng.random(len(strata)), strata)); base = np.lexsort((np.arange(len(strata)), strata))
    p = np.empty(len(strata), int); p[base] = order
    return p

def merge(df, prefix, suffix, var):
    """Somma le colonne per etichetta di df in (P, N) secondo la variante."""
    m = VARIANTI[var]
    return {g: sum(df[f'{prefix}{l}{suffix}'] for l in m if m[l] == g) for g in 'PN'}

def edges():
    """Archi diretti distinti dentro il campione, per strato (16.167 utenti originali)."""
    ed = pd.concat([pd.read_csv(f) for f in sorted(glob.glob(f'{RES}/round2/edges_*.csv'))]).groupby(['source', 'target', 'kind'])['count'].sum().reset_index()
    qu = pd.concat([pd.read_csv(f) for f in sorted(glob.glob(f'{RES}/round5/quotes_*.csv'))]).groupby(['source', 'target'])['count'].sum().reset_index()
    fo = pd.read_csv(f'{ROOT}/follows.csv.gz', usecols=['user', 'followed_user']).set_axis(['source', 'target'], axis=1).drop_duplicates().assign(count=1)
    E = {'follow': fo, 'like': ed[ed.kind == 'like'], 'risposte': ed[ed.kind == 'reply'], 'citazioni': qu}
    return {k: d[d.source != d.target][['source', 'target', 'count']] for k, d in E.items()}
