"""Campioni della rietichettatura alla cieca: lotti anonimi da 50 utenti ({"codice", "testo"}) e chiavi segrete.
  campione         300 utenti per etichetta ufficiale (sinistra, destra, neutrali, Incerti), seme 0
                   -> <out>/pacchetto/input/lotto_01..24.jsonl, <out>/chiave_codici.csv
  estensione       tutta la destra ufficiale fuori dal campione, seme 1
                   -> <out>/estensione_destra/input/lotto_25...jsonl, <out>/chiave_estensione.csv
  campione_ampio   3.000 utenti: tutta la destra ufficiale (791) e il resto diviso tra sinistra, neutrali e Incerti, seme 3
                   -> <out>/campione_ampio/input/lotto_01..60.jsonl, <out>/chiave_campione_ampio.csv
Il testo di un utente sono i suoi post politici di aprile-giugno 2023 (political_documents.jsonl), gli stessi letti dal
classificatore originale. Le chiavi (codice -> utente ed etichetta ufficiale) non vanno mai date a chi etichetta.
Le varianti con istruzioni diverse (istruzioni_classificatore.md, labeling_instructions.md) usano i lotti del campione.

Uso (dalla cartella principale): python3 etichettatura_llm/campioni.py ProjectData/student_group_2 <cartella di uscita>
"""
import collections, csv, json, os, random, sys
root, out = sys.argv[1], sys.argv[2]
N, NPROVA, LOT, NBIG = 300, 5, 50, 3000
ann = {json.loads(l)['did']: json.loads(l) for l in open(f'{root}/political_annotations.jsonl')}
txt = collections.defaultdict(list)
for m in ('04', '05', '06'):
    for l in open(f'{root}/2023_{m}/political_documents.jsonl'):
        d = json.loads(l)
        if d['text'].strip(): txt[d['did']].append(d['text'].strip())
by = collections.defaultdict(list)
for u in sorted(txt):
    if u in ann: by[ann[u]['label']].append(u)
COLS = ['codice', 'user', 'label', 'left_prob', 'right_prob', 'neutral_prob', 'post_count', 'insieme', 'lotto', 'caratteri']
def scrivi(users, codes, d, chiave, insieme, primo=1):
    # Lotti da 50 utenti con codice anonimo e testo; la chiave con l'etichetta ufficiale va in un file separato.
    os.makedirs(f'{out}/{d}/input', exist_ok=True); rows = []
    for i in range(0, len(users), LOT):
        name = f'lotto_{primo + i // LOT:02d}'
        with open(f'{out}/{d}/input/{name}.jsonl', 'w') as f:
            for u, c in zip(users[i:i + LOT], codes[i:i + LOT]):
                t = '\n\n'.join(txt[u]); f.write(json.dumps({'codice': c, 'testo': t}, ensure_ascii=False) + '\n')
                a = ann[u]; rows.append([c, u, a['label'], a['left_prob'], a['right_prob'], a['neutral_prob'], a['post_count'], insieme, name, len(t)])
    with open(f'{out}/{chiave}', 'w', newline='') as f:
        w = csv.writer(f); w.writerow(COLS); w.writerows(rows)
    print(f'{insieme}: {len(users)} utenti in {(len(users) + LOT - 1) // LOT} lotti')
# Campione: per ogni etichetta si estraggono 305 utenti; i 5 in più servirono a provare le istruzioni prima
# dell'etichettatura e non entrano in nessuna analisi, ma restano nell'estrazione perché campione e codici restino gli stessi.
rng = random.Random(0); camp, prova = [], []
for L in ('left', 'right', 'neutral', 'Unclear'):
    us = rng.sample(by[L], N + NPROVA); camp += us[:N]; prova += us[N:]
rng.shuffle(camp); rng.shuffle(prova)
codes = [f'U{c}' for c in rng.sample(range(10000, 100000), len(camp) + len(prova))]
scrivi(camp, codes, 'pacchetto', 'chiave_codici.csv', 'campione')
used = set(codes)
# Estensione: la destra ufficiale fuori dal campione, codici nuovi.
dx = sorted(u for u in txt if u in ann and ann[u]['label'] == 'right' and u not in set(camp))
rng = random.Random(1); rng.shuffle(dx)
cx = [c for c in (f'U{x}' for x in rng.sample(range(10000, 100000), len(dx) + len(used))) if c not in used][:len(dx)]
scrivi(dx, cx, 'estensione_destra', 'chiave_estensione.csv', 'estensione', primo=25)
used |= set(cx)
# Campione ampio: tutta la destra e il resto in parti uguali tra sinistra, neutrali e Incerti, codici nuovi.
rng = random.Random(3); nr = len(by['right']); rest = NBIG - nr; k = [rest // 3 + (i < rest % 3) for i in range(3)]
big = list(by['right']) + [u for L, n in zip(('left', 'neutral', 'Unclear'), k) for u in rng.sample(by[L], n)]
rng.shuffle(big)
cb = [c for c in (f'U{x}' for x in rng.sample(range(10000, 100000), NBIG + len(used) + 10)) if c not in used][:NBIG]
scrivi(big, cb, 'campione_ampio', 'chiave_campione_ampio.csv', 'campione_ampio')
