"""Tutta la destra ufficiale (791 utenti) riletta dal modello (Claude Sonnet: esecuzione A sul campione, estensione_destra
per gli altri utenti), e che cosa cambia per la rete.
  A. come il modello legge la destra ufficiale, e in quante motivazioni compaiono ironia, satira o derisione (conteggio
     grezzo con un elenco fisso di radici di parole, senza test)
  B. sottogruppi della destra (letta come destra, come sinistra, come neutrale o incerta): quota di follow e di like ad
     autori di destra, tra quelli rivolti a sinistra e destra ufficiali, mediana per utente con almeno 5 archi;
     la sinistra ufficiale come riferimento
  C. indice di Coleman della destra nei follow e nei like con la destra ufficiale e con la sola destra confermata dal
     modello (letti come sinistra spostati a sinistra, letti come neutrali o incerti spostati tra i neutrali)

Uso (dalla cartella principale): python3 studio_precedente/code/destra.py   (scrive studio_precedente/results/destra.json)
"""
import glob, json, os, re
import pandas as pd
BASE = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
ROOT, ET = f'{BASE}/ProjectData/student_group_2', f'{BASE}/etichettatura'
lab = pd.read_json(f'{ROOT}/political_annotations.jsonl', lines=True).set_index('did').label
key = pd.concat([pd.read_csv(f'{ET}/chiave_codici.csv'), pd.read_csv(f'{ET}/chiave_estensione.csv')]).drop_duplicates('codice').set_index('codice')
run = pd.DataFrame([json.loads(l) for d in ('A', 'estensione_destra') for f in glob.glob(f'{ET}/esecuzioni/{d}/lotto_*.jsonl') for l in open(f)])
run = run.drop_duplicates('codice').set_index('codice').join(key[['user', 'label']], how='inner'); run = run[run.label == 'right'].set_index('user')
R = {}
IRONIA = re.compile(r'\biron|sarcas|satir|derid|deris|sbeff|beff|scherz|in giro|ridicol|parod|battut|umoris', re.I)
run['ironia'] = run.motivo.str.contains(IRONIA)
R['A'] = {e: {'n': int((run.etichetta == e).sum()), 'con_ironia': int(run.ironia[run.etichetta == e].sum())} for e in ('sinistra', 'destra', 'neutrale', 'incerto')}
print(f'=== A. Destra ufficiale riletta: {len(run)} utenti', R['A'])
# Sottogruppi della destra secondo la lettura del modello.
sub = run.etichetta.map({'destra': 'confermata', 'sinistra': 'letta_sinistra', 'neutrale': 'altro', 'incerto': 'altro'})
fo = pd.read_csv(f'{ROOT}/follows.csv.gz', usecols=['user', 'followed_user']).set_axis(['source', 'target'], axis=1)
fo = fo[fo.source.isin(lab.index) & fo.target.isin(lab.index) & (fo.source != fo.target)].drop_duplicates()
ed = pd.concat([pd.read_csv(f) for f in sorted(glob.glob(f'{BASE}/results/round2/edges_*.csv'))])
layers = {'follow': fo, 'like': ed[ed.kind == 'like'][['source', 'target']].drop_duplicates()}
grp = pd.Series('altro_campione', index=lab.index); grp[lab == 'left'] = 'sinistra_ufficiale'; grp.loc[sub.index] = 'destra_' + sub
R['B'] = {}
print('=== B. Quota di destinatari di destra (tra sinistra e destra ufficiali), mediana per utente')
for name, d in layers.items():
    x = d.assign(tl=d.target.map(lab)); x = x[x.tl.isin(['left', 'right'])]
    g = x.groupby('source').tl.agg(n='size', q=lambda s: (s == 'right').mean()); g = g[g.n >= 5]; g['grp'] = grp.reindex(g.index).values
    R['B'][name] = {G: {'mediana': float(g.q[g.grp == G].median()), 'n': int((g.grp == G).sum())} for G in ('sinistra_ufficiale', 'destra_letta_sinistra', 'destra_altro', 'destra_confermata')}
    print(f'  {name:6}', {G: (round(v['mediana'], 3), v['n']) for G, v in R['B'][name].items()})
# Coleman della destra: (quota di archi verso la destra - quota attesa) / (1 - quota attesa).
conf = lab.copy(); conf.loc[sub.index[sub == 'letta_sinistra']] = 'left'; conf.loc[sub.index[sub == 'altro']] = 'neutral'
R['C'] = {}
print('=== C. Indice di Coleman della destra')
for dn, L in (('ufficiale', lab), ('solo_confermata', conf)):
    R['C'][dn] = {'n_destra': int((L == 'right').sum())}
    for name, d in layers.items():
        sl, tl = d.source.map(L), d.target.map(L); w = (tl == 'right').mean(); s = (tl[sl == 'right'] == 'right').mean()
        R['C'][dn][name] = float((s - w) / (1 - w))
    print(f'  {dn:16}', R['C'][dn])
json.dump(R, open(f'{BASE}/studio_precedente/results/destra.json', 'w'), indent=1, ensure_ascii=False)
