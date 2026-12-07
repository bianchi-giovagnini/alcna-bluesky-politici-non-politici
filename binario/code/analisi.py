"""H1-H3 e contesto di rete per utenti politici (P) e non politici (N). Ogni test = modello nullo (1.000 istanze, salvo
dove indicato) + z-score; p dalla normale standard.
  H1   mix delle azioni: quota della variabilità del mix spiegata dalla classe (anche mese per mese), eta quadro per
       azione, differenza P-N delle quote CLR e della stabilità dello stile; un solo modello nullo, etichette rimescolate
       dentro strati (mesi attivi x terzile di attività)
  H2a  catena piattaforma -> follow -> feed F -> like / risposte (nullo binomiale), dal primo like o risposta al follow
  H2b  assortatività e reciprocità per strato, risposte meno like (tipo di arco rimescolato su tutta la rete e tra gli archi
       uscenti di ogni nodo), quota verso l'altro gruppo per utente
  H3a  pendenze entro utente sulla quota di post politici visti (solo feed F)
  H3b  quota dell'altro gruppo tra autori seguiti / non seguiti
  CTX  backbone, comunità, permanenza a fine 2024, somiglianza dei testi politici
  LOC  assortatività locale per nodo in ogni strato, contro etichette rimescolate a struttura fissa
Uso: python3 binario/code/analisi.py [sezioni]   (scrive binario/results/<sezione>.json)
"""
import json, sys
import numpy as np, pandas as pd
from comune import *
from features import load_users, ACT
# Sezioni da lanciare (tutte se non indicate); dati per utente e per utente-mese da code/features.py.
sec = sys.argv[1:] or ['H1', 'H2a', 'H2b', 'H3a', 'H3b', 'CTX', 'LOC']
mon, usr = load_users(f'{RES}/features'); usr = usr.set_index('user')
OTH = {'P': 'N', 'N': 'P'}; NM = {'P': 'politici', 'N': 'non politici'}
# Le quattro azioni del mix di H1.
A4 = ['n_original', 'n_reply', 'n_quote', 'n_like']
def save(k, d): json.dump(d, open(f'{OUT}/{k}.json', 'w'), indent=1, default=float, ensure_ascii=False); print(f'-> {k}.json', flush=True)

