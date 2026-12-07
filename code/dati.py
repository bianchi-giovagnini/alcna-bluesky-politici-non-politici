"""Numeri della descrizione dei dati.
  record di post e like prima e dopo la deduplica per cid_entry (quota di copie)
  azioni dei 16.167 utenti dopo la deduplica, in totale e per mese (dalle tabelle di user_month_features.py)
  quota dei like rivolti a un autore del campione

Uso (dalla cartella principale): python3 code/dati.py ProjectData/student_group_2 results/features binario/results/dati.json
"""
import glob, gzip, json, sys
import pandas as pd
root, fdir, out = sys.argv[1:4]
R = {'record': {}}
# Record grezzi e record distinti per cid_entry, tutti i mesi della cattura insieme.
for m in ('04', '05', '06'):
    for name in ('posts', 'likes_with_authors'):
        n, cid = 0, set()
        for l in gzip.open(f'{root}/2023_{m}/{name}.jsonl.gz', 'rt'):
            for r in json.loads(l)['records']: n += 1; cid.add(r.get('cid_entry'))
        R['record'][f'{name}_{m}'] = {'grezzi': n, 'distinti': len(cid)}; print(m, name, n, len(cid), flush=True)
tot = {k: sum(v[k] for v in R['record'].values()) for k in ('grezzi', 'distinti')}
R['quota_copie'] = 1 - tot['distinti'] / tot['grezzi']
# Azioni dopo la deduplica (record creati nel mese), per tipo e per mese.
ACT = ['n_like', 'n_reply', 'n_original', 'n_self_reply', 'n_quote']
d = pd.concat([pd.read_csv(f).assign(mese=f[-6:-4]) for f in sorted(glob.glob(f'{fdir}/user_month_*.csv'))])
R['utenti'] = int(d.user.nunique()); R['azioni'] = {a: int(d[a].sum()) for a in ACT}
R['azioni_per_mese'] = {m: int(v) for m, v in d.groupby('mese')[ACT].sum().sum(1).items()}
R['quota_like'] = R['azioni']['n_like'] / sum(R['azioni'].values())
lk = [c for c in d.columns if c.startswith('like_')]
R['like_verso_campione'] = 1 - d[[c for c in lk if '_outside_' in c]].sum().sum() / d[lk].sum().sum()
print(json.dumps({k: v for k, v in R.items() if k != 'record'}, indent=1))
json.dump(R, open(out, 'w'), indent=1)
