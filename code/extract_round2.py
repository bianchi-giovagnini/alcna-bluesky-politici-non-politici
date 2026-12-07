"""Esposizione al feed RC e archi di like e risposte, un mese per volta.
  rc_<m>.csv     per ogni utente del campione: sessioni nel feed RC e post visti per etichetta dell'autore (seen_rc_<etichetta>)
  edges_<m>.csv  archi di like e risposte tra utenti del campione: source, target, kind, count

Uso: python3 code/extract_round2.py <cartella student_group_2> <mese: 04|05|06> <cartella di uscita>
"""
import collections, csv, gzip, json, re, sys
root, m, odir = sys.argv[1], sys.argv[2], sys.argv[3]
lab = {}
for l in open(f'{root}/political_annotations.jsonl'):
    a = json.loads(l); lab[a['did']] = a['label']
LABS = ('left', 'right', 'neutral', 'Unclear', 'outside')


def author(uri):
    mm = re.match(r'at://(\d+)/', uri) if isinstance(uri, str) else None
    return int(mm.group(1)) if mm else None


# --- 1. Esposizione RC: per ogni utente, quante sessioni e quanti post visti per etichetta dell'autore.
# Il feed RC mostra gli ultimi post di tutta la piattaforma: è ciò che "c'era da vedere" senza filtro dei follow.
rc = collections.defaultdict(collections.Counter)
for line in gzip.open(f'{root}/2023_{m}/exposure/rc/cap=10/sessions.jsonl.gz', 'rt'):
    for u, ss in json.loads(line).items():
        u = int(u)
        if u not in lab: continue
        rc[u]['n_sessions_rc'] += len(ss)
        for s in ss.values():
            for it in s['seen'].values():
                rc[u][f'seen_rc_{lab.get(it["author_id"], "outside")}'] += 1
cols = ['n_sessions_rc'] + [f'seen_rc_{L}' for L in LABS]
with open(f'{odir}/rc_{m}.csv', 'w', newline='') as f:
    w = csv.writer(f); w.writerow(['user', 'month', 'label'] + cols)
    for u, c in rc.items(): w.writerow([u, f'2023-{m}', lab[u]] + [c[k] for k in cols])
del rc  # libera memoria: il file delle sessioni RC è il più grande

# --- 2. Archi di like e risposte tra utenti del campione.
edges = collections.Counter()


def add(u, kind, a):
    # Arco solo se il destinatario è nel campione e non è l'utente stesso.
    if a is not None and a != u and a in lab: edges[(u, a, kind)] += 1


# Post: deduplica per cid_entry e solo record creati nel mese, come in tutti gli script.
seen = set()
for l in gzip.open(f'{root}/2023_{m}/posts.jsonl.gz', 'rt'):
    d = json.loads(l); u = d['user']
    for r in d['records']:
        c = r.get('cid_entry')
        if c in seen or not r.get('createdAt', '').startswith(f'2023-{m}'): continue
        seen.add(c)
        if 'reply' in r:
            p = r['reply'].get('parent') if isinstance(r['reply'], dict) else None
            a = author(p.get('uri') if isinstance(p, dict) else None)
            add(u, 'reply', a)
seen = set()
for l in gzip.open(f'{root}/2023_{m}/likes_with_authors.jsonl.gz', 'rt'):
    d = json.loads(l); u = d['user']
    for r in d['records']:
        c = r.get('cid_entry')
        if c in seen or not r.get('createdAt', '').startswith(f'2023-{m}'): continue
        seen.add(c)
        add(u, 'like', r.get('liked_post_author'))
del seen
with open(f'{odir}/edges_{m}.csv', 'w', newline='') as f:
    w = csv.writer(f); w.writerow(['source', 'target', 'kind', 'count'])
    for (u, a, k), n in edges.items(): w.writerow([u, a, k, n])
del edges
print(m, 'fatto')