#H1
# Strati del modello nullo di H1: mesi attivi x terzile di attività (log delle azioni).
def strati(nm, act): return (np.asarray(nm) * 10 + pd.qcut(np.log1p(act).rank(method='first'), 3, labels=False).values)
def h1_main(var='principale', full=True):
    rng = np.random.default_rng(1); lab = labels(var); R = {}
    # Mix: quota della variabilità CLR spiegata dalla classe (varianza tra i due gruppi / varianza totale), contro etichette
    # rimescolate dentro gli strati.
    def mixtest(d, st):
        g = lab.reindex(d.index).values; s = d[A4].div(d[A4].sum(1), axis=0)
        lc = np.log(d[A4] + .5); X = lc.sub(lc.mean(1), axis=0).values; X = X - X.mean(0); n = len(g); nP = (g == 'P').sum()
        tot = (X ** 2).sum()
        def disp(gp):  # varianza tra i gruppi / varianza totale
            a = X[gp].mean(0); return nP * n / (n - nP) * (a @ a) / tot
        ip = g == 'P'; PS = [perm_within(rng, st) for _ in range(N)]
        return s, ip, PS, {**ztest(disp(ip), [disp(ip[p]) for p in PS], 'greater'), 'n': n}
    # Utenti con almeno 10 azioni; quote per gruppo ed eta quadro di ogni azione, con le stesse permutazioni del mix.
    d = usr[usr.index.isin(lab.index)]; d = d[d[A4].sum(1) >= 10]
    s, ip, PS, R['mix'] = mixtest(d, strati(d.n_months, d[ACT].sum(1)))
    R['n'] = {k: int((ip == (k == 'P')).sum()) for k in 'PN'}; R['quote'] = {k: s[ip == (k == 'P')].mean().to_dict() for k in 'PN'}; R['eta2'] = {}
    for a in A4:
        v = s[a].values; tot = ((v - v.mean()) ** 2).sum()
        def eta(m): return (m.sum() * (v[m].mean() - v.mean()) ** 2 + (~m).sum() * (v[~m].mean() - v.mean()) ** 2) / tot
        R['eta2'][a] = ztest(eta(ip), [eta(ip[p]) for p in PS], 'greater')
    print('H1', var, R['n'], 'mix', fmt(R['mix'])); [print('  ', a, {k: round(R['quote'][k][a], 4) for k in 'PN'}, fmt(R['eta2'][a])) for a in A4]
    if full:
        R['mesi'] = {}
        for m, dm in mon.set_index('user').groupby('month'):
            dm = dm[dm.index.isin(lab.index)]; dm = dm[dm[A4].sum(1) >= 10]
            R['mesi'][m] = mixtest(dm, strati(usr.n_months.reindex(dm.index), dm[ACT].sum(1)))[3]; print('  ', m, R['mesi'][m]['n'], fmt(R['mesi'][m]))
    # Differenza CLR P-N per azione (utenti con almeno 20 azioni); 'oltre' = scarto osservato meno media del nullo.
    d = usr[usr.index.isin(lab.index)]; d = d[d[ACT].sum(1) >= 20]; g = (lab.reindex(d.index) == 'P').values
    lc = np.log(d[A4] + .5); clr = lc.sub(lc.mean(1), axis=0); PS = [perm_within(rng, strati(d.n_months, d[ACT].sum(1))) for _ in range(N)]
    R['controlli'] = {'n': len(d)}
    for a in A4:
        v = clr[a].values; f = lambda m: v[m].mean() - v[~m].mean()
        t = ztest(f(g), [f(g[p]) for p in PS]); t['oltre'] = t['obs'] - t['null_mean']
        R['controlli'][a] = t; print(f'   {a}: P-N {t["obs"]:+.3f} oltre {t["oltre"]:+.3f} z {t["z"]:+.1f}')
    if full:
        # Stabilità dello stile nei tre mesi: quota osservata, quota attesa per caso se lo stile di ogni mese fosse
        # indipendente dagli altri (somma sugli stili del prodotto delle quote mensili, descrittiva), differenza P-N.
        e = pd.read_csv(f'{BASE}/ProjectData/etichette_utenti_2023_04-06.csv'); e = e[e.utente.isin(lab.index)]
        w = e.pivot_table(index='utente', columns='mese', values='stile', aggfunc='first').dropna(); gg = (lab.reindex(w.index) == 'P').values
        same = (w.nunique(axis=1) == 1).values.astype(float); q = [w[c].value_counts(normalize=True) for c in w]
        u = usr.reindex(w.index); PS = [perm_within(rng, strati(u.n_months.fillna(0), u[ACT].sum(1).fillna(0))) for _ in range(N)]
        R['stabilita'] = {'n': len(w), 'quota': {'P': same[gg].mean(), 'N': same[~gg].mean()}, 'osservata': float(same.mean()),
            'attesa_per_caso': float((q[0] * q[1].reindex(q[0].index, fill_value=0) * q[2].reindex(q[0].index, fill_value=0)).sum()),
            'differenza': ztest(same[gg].mean() - same[~gg].mean(), [(lambda m: same[m].mean() - same[~m].mean())(gg[p]) for p in PS])}
        print('   stabilità', R['stabilita']['quota'], f"osservata {R['stabilita']['osservata']:.4f} attesa per caso {R['stabilita']['attesa_per_caso']:.4f}", '| P-N', fmt(R['stabilita']['differenza']))
    return R

#H2a
# Tabella per utente: autori dello stesso gruppo e dell'altro in RC, follow, feed F, like e risposte.
def chain_table(var):
    lab = labels(var); fo = edges_fo(); m = VARIANTI[var]
    rc = pd.concat([pd.read_csv(f) for f in sorted(glob.glob(f'{RES}/round2/rc_*.csv'))]).groupby('user').sum(numeric_only=True)
    f = fo[fo.source.isin(lab.index) & fo.target.isin(lab.index)]; same = (f.source.map(lab).values == f.target.map(lab).values)
    fs = pd.Series(same).groupby(f.source.values).agg(['sum', 'size']); T = {}
    for L in 'PN':
        o = OTH[L]; dd = usr[usr.index.isin(lab.index[lab == L])]; c = pd.DataFrame(index=dd.index)
        x = merge(rc.reindex(dd.index), 'seen_rc_', '', var); c['rc_s'], c['rc_o'] = x[L], x[o]
        c['fo_s'] = fs['sum'].reindex(dd.index); c['fo_o'] = fs['size'].reindex(dd.index) - c.fo_s
        x = merge(dd, 'seen_', '', var); c['f_s'], c['f_o'] = x[L], x[o]
        for k, nm in (('li', 'like'), ('re', 'reply')):
            a, b = merge(dd, f'{nm}_', '_fol', var), merge(dd, f'{nm}_', '_nofol', var); c[f'{k}_s'], c[f'{k}_o'] = a[L] + b[L], a[o] + b[o]
        c = c.fillna(0); mins = {'rc': 10, 'fo': 5, 'f': 10, 'li': 10}
        T[L] = c[np.logical_and.reduce([c[f'{k}_s'] + c[f'{k}_o'] >= v for k, v in mins.items()])].astype(np.int64)
    return T
