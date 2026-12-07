"""H4: si distinguono gli utenti politici (P) e non politici (N) dal comportamento? Foresta casuale, F1 macro in CV a 5 fold, tre
insiemi di variabili (stile, relazioni, entrambi), due modelli banali, 100 permutazioni delle etichette (nullo), z-score.
Inoltre H2a-bis: spostamento dal feed F ai like verso autori politici, utenti P contro N (etichetta di gruppo permutata, 1.000).
Uso: python3 binario/code/h4.py   (scrive binario/results/H4.json, H2a_bis.json)
"""
import json
import numpy as np, pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.dummy import DummyClassifier
from sklearn.model_selection import StratifiedKFold, cross_val_predict
from sklearn.metrics import f1_score, confusion_matrix, roc_auc_score
from comune import *
from features import load_users, build_X, load_etichette, ACT
# Seme fisso, etichette P/N e dati per utente.
rng = np.random.default_rng(8); lab = labels(); mon, usr = load_users(f'{RES}/features')
#H2a-bis: tutti i gruppi si spostano verso i politici passando dal feed ai like? E i politici di più?
B = {}
for var in VARIANTI:
    lv = labels(var); d = usr.set_index('user'); d = d[d.index.isin(lv.index)]; s = merge(d, 'seen_', '', var); L = {g: merge(d, 'like_', '_fol', var)[g] + merge(d, 'like_', '_nofol', var)[g] for g in 'PN'}
    ns, nl = s['P'] + s['N'], L['P'] + L['N']; k = (ns >= 10) & (nl >= 10); g = (lv.reindex(d.index[k]) == 'P').values
    x = (L['P'] / nl - s['P'] / ns)[k].values; f = lambda m: x[m].mean() - x[~m].mean()
    B[var] = {**ztest(f(g), [f(rng.permutation(g)) for _ in range(N)], 'greater'), 'P': x[g].mean(), 'N': x[~g].mean(), 'n': len(x)}; print('H2a-bis', var, {k: round(float(B[var][k]), 4) for k in 'PN'}, fmt(B[var]), flush=True)
json.dump(B, open(f'{OUT}/H2a_bis.json', 'w'), indent=1, default=float)
#H4
# H4: utenti con almeno 10 azioni; y = 1 se politico.
u = usr[usr.user.isin(lab.index)].reset_index(drop=True); u = u[u[ACT].sum(1) >= 10].reset_index(drop=True); y = (u.user.map(lab) == 'P').astype(int).values
# Variabili di stile di code/features.py più la quota di azioni in fasce di 4 ore.
X0, beh, t = build_X(u, load_etichette(f'{BASE}/ProjectData/etichette_utenti_2023_04-06.csv')); X = X0[beh].copy()
rh = pd.concat([pd.read_csv(f) for f in sorted(glob.glob(f'{RES}/round4/rhythm_*.csv'))]); H = [f'h{h:02d}' for h in range(24)]
ru = rh.groupby('user')[H].sum(); ru = ru.div(ru.sum(1), axis=0)
for h in range(0, 24, 4): X[f'ore_{h:02d}'] = ru[H[h:h + 4]].sum(1).reindex(u.user).fillna(0).values
# Follow con la classe del seguito, per le variabili di relazione.
beh = list(X.columns); fo = pd.read_csv(f'{ROOT}/follows.csv.gz', usecols=['user', 'followed_user']).drop_duplicates(); fo['g'] = fo.followed_user.map(lab)
# quote verso P e N sul totale delle interazioni non dirette a Incerti; un destinatario senza classe conta come «fuori»
def rel(nm, p, n, o):
    tt = (p + n + o).clip(lower=1); X[f'{nm}_P'], X[f'{nm}_N'] = (p / tt).values, (n / tt).values; X[f'{nm}_P_su_PN'] = (p / (p + n).clip(lower=1)).values
for nm in ('like', 'reply'):
    a, b = merge(u, f'{nm}_', '_fol', 'principale'), merge(u, f'{nm}_', '_nofol', 'principale'); rel(nm, a['P'] + b['P'], a['N'] + b['N'], u[f'{nm}_outside_fol'] + u[f'{nm}_outside_nofol'])
s = merge(u, 'seen_', '', 'principale'); rel('feed', s['P'], s['N'], u.seen_outside)
c = fo.groupby(['user', 'g']).size().unstack(fill_value=0).reindex(u.user).fillna(0); c.index = u.index; nf = fo[fo.g.isna()].groupby('user').size().reindex(u.user).fillna(0); nf.index = u.index; rel('follow', c['P'], c['N'], nf)
# Validazione incrociata stratificata a 5 fold; foresta casuale con classi bilanciate.
R = {'n': len(u), 'P': int(y.sum()), 'N': int((1 - y).sum()), 'insiemi': {}}; cv = StratifiedKFold(5, shuffle=True, random_state=0)
mod = lambda: RandomForestClassifier(100, min_samples_leaf=5, class_weight='balanced_subsample', n_jobs=-1, random_state=0)
# Riferimenti banali: sempre la classe più frequente, oppure a caso nelle proporzioni.
R['banali'] = {k: f1_score(y, cross_val_predict(DummyClassifier(strategy=k, random_state=0), X, y, cv=cv), average='macro') for k in ('most_frequent', 'stratified')}; print(R, flush=True)
relc = [c for c in X if c not in beh]
for nm, cols in (('stile', beh), ('relazioni', relc), ('entrambi', beh + relc)):
    # F1 osservato contro 100 permutazioni delle etichette; poi AUC, matrice di confusione e importanze.
    Z = X[cols].values.astype(np.float32); pr = cross_val_predict(mod(), Z, y, cv=cv, method='predict_proba')[:, 1]; pd_ = (pr >= .5).astype(int); o = f1_score(y, pd_, average='macro'); null = []
    for i in range(100): yy = rng.permutation(y); null.append(f1_score(yy, (cross_val_predict(mod(), Z, yy, cv=cv, method='predict_proba')[:, 1] >= .5).astype(int), average='macro'))
    r = ztest(o, null, 'greater'); r.update(auc=roc_auc_score(y, pr), matrice=confusion_matrix(y, pd_, normalize='true').tolist(), n_variabili=len(cols))
    rf = mod().fit(Z, y); r['importanza'] = dict(sorted(zip(cols, rf.feature_importances_.tolist()), key=lambda k: -k[1])[:12]); off = u.user.map(pd.read_json(f'{ROOT}/political_annotations.jsonl', lines=True).set_index('did').label).values
    r['riconosciuti_per_ufficiale'] = {l: float((pd_[off == l] == (l != 'neutral')).mean()) for l in ('left', 'right', 'neutral')}
    R['insiemi'][nm] = r; print('H4', nm, len(cols), fmt(r), 'AUC', round(r['auc'], 3), r['matrice'], r['riconosciuti_per_ufficiale'], list(r['importanza'])[:5], flush=True)
json.dump(R, open(f'{OUT}/H4.json', 'w'), indent=1, default=float)
