"""A quale post va ogni like degli utenti del campione, un mese per volta.
  colike_<m>.npz  array user (int64) e post (int64: primi 8 byte dell'hash blake2b dell'URI del post),
                  una riga per coppia (utente, post) distinta; like deduplicati per cid_entry, solo record creati nel mese

Uso (dalla cartella principale): python3 studio_precedente/code/estrai_like_post.py ProjectData/student_group_2 <mese: 04|05|06> results/round7
"""
import gzip, hashlib, json, sys
import numpy as np
root, m, odir = sys.argv[1], sys.argv[2], sys.argv[3]
lab = {json.loads(l)['did'] for l in open(f'{root}/political_annotations.jsonl')}
# Gli URI dei post sono milioni di stringhe lunghe: un hash a 64 bit tiene bassa la memoria.
h = lambda s: int.from_bytes(hashlib.blake2b(s.encode(), digest_size=8).digest(), 'little', signed=True)
seen, pairs = set(), set()
for l in gzip.open(f'{root}/2023_{m}/likes_with_authors.jsonl.gz', 'rt'):
    d = json.loads(l); u = int(d['user'])
    if u not in lab: continue
    for r in d['records']:
        c = r.get('cid_entry')
        if c in seen or not r.get('createdAt', '').startswith(f'2023-{m}'): continue
        seen.add(c)
        uri = (r.get('subject') or {}).get('uri')  # il post che ha ricevuto il like
        if isinstance(uri, str): pairs.add((u, h(uri)))
del seen
a = np.array(sorted(pairs), dtype=np.int64)
np.savez_compressed(f'{odir}/colike_{m}.npz', user=a[:, 0], post=a[:, 1])
print(f'2023-{m}: {len(a)} coppie (utente, post), {len(np.unique(a[:, 0]))} utenti, {len(np.unique(a[:, 1]))} post')