_fo = None
# Archi di follow distinti senza cappi, letti una sola volta.
def edges_fo():
    global _fo
    if _fo is None: _fo = pd.read_csv(f'{ROOT}/follows.csv.gz', usecols=['user', 'followed_user']).set_axis(['source', 'target'], axis=1).drop_duplicates(); _fo = _fo[_fo.source != _fo.target]
    return _fo
def h2a_main(var='principale'):
    rng = np.random.default_rng(2); R = {}
    for L, c in chain_table(var).items():
        res = {'n': len(c), 'quote': {}, 'test': {}}
        for k in ('rc', 'fo', 'f', 'li', 're'):
            n = c[f'{k}_s'] + c[f'{k}_o']; res['quote'][k] = float((c[f'{k}_s'] / n)[n >= (5 if k == 're' else 1)].mean())
        # Passo a -> b: quota dello stesso gruppo in b contro il nullo binomiale con la quota del passo a.
        for a, b in (('rc', 'fo'), ('fo', 'f'), ('f', 'li'), ('f', 're')):
            nb = (c[f'{b}_s'] + c[f'{b}_o']).values; k = nb > (4 if b == 're' else 0); nb = nb[k]
            pa = (c[f'{a}_s'] / (c[f'{a}_s'] + c[f'{a}_o'])).values[k]; obs = (c[f'{b}_s'].values[k] / nb).mean()
            bi = [(rng.binomial(nb, pa) / nb).mean() for _ in range(N)]
            res['test'][f'{a}->{b}'] = {'n': int(k.sum()), **ztest(obs, bi, 'greater')}
            print(f'H2a {var} {NM[L]:13s} {a}->{b} n={k.sum()} {fmt(res["test"][f"{a}->{b}"])}')
        R[L] = res
    return R
# Odds ratio con correzione di 0,5 su ogni cella.
def odds(s, y):
    a = (s & y).sum() + .5; b = (s & ~y).sum() + .5; c = (~s & y).sum() + .5; e = (~s & ~y).sum() + .5; return (a / b) / (c / e)
# Dal primo like o dalla prima risposta a un autore non seguito al follow: odds ratio stesso gruppo / altro, nullo dentro decili di popolarità dell'autore.
def h2a_follow(var='principale'):
    rng = np.random.default_rng(3); lab = labels(var); R = {}; pop = edges_fo().target.value_counts()
    C = pd.concat([pd.read_csv(f) for f in sorted(glob.glob(f'{OUT}/estrazione/contact_*.csv.gz'))])
    C = C[C.user.isin(lab.index) & C.author.isin(lab.index)].sort_values('first_time').drop_duplicates(['user', 'author', 'kind'])
    C['g'], C['ga'] = C.user.map(lab), C.author.map(lab); C['pop'] = np.log1p(C.author.map(pop).fillna(0))
    for kind in ('like', 'reply'):
        x = C[C.kind == kind].copy(); x['cl'] = pd.qcut(x['pop'], 10, labels=False, duplicates='drop')
        for L in 'PN':
            q = x[x.g == L]; s, y, st = (q.ga == L).values, q.followed_after.values.astype(bool), q.cl.values
            # conteggio per classe: rimescolare il lato dentro la classe equivale a un'ipergeometrica (stesso nullo, molto più veloce)
            ks = np.unique(st); ns = np.array([s[st == k].sum() for k in ks]); ny = np.array([y[st == k].sum() for k in ks]); nt = np.array([(st == k).sum() for k in ks])
            def orr(a): b = s.sum() - a; c = y.sum() - a; return ((a + .5) / (b + .5)) / ((c + .5) / (len(s) - s.sum() - c + .5))
            null = [orr(rng.hypergeometric(ny, nt - ny, ns).sum()) for _ in range(N)]
            t = ztest(odds(s, y), null, 'greater'); t.update(coppie=len(q), stesso=y[s].mean(), altro=y[~s].mean(), rapporto=t['obs'] / t['null_mean']); R[f'{kind}_{L}'] = t
            print(f'H2a follow {kind:5s} {NM[L]:13s} coppie {len(q)} stesso {t["stesso"]:.4f} altro {t["altro"]:.4f} OR/nullo {t["rapporto"]:.2f} {fmt(t)}')
    return R

