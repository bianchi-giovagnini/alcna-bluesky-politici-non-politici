"""Archi di citazione tra utenti del campione, un mese per volta (strato delle citazioni della rete).
  quotes_<m>.csv  source, target, count (anche le citazioni con immagini; esclusi gli utenti che citano sé stessi)

Uso: python3 code/extract_round5.py <cartella student_group_2> <mese: 04|05|06> <cartella di uscita>
"""
import collections, csv, gzip, json, re, sys
root, m, odir = sys.argv[1], sys.argv[2], sys.argv[3]
lab = {json.loads(l)['did'] for l in open(f'{root}/political_annotations.jsonl')}


def author(uri):
    mm = re.match(r'at://(\d+)/', uri) if isinstance(uri, str) else None
    return int(mm.group(1)) if mm else None


edges = collections.Counter(); seen = set()
for l in gzip.open(f'{root}/2023_{m}/posts.jsonl.gz', 'rt'):
    d = json.loads(l); u = d['user']
    for r in d['records']:
        c = r.get('cid_entry')
        if c in seen or not r.get('createdAt', '').startswith(f'2023-{m}'): continue
        seen.add(c)
        # Una citazione è un post con un embed di tipo "record" (il post citato).
        em = r.get('embed')
        if not isinstance(em, dict) or 'record' not in str(em.get('$type', '')): continue
        rec = em.get('record') or {}
        # Se la citazione ha anche immagini (recordWithMedia), il post citato è annidato un livello sotto.
        rec = rec.get('record', rec) if isinstance(rec, dict) else {}
        a = author(rec.get('uri') if isinstance(rec, dict) else None)
        # Teniamo solo citazioni di altri utenti del campione (le autocitazioni non sono interazioni).
        if a is not None and a != u and a in lab: edges[(u, a)] += 1
with open(f'{odir}/quotes_{m}.csv', 'w', newline='') as f:
    w = csv.writer(f); w.writerow(['source', 'target', 'count'])
    for (u, a), n in edges.items(): w.writerow([u, a, n])
print(m, 'fatto', len(edges))
