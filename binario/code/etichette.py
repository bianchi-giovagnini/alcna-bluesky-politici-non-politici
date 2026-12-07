"""Etichette: che cosa cambia unendo in politici / non politici, e perché gli utenti Unclear sono esclusi.
  A. conteggi e punteggi del classificatore per etichetta ufficiale
  B. accordo della rietichettatura alla cieca (tre esecuzioni del modello, 900 utenti con un'etichetta ufficiale) con le
     etichette ufficiali, a quattro e a due classi, contro etichette ufficiali rimescolate tra gli utenti (1.000);
     come il modello legge i 300 Incerti
  C. quanto spesso un "incerto" dato da un'esecuzione viene dato di nuovo da un'altra
  D. controllo a mano (60 utenti), a due classi: accordo osservato e accordo atteso per caso dalle quote delle due classi
     (descrittivo, senza test)
Uso: python3 binario/code/etichette.py  (scrive binario/results/etichette.json)
"""
import itertools, json
import numpy as np, pandas as pd
from openpyxl import load_workbook
from comune import *
# Seme fisso; ET = cartella con chiavi dei codici, esecuzioni alla cieca e controllo umano.
rng = np.random.default_rng(0); R = {}; ET = f'{BASE}/etichettatura'
# A. Etichette ufficiali e punteggio massimo del classificatore per etichetta.
A = pd.read_json(f'{ROOT}/political_annotations.jsonl', lines=True); pc = ['left_prob', 'right_prob', 'neutral_prob']
A['mx'] = A[pc].max(axis=1)
R['A'] = {'n': A.label.value_counts().to_dict(), 'quota': A.label.value_counts(normalize=True).to_dict(),
          'max_sotto_0.05': A.groupby('label').mx.apply(lambda s: float((s < .05).mean())).to_dict(), 'max_minimo': A.groupby('label').mx.min().to_dict(),
          'tutti_zero_incerti': float((A[A.label == 'Unclear'].mx == 0).mean())}
print('=== A.', json.dumps(R['A'], indent=1))
# B. Esecuzioni alla cieca (A, S, opus) ricollegate alle etichette ufficiali tramite i codici anonimi.
K = pd.read_csv(f'{ET}/chiave_codici.csv').set_index('codice')
T = {'sinistra': 'left', 'destra': 'right', 'neutrale': 'neutral', 'incerto': 'Unclear'}; B = {'left': 'P', 'right': 'P', 'neutral': 'N', 'Unclear': 'U'}
run = {r: pd.DataFrame([json.loads(l) for f in sorted(glob.glob(f'{ET}/esecuzioni/{r}/lotto_*.jsonl')) for l in open(f)]).drop_duplicates('codice').set_index('codice').etichetta.map(T) for r in ('A', 'S', 'opus')}
D = K[['label']].join(pd.DataFrame(run), how='inner'); print('=== B. Accordo con le etichette ufficiali', len(D)); R['B'] = {}
# Accordo osservato contro accordo con una delle due serie rimescolata N volte.
def agr(x, y):
    x, y = np.asarray(x), np.asarray(y); return ztest((x == y).mean(), [(rng.permutation(x) == y).mean() for _ in range(N)], 'greater')
# Confronto solo sugli utenti con etichetta ufficiale diversa da Unclear.
E3 = D[D.label != 'Unclear']
for r in run:
    R['B'][r] = {'quattro_classi': agr(E3.label, E3[r]), 'due_classi': agr(E3.label.map(B), E3[r].map(B)),
                 'incerti_letti_come': D[D.label == 'Unclear'][r].map(B).value_counts(normalize=True).to_dict()}
    print(r, {k: (round(v['obs'], 3), round(v['null_mean'], 3), round(v['z'], 1)) for k, v in R['B'][r].items() if 'z' in v}, R['B'][r]['incerti_letti_come'])
# C. Quota degli "incerto" di un'esecuzione che un'altra esecuzione conferma, per ogni coppia di esecuzioni.
print('=== C. Incerti confermati'); R['C'] = {}
for a, b in itertools.combinations(run, 2):
    R['C'][f'{a}->{b}'] = float((D[b][D[a] == 'Unclear'] == 'Unclear').mean()); print(a, '->', b, round(R['C'][f'{a}->{b}'], 3))
# D. Fogli compilati a mano dalle annotatrici A e S contro l'etichetta ufficiale, a due classi.
print('=== D. Controllo a mano'); R['D'] = {}
key = pd.read_csv(f'{ET}/controllo_umano/chiave_umani.csv').set_index('codice_umano'); H = pd.DataFrame({'ufficiale': key.label.map(B)})
for h in ('A', 'S'):
    ws = load_workbook(f'{ET}/controllo_umano/compilati/foglio_{h}.xlsx', data_only=True)['Utenti']; i = [c.value for c in ws[1]].index('Etichetta')
    H[h] = pd.Series({r[0].value: B[T[str(r[i].value).strip().lower()]] for r in ws.iter_rows(min_row=2) if r[0].value})
# Accordo atteso per caso: somma, sulle due classi, del prodotto delle quote date dalle due serie.
for a, b in itertools.combinations(H.columns, 2):
    x = H[(H[a] != 'U') & (H[b] != 'U')]; pa, pb = x[a].value_counts(normalize=True), x[b].value_counts(normalize=True)
    R['D'][f'{a}-{b}'] = {'accordo': float((x[a] == x[b]).mean()), 'atteso_per_caso': float((pa * pb.reindex(pa.index, fill_value=0)).sum()),
                          'n': len(x), 'tabella': pd.crosstab(x[a], x[b]).to_dict()}; print(a, b, R['D'][f'{a}-{b}'])
json.dump(R, open(f'{OUT}/etichette.json', 'w'), indent=1, ensure_ascii=False, default=float)