#H2b
# Assortatività su due classi: accordo tra gli estremi degli archi oltre quello atteso.
def assort(a, b):  # a, b booleane (P)
    pa, pb = a.mean(), b.mean(); e = (a == b).mean(); s = pa * pb + (1 - pa) * (1 - pb); return (e - s) / (1 - s)
# Archi di ogni strato come indici nella lista ordinata degli utenti etichettati.
def layers(var):
    lab = labels(var); ids = np.sort(lab.index.values); P = (lab.reindex(ids) == 'P').values; E = {}
    for k, d in EDG.items():
        d = d[d.source.isin(lab.index) & d.target.isin(lab.index)]; E[k] = (np.searchsorted(ids, d.source), np.searchsorted(ids, d.target), d['count'].values)
    return ids, P, E
# Gli archi si caricano solo se servono (H2b, CTX, LOC).
EDG = edges() if any(s in sec for s in ('H2b', 'CTX', 'LOC')) else None
def coleman(a, b):  # per gruppo: (quota verso il proprio - quota attesa) / (1 - attesa)
    r = {}
    for L, f in (('P', True), ('N', False)): s = (b[a == f] == f).mean(); w = (b == f).mean(); r[L] = float((s - w) / (1 - w))
    return r
def h2b_main(var='principale', full=True):
    rng = np.random.default_rng(4); ids, P, E = layers(var); R = {'strati': {}}
    # Assortatività di ogni strato contro etichette rimescolate tra i nodi.
    for k, (a, b, w) in E.items():
        t = ztest(assort(P[a], P[b]), [(lambda Q: assort(Q[a], Q[b]))(rng.permutation(P)) for _ in range(N if full else 200)])
        t.update(archi=len(a), nodi=int(len(np.unique(np.r_[a, b]))), coleman=coleman(P[a], P[b]),
                 mixing={'P': {'P': (P[a] & P[b]).sum() / P[a].sum()}, 'N': {'N': (~P[a] & ~P[b]).sum() / (~P[a]).sum()}}); R['strati'][k] = t
        print(f'H2b {var} {k:10s} archi {len(a)} {fmt(t)} Coleman {t["coleman"]} verso P da P {t["mixing"]["P"]["P"]:.3f}, verso N da N {t["mixing"]["N"]["N"]:.3f}', flush=True)
    # Risposte meno like: tipo di arco rimescolato su tutta la rete.
    la, lb, _ = E['like']; ra, rb, _ = E['risposte']; obs = assort(P[ra], P[rb]) - assort(P[la], P[lb])
    A, Bb = np.r_[la, ra], np.r_[lb, rb]; pa, pb = P[A], P[Bb]; nl = len(la); null = []
    for _ in range(N if full else 200): i = rng.permutation(len(A)); null.append(assort(pa[i[nl:]], pb[i[nl:]]) - assort(pa[i[:nl]], pb[i[:nl]]))
    R['risposte_meno_like'] = ztest(obs, null); print('   risposte - like', fmt(R['risposte_meno_like']))
    if not full: return R
    # secondo nullo: tipo rimescolato solo tra gli archi uscenti di ogni nodo. Ogni utente tiene i suoi like e le sue risposte
    # (chi ha solo like resta con solo like) e i suoi contatti; varia quale contatto riceve il like e quale la risposta.
    rng2 = np.random.default_rng(41); t = np.r_[np.zeros(nl, bool), np.ones(len(ra), bool)]; null = []
    for _ in range(N): q = t[perm_within(rng2, A)]; null.append(assort(pa[q], pb[q]) - assort(pa[~q], pb[~q]))
    mx = pd.Series(t).groupby(A).agg(['min', 'max']); mx = mx.index[mx['min'] != mx['max']]
    R['risposte_meno_like_dentro_nodo'] = ztest(obs, null); R['risposte_meno_like_dentro_nodo'].update(
        nodi_misti=len(mx), nodi=int(len(np.unique(A))), archi_misti=float(np.isin(A, mx).mean()))
    print('   tipo rimescolato dentro nodo', fmt(R['risposte_meno_like_dentro_nodo']), '| nodi con like e risposte', len(mx), 'archi', round(R['risposte_meno_like_dentro_nodo']['archi_misti'], 3))
    # Reciprocità: archi ricambiati tra stesso gruppo meno tra gruppi diversi.
    n = len(ids); R['reciprocita'] = {}
    for k, (a, b, w) in E.items():
        rec = np.isin(a * n + b, b * n + a); f = lambda Q: rec[Q[a] == Q[b]].mean() - rec[Q[a] != Q[b]].mean()
        t = ztest(f(P), [f(rng.permutation(P)) for _ in range(N)]); t.update(stesso=rec[P[a] == P[b]].mean(), altro=rec[P[a] != P[b]].mean()); R['reciprocita'][k] = t
        print(f'   reciprocità {k}: stesso {t["stesso"]:.3f} altro {t["altro"]:.3f} {fmt(t)}', flush=True)
    # Per utente: quota verso l'altro gruppo nelle risposte meno quella nei like.
    R['per_utente'] = {}; lab = labels(var)
    for L in 'PN':
        dd = usr[usr.index.isin(lab.index[lab == L])]; o = OTH[L]; q = {}
        for k in ('like', 'reply'):
            x, y = merge(dd, f'{k}_', '_fol', var), merge(dd, f'{k}_', '_nofol', var); q[k] = (x[L] + y[L], x[o] + y[o])
        nl_, nr = sum(q['like']), sum(q['reply']); m = ((nl_ >= 3) & (nr >= 3)).values
        ol, or_, nl_, nr = q['like'][1].values[m], q['reply'][1].values[m], nl_.values[m], nr.values[m]
        # tipo (like o risposta) rimescolato tra le interazioni di ogni utente
        tot = ol + or_; null = []
        for _ in range(N): x = rng.hypergeometric(tot, nl_ + nr - tot, nr); null.append((x / nr - (tot - x) / nl_).mean())
        t = ztest((or_ / nr - ol / nl_).mean(), null, 'greater'); t.update(n=int(m.sum()), risposte=(or_ / nr).mean(), like=(ol / nl_).mean()); R['per_utente'][L] = t
        print(f'   per utente {NM[L]} altro gruppo: like {t["like"]:.3f} risposte {t["risposte"]:.3f} {fmt(t)}')
    return R

