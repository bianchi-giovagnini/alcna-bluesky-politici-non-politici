"""Funzioni comuni: tabella per utente sui tre mesi (da user_month_features.py) e matrice delle variabili di H4."""
import glob
import numpy as np, pandas as pd

# Le cinque azioni che contiamo per ogni utente. Le risposte a sé stessi (thread) sono tenute
# separate dalle risposte agli altri: scrivere un thread non è interagire con qualcuno.
ACT = ['n_original', 'n_reply', 'n_self_reply', 'n_quote', 'n_like']


def load_users(fdir):
    # mon: una riga per utente e mese (da user_month_features.py).
    # usr: una riga per utente, sommando i tre mesi. L'unità di analisi è l'utente,
    # così chi è attivo in tutti e tre i mesi non conta tre volte.
    mon = pd.concat([pd.read_csv(f) for f in sorted(glob.glob(f'{fdir}/user_month_*.csv'))])
    num = mon.columns.drop(['user', 'month', 'label'])
    usr = mon.groupby(['user', 'label'])[list(num)].sum().reset_index()
    # Quanti mesi è stato attivo l'utente (1, 2 o 3): serve per gli strati di H1 e della permanenza.
    usr['n_months'] = mon.groupby('user').size().reindex(usr.user).values
    return mon, usr


def shares(d):
    # Quote di ogni azione sul totale dell'utente (il "mix" di H1) e totale delle azioni.
    tot = d[ACT].sum(1)
    return d[ACT].div(tot, axis=0).rename(columns=lambda c: c[2:]), tot


def load_etichette(etich):
    # Profili di stile e intensità di aprile-giugno (file con colonne in italiano):
    # rinominiamo le colonne per usarle insieme agli altri dati.
    return pd.read_csv(etich).rename(columns={'utente': 'user', 'mese': 'month', 'stile': 'style', 'intensità': 'intensity'})


def build_X(usr, e):
    """Restituisce X (variabili di stile di H4), l'elenco delle sue colonne e il totale delle azioni per utente."""
    # Stile = come l'utente usa la piattaforma, senza guardare chi sono gli altri: mix di azioni, attività, profili.
    X = pd.DataFrame(index=usr.index)
    s, t = shares(usr)
    X[[f'share_{c}' for c in s.columns]] = s.values
    # Attività in scala logaritmica, perché pochi utenti fanno moltissime azioni.
    X['log_actions'] = np.log1p(t); X['log_sessions'] = np.log1p(usr.n_sessions); X['n_months'] = usr.n_months
    X['actions_per_session'] = t / usr.n_sessions.clip(lower=1)
    # Stile e intensità cambiano da mese a mese: per ogni utente prendiamo il valore più frequente.
    mode = e.groupby('user')[['style', 'intensity']].agg(lambda v: v.mode().iloc[0])
    for c in ('Posters', 'Likers', 'Networkers'):
        X[f'style_{c}'] = usr.user.map(mode['style']).eq(c).astype(int).values
    X['intensity_high'] = usr.user.map(mode['intensity']).eq('Alta').astype(int).values
    return X, list(X.columns), t
