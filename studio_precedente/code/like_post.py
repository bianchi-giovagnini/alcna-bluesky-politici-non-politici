"""Like agli stessi post: due utenti dello stesso gruppo (sinistra, destra, neutrali ufficiali) approvano gli stessi post
più spesso di due utenti di gruppi diversi?
Somiglianza tra due utenti = Jaccard tra gli insiemi di post a cui hanno messo like (aprile-giugno 2023, colike_*.npz di
estrai_like_post.py), utenti con almeno 5 like. Campioni bilanciati: la destra, il gruppo più piccolo, intera; sinistra e
neutrali ricampionati alla stessa dimensione 100 volte.
  A. per ogni gruppo: somiglianza dentro il gruppo divisa per quella con un altro gruppo, media sui 100 campioni
  B. nullo: etichette sinistra/destra rimescolate tra utenti con un numero di like simile (quintili), 100 volte; z-score

Uso (dalla cartella principale): python3 studio_precedente/code/like_post.py   (scrive studio_precedente/results/like_post.json)
"""
import json, os
import numpy as np, scipy.sparse as sp
BASE = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
lab = {}
for l in open(f'{BASE}/ProjectData/student_group_2/political_annotations.jsonl'):
    a = json.loads(l); lab[a['did']] = a['label']
z = [np.load(f'{BASE}/results/round7/colike_{m}.npz') for m in ('04', '05', '06')]
# Coppie (utente, post) distinte sui tre mesi.
pairs = np.unique(np.stack([np.concatenate([x['user'] for x in z]), np.concatenate([x['post'] for x in z])], 1), axis=0)
users, ui = np.unique(pairs[:, 0], return_inverse=True); _, pi = np.unique(pairs[:, 1], return_inverse=True)
# Matrice utenti x post: il prodotto A A^T dà i post in comune per ogni coppia di utenti.
A = sp.csr_matrix((np.ones(len(ui), dtype=np.float32), (ui, pi)), shape=(len(users), pi.max() + 1))
deg = np.asarray(A.sum(1)).ravel()
names = ['left', 'right', 'neutral']
G = {L: np.where(np.array([lab.get(int(u)) == L for u in users]) & (deg >= 5))[0] for L in names}
n = min(len(v) for v in G.values())
print('=== Utenti con almeno 5 like:', {k: len(v) for k, v in G.items()}, '; dimensione dei campioni =', n)
def sim(a, b, same):
    # Jaccard medio tra due insiemi di utenti; dentro lo stesso gruppo solo le coppie distinte.
    inter = (A[a] @ A[b].T).toarray(); jac = inter / (deg[a][:, None] + deg[b][None, :] - inter)
    return jac[np.triu_indices(len(a), 1)].mean() if same else jac.mean()
rng = np.random.default_rng(0); RIP = 100; draws = {}
for r in range(RIP):
    s = {L: (G[L] if len(G[L]) == n else rng.choice(G[L], n, replace=False)) for L in names}
    for i, a in enumerate(names):
        for b in names[i:]: draws.setdefault(f'{a}-{b}', []).append(sim(s[a], s[b], a == b))
R = {'n_campione': int(n), 'utenti': {k: int(len(v)) for k, v in G.items()}, 'dentro_su_fuori': {}}
print('=== A. Somiglianza dentro il gruppo / con l\'altro gruppo, media su 100 campioni')
for a, b in (('left', 'right'), ('right', 'left'), ('neutral', 'left'), ('neutral', 'right')):
    q = np.array(draws[f'{a}-{a}']) / np.array(draws['-'.join(sorted([a, b], key=names.index))])
    R['dentro_su_fuori'][f'{a}/{b}'] = float(q.mean()); print(f'  {a:8} dentro / con {b:8} {q.mean():.3f}')
print('=== B. Nullo: etichette sinistra/destra rimescolate dentro i quintili del numero di like')
obs, nul = [], []
for r in range(RIP):
    pool = np.concatenate([G['right'], rng.choice(G['left'], n, replace=False)]); isr = np.r_[np.ones(n, bool), np.zeros(n, bool)]
    ratio = lambda m: (sim(pool[m], pool[m], True) + sim(pool[~m], pool[~m], True)) / 2 / sim(pool[m], pool[~m], False)
    obs.append(ratio(isr))
    q = np.digitize(deg[pool], np.percentile(deg[pool], [20, 40, 60, 80])); sh = isr.copy()
    for k in range(5):
        idx = np.where(q == k)[0]; sh[idx] = rng.permutation(isr[idx])
    nul.append(ratio(sh))
obs, nul = np.array(obs), np.array(nul)
R['nullo_sx_dx'] = {'osservato': float(obs.mean()), 'nullo_media': float(nul.mean()), 'nullo_sd': float(nul.std()), 'z': float((obs.mean() - nul.mean()) / nul.std())}
print(f"  dentro / tra, media dei due gruppi: osservato {obs.mean():.3f}, nullo {nul.mean():.3f}, z = {R['nullo_sx_dx']['z']:.1f}")
json.dump(R, open(f'{BASE}/studio_precedente/results/like_post.json', 'w'), indent=1)