#H3a
def h3a_main(var='principale'):
    rng = np.random.default_rng(5); lab = labels(var); m = VARIANTI[var]; R = {}
    # Indici delle etichette originali che finiscono in P e in N.
    iP = [L5.index(l) for l in m if m[l] == 'P']; iN = [L5.index(l) for l in m if m[l] == 'N']
    for feed in ('f',):  # solo feed F: H3a riguarda ciò che l'utente vede
        Z = [np.load(f'{OUT}/estrazione/sessions_{feed}_{mm}.npz') for mm in ('04', '05', '06')]
        u, seen, du, af = (np.concatenate([z[k] for z in Z]) for k in ('user', 'seen', 'during', 'after')); R[feed] = {}
        sp, sn = seen[:, iP].sum(1), seen[:, iN].sum(1)
        for L in 'PN':
            # Sessioni con almeno 2 post P/N visti; esclusi gli utenti con quota vista costante.
            k = np.isin(u, lab.index[lab == L]) & (sp + sn >= 2); uu, x = u[k], sp[k] / (sp[k] + sn[k]); o = np.argsort(uu, kind='stable'); uu, x = uu[o], x[o]
            c = pd.factorize(uu)[0]; cnt = np.bincount(c); mx = np.bincount(c, x) / cnt; sd = np.bincount(c, (x - mx[c]) ** 2); keep = sd[c] > 1e-12
            res = {'test': {}}; ys = {}
            for w, M in (('durante', du), ('dopo', af)):
                M = M[k][o].astype(float)
                ys.update({f'{w}_azione': (M.sum(1) > 0).astype(float), f'{w}_originali': M[:, 0], f'{w}_risposte': M[:, 1:6].sum(1), f'{w}_like': M[:, 6:11].sum(1),
                           f'{w}_verso_politici': M[:, [1 + i for i in iP] + [6 + i for i in iP]].sum(1), f'{w}_verso_non_politici': M[:, [1 + i for i in iN] + [6 + i for i in iN]].sum(1)})
            c = pd.factorize(uu[keep])[0]; cnt = np.bincount(c); x = x[keep]; xd = x - (np.bincount(c, x) / cnt)[c]
            Y = np.vstack([v[keep] for v in ys.values()]); Yd = Y - np.vstack([(np.bincount(c, v) / cnt)[c] for v in Y]); del Y
            # Pendenze entro utente: quota vista centrata per utente e rimescolata tra le sue sessioni.
            start = np.r_[0, np.cumsum(cnt)[:-1]]; null = []
            for _ in range(N): p = xd[np.lexsort((rng.random(len(c)), c))]; null.append(Yd @ p)
            null = np.array(null) / (xd @ xd); obs = Yd @ xd / (xd @ xd)
            for i, nm in enumerate(ys): t = ztest(obs[i], null[:, i]); t['media'] = float(list(ys.values())[i][keep].mean()); res['test'][nm] = t
            res.update(sessioni=int(len(c)), utenti=int(len(cnt)), quota_politica_vista=float(x.mean())); R[feed][L] = res
            print(f'H3a feed {feed} {NM[L]} sessioni {len(c)} utenti {len(cnt)}: ' + '  '.join(f'{n} {t["obs"]:+.3f} (media {t["media"]:.2f}, z {t["z"]:+.1f})' for n, t in res['test'].items()), flush=True)
    return R

