"""Estrazione per lo studio politici / non politici, un mese per volta. Si tengono le etichette originali (left, right,
neutral, Unclear, outside): l'unione in due classi si fa dopo.
  sessions_f_<m>.npz  una riga per sessione di esposizione nel feed F di un utente del campione: utente, inizio, post visti per
                      etichetta dell'autore, azioni durante la sessione ([inizio, fine+60s]) e nei 30 minuti successivi, per tipo
                      ed etichetta del destinatario
  contact_<m>.csv.gz  per (utente, autore del campione) primo like e prima risposta quando l'autore non era ancora seguito:
                      tipo, primo istante, followed_after (follow registrato dopo, prima di luglio)

Uso (dalla cartella principale): python3 binario/code/extract_binario.py ProjectData/student_group_2 <04|05|06> binario/results/estrazione
"""
import csv, gzip, json, re, sys, datetime as dt
from array import array
import numpy as np
# Argomenti: cartella dei dati grezzi, mese (04, 05, 06), cartella di uscita.
root, m, odir = sys.argv[1:4]
L5 = ['left', 'right', 'neutral', 'Unclear', 'outside']; CODE = {l: i for i, l in enumerate(L5)}
# Etichetta ufficiale di ogni utente del campione, codificata come indice di L5.
lab = {}
for l in open(f'{root}/political_annotations.jsonl'):
    a = json.loads(l); lab[a['did']] = CODE[a['label']]
users = np.array(sorted(lab)); pos = {u: i for i, u in enumerate(users.tolist())}
# Da ISO 8601 a secondi; dall'URI at://<id>/... si ricava l'autore del post.
ts = lambda s: dt.datetime.fromisoformat(s.replace('Z', '+00:00')).timestamp()
def author(uri):
    mm = re.match(r'at://(\d+)/', uri) if isinstance(uri, str) else None
    return int(mm.group(1)) if mm else None

# Primo follow di ogni coppia (utente, seguito) interna al campione; chiave = u << 32 | v.
fol_t = {}
with gzip.open(f'{root}/follows.csv.gz', 'rt') as f:
    next(f)
    for u, v, t in csv.reader(f):
        u, v, t = int(u), int(v), int(t)
        if u in pos and v in pos:  # servono solo gli autori del campione
            k = u << 32 | v
            if k not in fol_t or t < fol_t[k]: fol_t[k] = t

# Azioni: utente, tempo, codice. Codici: 0 originale, 1-5 risposta e 6-10 like secondo l'etichetta del destinatario, 11 thread.
AU, AT, AK = array('i'), array('d'), array('b'); first = {}
# Registra un'azione e, per like e risposte, il primo contatto con un autore non ancora seguito.
def add(u, kind, a, created):
    if u not in pos: return
    try: t = ts(created)
    except Exception: return
    c = 4 if a is None else lab.get(a, 4)
    AU.append(pos[u]); AT.append(t); AK.append(0 if kind == 'original' else 11 if kind == 'self' else (1 if kind == 'reply' else 6) + c)
    if kind in ('reply', 'like') and a in pos and a != u:
        k = u << 32 | a; f0 = fol_t.get(k)
        if f0 is None or f0 > t:
            kk = (kind, k)
            if kk not in first or t < first[kk]: first[kk] = t
# Post e like del mese, senza duplicati e solo con data nel mese.
for name in ('posts', 'likes_with_authors'):
    seen = set()
    for l in gzip.open(f'{root}/2023_{m}/{name}.jsonl.gz', 'rt'):
        d = json.loads(l); u = d['user']
        for r in d['records']:
            c = r.get('cid_entry')
            if c in seen or not r.get('createdAt', '').startswith(f'2023-{m}'): continue
            seen.add(c)
            if name != 'posts': add(u, 'like', r.get('liked_post_author'), r['createdAt'])
            elif 'reply' in r:
                p = r['reply'].get('parent') if isinstance(r['reply'], dict) else None
                a = author(p.get('uri') if isinstance(p, dict) else None); add(u, 'self' if a == u else 'reply', a, r['createdAt'])
            else: add(u, 'original', None, r['createdAt'])
del seen
# Azioni ordinate per utente e tempo: i cumulati per codice danno i conteggi in ogni finestra.
AU, AT, AK = np.frombuffer(AU, np.int32), np.frombuffer(AT, np.float64), np.frombuffer(AK, np.int8)
o = np.lexsort((AT, AU)); AU, AT, AK = AU[o], AT[o], AK[o]
key = AU.astype(np.float64) * 1e10 + AT   # chiave unica utente-tempo, ordinata
cum = np.zeros((len(key) + 1, 11), np.int32)
for k in range(11): cum[1:, k] = np.cumsum(AK == k)

# Sessioni del feed F: post visti per etichetta dell'autore, azioni durante e dopo.
for feed in ('f',):
    U, S, EN, SEEN = array('i'), array('d'), array('d'), []
    for line in gzip.open(f'{root}/2023_{m}/exposure/{feed}/cap=10/sessions.jsonl.gz', 'rt'):
        for u, ss in json.loads(line).items():
            u = int(u)
            if u not in pos: continue
            for s in ss.values():
                n = [0] * 5
                for it in s['seen'].values():
                    a = it['author_id']; n[lab.get(a, 4)] += 1
                U.append(pos[u]); S.append(s['start']); EN.append(s['end']); SEEN.append(n)
    U, S, EN = np.array(U), np.array(S), np.array(EN); SEEN = np.array(SEEN, np.int16)
    # Posizioni delle azioni: inizio sessione, fine + 60 s, fine + 60 s + 30 min.
    q = lambda t, side: np.searchsorted(key, U * 1e10 + t, side)
    a, b, c = q(S, 'left'), q(EN + 60, 'right'), q(EN + 60 + 1800, 'right')
    np.savez_compressed(f'{odir}/sessions_{feed}_{m}.npz', user=users[U], start=S, seen=SEEN,
                        during=(cum[b] - cum[a]).astype(np.int16), after=(cum[c] - cum[b]).astype(np.int16))
    print(m, feed, 'sessioni', len(U), flush=True)
# Contatti: primo like o prima risposta a un autore non seguito, e se il follow arriva dopo.
with gzip.open(f'{odir}/contact_{m}.csv.gz', 'wt', newline='') as f:
    w = csv.writer(f); w.writerow(['user', 'author', 'kind', 'first_time', 'followed_after'])
    for (kind, k), t in first.items(): ft = fol_t.get(k); w.writerow([k >> 32, k & 0xffffffff, kind, int(t), int(ft is not None and ft > t)])
print(m, 'fatto')
