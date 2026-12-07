"""Variabili per utente e mese: una riga per ogni utente del campione attivo nel mese.
  n_original, n_reply, n_self_reply, n_quote, n_like   numero di azioni (i thread, risposte a sé stessi, a parte)
  like_<et>_<fol>, reply_<et>_<fol>                    destinatari per etichetta dell'autore e per "lo seguiva già (fol) o no (nofol)"
  seen_<et>, n_sessions                                esposizione nel feed F per etichetta dell'autore
con <et> tra left, right, neutral, Unclear e outside (autore fuori dal campione).
Su queste tabelle lavorano H1, H2a, H3b e H4. Si lancia un mese per volta per stare negli 8 GB di RAM.

Uso: python3 code/user_month_features.py <cartella student_group_2> <mese: 04|05|06> <file csv di uscita>
"""
import collections, csv, gzip, json, re, sys, datetime as dt
root, m, out = sys.argv[1], sys.argv[2], sys.argv[3]

# Etichetta politica di ogni utente del campione (left, right, neutral, Unclear).
lab = {}
for l in open(f'{root}/political_annotations.jsonl'):
    a = json.loads(l); lab[a['did']] = a['label']
LABS = ('left', 'right', 'neutral', 'Unclear', 'outside')

# Per ogni coppia (utente, seguito) teniamo la data del primo follow. Serve a capire se, al momento
# di un like o di una risposta, l'utente seguiva già l'autore (H3b: interazioni con chi non si segue).
# La coppia è codificata in un solo intero (utente nei bit alti) per risparmiare memoria:
# sono 2,7 milioni di follow e un dizionario di tuple occuperebbe molto di più.
fol = {}  # (user << 32 | followed) -> first follow time
with gzip.open(f'{root}/follows.csv.gz', 'rt') as f:
    next(f)
    for u, v, t in csv.reader(f):
        k = int(u) << 32 | int(v); t = int(t)
        if k not in fol or t < fol[k]: fol[k] = t

# Da data ISO (con la Z finale) a secondi Unix, per confrontarla con followed_at.
ts = lambda s: dt.datetime.fromisoformat(s.replace('Z', '+00:00')).timestamp()


def author(uri):
    # Negli URI del dataset l'autore è già sostituito dal suo ID numerico: at://<id>/app.bsky.feed.post/...
    mm = re.match(r'at://(\d+)/', uri) if isinstance(uri, str) else None
    return int(mm.group(1)) if mm else None


feat = collections.defaultdict(collections.Counter)


def target(u, kind, a, created):
    # Conta un like o una risposta di u verso l'autore a, separando per etichetta dell'autore
    # e per "lo seguiva già (fol) / non ancora (nofol)" nel momento dell'azione.
    try: t = ts(created)
    except Exception: t = None
    k = fol.get(u << 32 | a)
    f = 'fol' if k is not None and t is not None and k <= t else 'nofol'
    feat[u][f'{kind}_{lab.get(a, "outside")}_{f}'] += 1


# --- Post del mese.
# Lo stesso record compare in più catture: lo contiamo una volta sola, usando cid_entry.
# Teniamo solo i record creati nel mese, perché le catture contengono anche post più vecchi.
seen = set()
for l in gzip.open(f'{root}/2023_{m}/posts.jsonl.gz', 'rt'):
    d = json.loads(l); u = d['user']
    for r in d['records']:
        c = r.get('cid_entry')
        if c in seen or not r.get('createdAt', '').startswith(f'2023-{m}'): continue
        seen.add(c)
        if 'reply' in r:
            # Risposta: l'autore del post padre è il destinatario.
            p = r['reply'].get('parent') if isinstance(r['reply'], dict) else None
            a = author(p.get('uri') if isinstance(p, dict) else None)
            # Rispondere a sé stessi = continuare un thread, non è un'interazione con altri.
            if a == u: feat[u]['n_self_reply'] += 1; continue
            feat[u]['n_reply'] += 1
            if a is not None: target(u, 'reply', a, r['createdAt'])
        elif isinstance(r.get('embed'), dict) and 'record' in str(r['embed'].get('$type', '')):
            # Citazione: un post che incorpora un altro post (embed di tipo record).
            feat[u]['n_quote'] += 1
        else:
            feat[u]['n_original'] += 1

# --- Like del mese, con la stessa deduplica. liked_post_author è già nel dataset (può mancare).
seen = set()
for l in gzip.open(f'{root}/2023_{m}/likes_with_authors.jsonl.gz', 'rt'):
    d = json.loads(l); u = d['user']
    for r in d['records']:
        c = r.get('cid_entry')
        if c in seen or not r.get('createdAt', '').startswith(f'2023-{m}'): continue
        seen.add(c); feat[u]['n_like'] += 1
        a = r.get('liked_post_author')
        # I like ai propri post non li consideriamo come interazione con qualcuno.
        if a is not None and a != u: target(u, 'like', a, r['createdAt'])
del seen  # libera memoria prima di leggere le sessioni

# --- Esposizione nel feed F (ultimi post di chi si segue, al massimo 10 per sessione da 10 minuti).
# Per ogni utente: numero di sessioni e quanti post ha "visto" per etichetta dell'autore.
for line in gzip.open(f'{root}/2023_{m}/exposure/f/cap=10/sessions.jsonl.gz', 'rt'):
    for u, ss in json.loads(line).items():
        u = int(u)
        if u not in lab: continue
        feat[u]['n_sessions'] += len(ss)
        for s in ss.values():
            for it in s['seen'].values():
                feat[u][f'seen_{lab.get(it["author_id"], "outside")}'] += 1

# Scrittura: una riga per utente del campione attivo nel mese, colonne sempre nello stesso ordine.
cols = ['n_original', 'n_reply', 'n_self_reply', 'n_quote', 'n_like', 'n_sessions'] + \
       [f'{k}_{L}_{f}' for k in ('like', 'reply') for L in LABS for f in ('fol', 'nofol')] + [f'seen_{L}' for L in LABS]
with open(out, 'w', newline='') as f:
    w = csv.writer(f); w.writerow(['user', 'month', 'label'] + cols)
    for u, c in feat.items():
        if u in lab: w.writerow([u, f'2023-{m}', lab[u]] + [c[k] for k in cols])
print(m, 'fatto', len(feat))