#H3b
# H3b: quota dell'altro gruppo tra autori non seguiti meno quella tra i seguiti, nullo ipergeometrico.
def h3b_main(var='principale'):
    rng = np.random.default_rng(6); lab = labels(var); R = {}
    for L in 'PN':
        dd = usr[usr.index.isin(lab.index[lab == L])]; o = OTH[L]
        for k in ('like', 'reply'):
            f, nf = merge(dd, f'{k}_', '_fol', var), merge(dd, f'{k}_', '_nofol', var); sf, of, sn, on = f[L].values, f[o].values, nf[L].values, nf[o].values
            m = (sf + of >= 5) & (sn + on >= 5); a, b, K = (sf + of)[m], (sn + on)[m], (of + on)[m]; null = []
            for _ in range(N): x = rng.hypergeometric(K, a + b - K, a); null.append(((K - x) / b - x / a).mean())
            t = ztest((on[m] / b - of[m] / a).mean(), null, 'less'); t.update(n=int(m.sum()), seguiti=(of[m] / a).mean(), non_seguiti=(on[m] / b).mean()); R[f'{L}_{k}'] = t
            print(f'H3b {var} {NM[L]:13s} {k:5s} n={m.sum()} altro gruppo: seguiti {t["seguiti"]:.3f} non seguiti {t["non_seguiti"]:.3f} {fmt(t)}')
        tot = {k: (sum(merge(dd, f'{k}_', '_nofol', var).values()).sum(), sum(merge(dd, f'{k}_', '_fol', var).values()).sum()) for k in ('like', 'reply')}
        R[f'{L}_quota_non_seguiti'] = {k: v[0] / sum(v) for k, v in tot.items()}
    return R

