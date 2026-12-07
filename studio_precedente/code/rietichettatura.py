"""Rietichettatura alla cieca: etichette del modello contro etichette ufficiali, e esecuzioni tra loro.
  A. per ogni esecuzione: tabella etichetta ufficiale x etichetta del modello e quota della destra ufficiale ritrovata.
     Esecuzioni principali sui 1.200 utenti del campione: A e S (Claude Sonnet), opus (Claude Opus); varianti eseguite da
     A e da S: istruzioni che imitano un classificatore semplice, istruzioni in inglese, campione di 3.000 utenti con
     tutta la destra ufficiale
  B. accordo tra le tre esecuzioni principali, con la tabella dei disaccordi
  C. controllo con il comportamento, che il modello non vede: dentro la destra ufficiale, correlazione tra il punteggio
     di destra dato dal modello e la quota di like ad autori di destra (tra i like a sinistra e destra, utenti con almeno
     5 di questi like), contro 1.000 rimescolamenti dei punteggi

Uso (dalla cartella principale): python3 studio_precedente/code/rietichettatura.py   (scrive studio_precedente/results/rietichettatura.json)
"""
import glob, itertools, json, os
import numpy as np, pandas as pd
BASE = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
ET, E = f'{BASE}/etichettatura', f'{BASE}/etichettatura/esecuzioni'
# Chiavi segrete: codice anonimo -> utente ed etichetta ufficiale (campione, estensione della destra, campione ampio).
key = pd.concat([pd.read_csv(f) for f in (f'{ET}/chiave_codici.csv', f'{ET}/chiave_estensione.csv', f'{ET}/varianti/campione_ampio/chiave_campione_ampio.csv')])
key = key.drop_duplicates('codice').set_index('codice')
# Etichette e punteggi del modello portati allo stesso vocabolario delle etichette ufficiali.
MAP = {'sinistra': 'left', 'destra': 'right', 'neutrale': 'neutral', 'incerto': 'Unclear', 'centro': 'center',
       'left': 'left', 'right': 'right', 'neutral': 'neutral', 'unclear': 'Unclear'}
ORD = ['left', 'right', 'neutral', 'Unclear', 'center']
def load(d):
    r = pd.DataFrame([json.loads(l) for f in sorted(glob.glob(f'{d}/lotto_*.jsonl')) for l in open(f) if l.strip()])
    r = r.rename(columns={'destra': 'p_right', 'right': 'p_right', 'label': 'etichetta'}).drop_duplicates('codice').set_index('codice')
    r['new'] = r.etichetta.map(MAP); return r.join(key[['user', 'label']], how='inner')
runs = {r: load(f'{E}/{r}') for r in ('A', 'S', 'opus')}
for who in ('A', 'S'):
    for v in ('prompt_classificatore', 'inglese', 'campione_ampio'): runs[f'{v}_{who}'] = load(f'{E}/varianti_{who}/{v}/pacchetto/output')
R = {'A': {}, 'B': {}, 'C': {}}
print('=== A. Etichetta ufficiale (righe) contro etichetta del modello (colonne)')
for name, r in runs.items():
    cm = pd.crosstab(r.label, r.new).reindex(index=ORD[:4], columns=[c for c in ORD if c in set(r.new)], fill_value=0)
    R['A'][name] = {'n': len(r), 'tabella': cm.to_dict(orient='index'), 'destra_ritrovata': float(cm.loc['right', 'right'] / cm.loc['right'].sum())}
    print(f'--- {name}: {len(r)} utenti, destra ritrovata {R["A"][name]["destra_ritrovata"]:.3f}'); print(cm.to_string())
print('=== B. Accordo tra le esecuzioni principali (quattro classi)')
for a, b in itertools.combinations(('A', 'S', 'opus'), 2):
    x, y = runs[a].new, runs[b].new.reindex(runs[a].index)
    R['B'][f'{a}-{b}'] = {'accordo': float((x == y).mean()), 'tabella': pd.crosstab(x, y).to_dict(orient='index')}
    print(f'--- {a} contro {b}: accordo {R["B"][f"{a}-{b}"]["accordo"]:.3f}'); print(pd.crosstab(x, y).to_string())
print('=== C. Destra ufficiale: punteggio di destra del modello contro quota di like alla destra')
f = pd.concat([pd.read_csv(x) for x in sorted(glob.glob(f'{BASE}/results/features/user_month_0*.csv'))])
g = f.groupby('user')[['like_left_fol', 'like_left_nofol', 'like_right_fol', 'like_right_nofol']].sum()
L, Rr = g.like_left_fol + g.like_left_nofol, g.like_right_fol + g.like_right_nofol; q = (Rr / (L + Rr))[(L + Rr) >= 5]
for name in ('A', 'S', 'opus'):
    x = runs[name]; x = x[(x.label == 'right') & x.user.isin(q.index)]; s, y = x.p_right.values.astype(float), q.reindex(x.user).values
    rg = np.random.default_rng(0); r0 = np.corrcoef(s, y)[0, 1]; nl = np.array([np.corrcoef(s, rg.permutation(y))[0, 1] for _ in range(1000)])
    R['C'][name] = {'n': len(x), 'r': float(r0), 'nullo_media': float(nl.mean()), 'nullo_sd': float(nl.std()), 'z': float((r0 - nl.mean()) / nl.std())}
    print(f'{name}: r = {r0:.3f}, nullo {nl.mean():+.3f} ± {nl.std():.3f}, z = {R["C"][name]["z"]:.1f}, n = {len(x)}')
json.dump(R, open(f'{BASE}/studio_precedente/results/rietichettatura.json', 'w'), indent=1, ensure_ascii=False)
