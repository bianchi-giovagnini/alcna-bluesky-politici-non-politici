"""Controllo a mano a quattro classi (sinistra, destra, neutrale, incerto) sui 60 utenti letti dalle annotatrici A e S.
  A. accordo tra A e S e accordo atteso per caso dalle quote delle quattro classi (descrittivo, senza test); accordo tra
     le esecuzioni del modello sugli stessi utenti
  B. etichetta ufficiale (righe) contro quella di ogni annotatrice e di ogni esecuzione del modello (colonne)

Uso (dalla cartella principale): python3 studio_precedente/code/controllo_manuale.py   (scrive studio_precedente/results/controllo_manuale.json)
"""
import glob, itertools, json, os
import pandas as pd
from openpyxl import load_workbook
BASE = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
ET = f'{BASE}/etichettatura'
T = {'sinistra': 'left', 'destra': 'right', 'neutrale': 'neutral', 'incerto': 'Unclear'}
key = pd.read_csv(f'{ET}/controllo_umano/chiave_umani.csv').set_index('codice_umano')
H = pd.DataFrame({'ufficiale': key.label})
for h in ('A', 'S'):
    ws = load_workbook(f'{ET}/controllo_umano/compilati/foglio_{h}.xlsx', data_only=True)['Utenti']; i = [c.value for c in ws[1]].index('Etichetta')
    H[h] = pd.Series({r[0].value: T[str(r[i].value).strip().lower()] for r in ws.iter_rows(min_row=2) if r[0].value})
# Etichette del modello per gli stessi utenti (stesso codice anonimo della rietichettatura).
for r in ('A', 'S', 'opus'):
    m = pd.DataFrame([json.loads(l) for f in glob.glob(f'{ET}/esecuzioni/{r}/lotto_*.jsonl') for l in open(f)]).drop_duplicates('codice').set_index('codice')
    H[f'modello_{r}'] = key.codice.map(m.etichetta.map(T)).values
# Accordo atteso per caso: somma, sulle quattro classi, del prodotto delle quote date da A e da S.
obs = (H.A == H.S).mean(); pa, ps = H.A.value_counts(normalize=True), H.S.value_counts(normalize=True)
R = {'A': {'n': len(H), 'accordo': float(obs), 'accordo_caso': float((pa * ps.reindex(pa.index, fill_value=0)).sum())}, 'B': {}}
print(f"=== A. Accordo A-S a quattro classi: {obs:.3f} contro {R['A']['accordo_caso']:.3f} per caso, n = {len(H)}")
R['A']['modello'] = {f'{a}-{b}': float((H[a] == H[b]).mean()) for a, b in itertools.combinations(['modello_A', 'modello_S', 'modello_opus'], 2)}
print('    accordo tra le esecuzioni del modello:', {k: round(v, 3) for k, v in R['A']['modello'].items()})
print('=== B. Etichetta ufficiale (righe) contro le altre (colonne)')
for c in H.columns[1:]:
    t = pd.crosstab(H.ufficiale, H[c]); R['B'][c] = t.to_dict(orient='index'); print(f'--- {c}'); print(t.to_string())
json.dump(R, open(f'{BASE}/studio_precedente/results/controllo_manuale.json', 'w'), indent=1)
