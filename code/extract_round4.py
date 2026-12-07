"""Azioni per ora del giorno di ogni utente del campione, un mese per volta (variabili di stile di H4).
  rhythm_<m>.csv  user, month, h00..h23 (post e like per ora UTC)

Uso: python3 code/extract_round4.py <cartella student_group_2> <mese: 04|05|06> <cartella di uscita>
"""
import collections, csv, gzip, json, sys, datetime as dt
import numpy as np
root, m, odir = sys.argv[1], sys.argv[2], sys.argv[3]
lab = {json.loads(l)['did'] for l in open(f'{root}/political_annotations.jsonl')}

# Orari di tutte le azioni (post e like insieme), con la solita deduplica per cid_entry.
times = collections.defaultdict(list)
for fn in (f'{root}/2023_{m}/posts.jsonl.gz', f'{root}/2023_{m}/likes_with_authors.jsonl.gz'):
    seen = set()  # deduplica separata per ciascun file
    for l in gzip.open(fn, 'rt'):
        d = json.loads(l); u = d['user']
        if u not in lab: continue
        for r in d['records']:
            c = r.get('cid_entry')
            if c in seen or not r.get('createdAt', '').startswith(f'2023-{m}'): continue
            seen.add(c)
            try: times[u].append(dt.datetime.fromisoformat(r['createdAt'].replace('Z', '+00:00')).timestamp())
            except Exception: pass

with open(f'{odir}/rhythm_{m}.csv', 'w', newline='') as f:
    w = csv.writer(f)
    w.writerow(['user', 'month'] + [f'h{h:02d}' for h in range(24)])
    for u, t in times.items():
        # Azioni per ora del giorno in UTC (i dati non hanno il fuso orario dell'utente).
        hours = np.bincount(((np.array(t) % 86400) // 3600).astype(int), minlength=24)
        w.writerow([u, f'2023-{m}'] + hours.tolist())
print(m, 'fatto')