# Contesto: backbone, comunità Leiden, permanenza nel 2024, somiglianza dei testi politici.
def ctx():
    import backboning, igraph as ig, leidenalg
    from sklearn.metrics import normalized_mutual_info_score as nmi
    rng = np.random.default_rng(7); lab = labels(); R = {'backbone': {}, 'comunita': {}}; ids, P, E = layers('principale')
    def wt(a, b, w): return pd.DataFrame({'src': a, 'trg': b, 'nij': w})
    def leiden(a, b, w):
        g = ig.Graph(n=len(ids), edges=np.c_[a, b].tolist()); g.es['weight'] = np.log1p(w).tolist()
        g.simplify(combine_edges='sum'); g.vs['i'] = list(range(len(ids))); g = g.induced_subgraph([v for v in g.vs if v.degree() > 0])
        pt = leidenalg.find_partition(g, leidenalg.ModularityVertexPartition, weights='weight', seed=0); mem = np.array(pt.membership); pp = P[g.vs['i']]
        o = nmi(pp, mem); t = ztest(o, [nmi(rng.permutation(pp), mem) for _ in range(200)], 'greater'); big = pd.Series(mem).value_counts(); big = big[big >= 100].index
        t.update(n_grandi=len(big), quota_P={int(i): float(pp[mem == i].mean()) for i in big}, dimensioni={int(i): int((mem == i).sum()) for i in big}); return t
    # Backbone (noise corrected, disparity filter) contro sottoinsiemi casuali di archi della stessa taglia.
    for k in ('like', 'risposte'):
        a, b, w = E[k]; x = wt(a, b, w); full = assort(P[a], P[b]); R['backbone'][k] = {'completa': {'archi': len(x), 'r': full}}
        for nm, bb in (('noise_corrected', backboning.thresholding(backboning.noise_corrected(x), 1.64)), ('disparity_filter', backboning.thresholding(backboning.disparity_filter(x), .95))):
            aa, b2, w2 = bb.src.values, bb.trg.values, bb.nij.values; null = []
            for _ in range(N): i = rng.choice(len(a), len(aa), replace=False) if len(aa) < len(a) else np.arange(len(a)); null.append(assort(P[a[i]], P[b[i]]))
            t = ztest(assort(P[aa], P[b2]), null); t.update(archi=len(aa), quota=len(aa) / len(a), coleman=coleman(P[aa], P[b2])); R['backbone'][k][nm] = t; print('CTX', k, nm, len(aa), fmt(t), t['coleman'], flush=True)
    # Comunità Leiden e NMI con la classe politica, contro classi rimescolate (200).
    for k in ('follow', 'like', 'risposte'):
        R['comunita'][k] = leiden(*E[k]); t = R['comunita'][k]; print('CTX comunità', k, fmt(t), {i: (t['dimensioni'][i], round(q, 2)) for i, q in t['quota_P'].items()}, flush=True)
    # permanenza a fine 2024: P contro N, etichette rimescolate dentro mesi attivi x terzile di attività
    pr = pd.read_csv(f'{BASE}/ProjectData/activity_profiles/annotated_users_profiles.csv.gz', usecols=['user_id', 'year_month']); u = usr[usr.index.isin(lab.index)].copy(); g = (lab.reindex(u.index) == 'P').values
    st = (u.n_months * 10 + pd.qcut(np.log1p(u[ACT].sum(1)).rank(method='first'), 3, labels=False)).values; R['permanenza'] = {}
    for nm, ok in (('fine_2024', pr.year_month >= '2024_10'),):
        y = np.isin(u.index, pr.user_id[ok].unique()).astype(float); f = lambda m: y[m].mean() - y[~m].mean()
        t = ztest(f(g), [f(g[perm_within(rng, st)]) for _ in range(N)]); t.update(P=y[g].mean(), N=y[~g].mean(), n=len(u)); R['permanenza'][nm] = t; print('CTX permanenza', nm, t['P'], t['N'], fmt(t))
    # somiglianza dei testi: coppie P-P e N-N legate da un follow contro testi rimescolati dentro gruppo x numero di post
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.decomposition import TruncatedSVD
    T = pd.concat([pd.read_json(f'{ROOT}/2023_{m}/political_posts.jsonl', lines=True) for m in ('04', '05', '06')]).drop_duplicates('cid'); T['text'] = T.text.str.replace(r'https?://\S+|@\S+', ' ', regex=True)
    doc = T.groupby('did').text.agg(' '.join).reindex(ids).fillna(''); npost = T.groupby('did').size().reindex(ids).fillna(0).astype(int).values
    V = TruncatedSVD(100, random_state=0).fit_transform(TfidfVectorizer(min_df=10, max_df=.2, sublinear_tf=True, stop_words='english', token_pattern=r'(?u)\b[a-zA-Z]{3,}\b').fit_transform(doc)).astype(np.float32)
    nr = np.linalg.norm(V, axis=1); ok = nr > 1e-6; V[ok] /= nr[ok][:, None]; s = P * 100 + np.minimum(npost, 12); gr = [np.where((s == i) & ok)[0] for i in np.unique(s[ok])]; a, b, _ = E['follow']; R['testi'] = {}
    for nm, k in (('P-P', P[a] & P[b]), ('N-N', ~P[a] & ~P[b]), ('P-N', P[a] != P[b])):
        i = np.where(k & ok[a] & ok[b])[0]; i = rng.choice(i, min(40000, len(i)), replace=False); null = []
        sim = lambda p: float(np.einsum('ij,ij->i', V[p[a[i]]], V[p[b[i]]]).mean())
        for _ in range(N):
            p = np.arange(len(ids))
            for q in gr: p[q] = rng.permutation(q)
            null.append(sim(p))
        t = ztest(sim(np.arange(len(ids))), null, 'greater'); t['rapporto'] = t['obs'] / t['null_mean']; R['testi'][nm] = t; print('CTX testi', nm, fmt(t), 'rapporto', round(t['rapporto'], 2), flush=True)
    return R

# Assortatività locale: per ogni nodo, l'assortatività su due classi calcolata pesando i nodi con un cammino casuale
# che riparte da quel nodo, sommata su tutte le probabilità di ripartenza (pesi 1/((k+1)(k+2)) sul passo k). Rete non
# orientata e non pesata. Nullo: etichette rimescolate tra i nodi a struttura fissa (1.000); z di ogni nodo rispetto
# alla sua distribuzione nulla; quota di politici e di non politici con z > 1,96, contro la stessa quota nelle istanze nulle.
def loc():
    import scipy.sparse as sp
    rng = np.random.default_rng(8); ids, P, E = layers('principale'); n = len(ids); R = {}
    def local_r(Pm, A, deg, K=60):
        S = A @ Pm.astype(float); s = np.where(Pm, S, deg[:, None] - S) / deg[:, None]  # quota di vicini della stessa classe
        a = (deg[:, None] * Pm).sum(0) / deg.sum(); Q = a ** 2 + (1 - a) ** 2; W = sp.diags(1 / deg) @ A; v = s.copy(); acc = np.zeros_like(s)
        for k in range(K): acc += v / ((k + 1) * (k + 2)); v = W @ v
        return (acc + v / (K + 1) - Q) / (1 - Q)  # dopo K passi il cammino è stazionario: il resto dei pesi va all'ultimo passo
    for k, (a, b, _) in E.items():
        A = sp.coo_matrix((np.ones(len(a)), (a, b)), shape=(n, n)).tocsr(); A = ((A + A.T) > 0).astype(float).tocsr()
        deg = np.asarray(A.sum(1)).ravel(); m = deg > 0; A, deg, p = A[m][:, m], deg[m], P[m]
        r = local_r(p[:, None], A, deg)[:, 0]; Rn = np.hstack([local_r(np.stack([rng.permutation(p) for _ in range(100)], 1), A, deg) for _ in range(N // 100)])
        mu, sd = Rn.mean(1, keepdims=True), Rn.std(1, keepdims=True); z, zn = (r - mu[:, 0]) / sd[:, 0], (Rn - mu) / sd
        R[k] = {'nodi': int(m.sum()), 'r_medio': float(r.mean()), 'mediana': {'P': float(np.median(r[p])), 'N': float(np.median(r[~p]))}}
        for L, g in (('P', p), ('N', ~p)):
            R[k][L] = ztest((z[g] > 1.96).mean(), (zn[g] > 1.96).mean(0), 'greater')
        print(f"LOC {k:10s} nodi {m.sum()} r medio {r.mean():.3f} mediana P {R[k]['mediana']['P']:.3f} N {R[k]['mediana']['N']:.3f} | quota con z > 1,96: "
              f"politici {fmt(R[k]['P'])}  non politici {fmt(R[k]['N'])}", flush=True)
    return R

# Lancio delle sezioni richieste: ognuna salva il suo JSON in binario/results.
if 'H1' in sec: save('H1', h1_main())
if 'H2a' in sec: save('H2a', {'catena': h2a_main(), 'follow': h2a_follow()})
if 'H2b' in sec: save('H2b', h2b_main())
if 'H3a' in sec: save('H3a', h3a_main())
if 'H3b' in sec: save('H3b', h3b_main())
if 'CTX' in sec: save('CTX', ctx())
if 'LOC' in sec: save('LOC', loc())
