"""Parole che distinguono due gruppi di utenti nei post politici campionati (political_posts.jsonl, aprile-giugno 2023):
log-odds con prior di Dirichlet informativo (Monroe et al. 2008), solo post in inglese.
  neutrali contro sinistra + destra: che cosa scrive chi il dataset chiama "neutral"
  Incerti contro utenti con un'etichetta: perché gli Incerti usano molte parole politiche

Uso (dalla cartella principale): python3 code/parole.py ProjectData/student_group_2 binario/results/parole.json
"""
import collections, json, re, sys
import numpy as np, pandas as pd
root, out = sys.argv[1:3]
lab = pd.read_json(f'{root}/political_annotations.jsonl', lines=True).set_index('did').label
posts = pd.concat([pd.read_json(f'{root}/2023_{m}/political_posts.jsonl', lines=True) for m in ('04', '05', '06')])
posts = posts.drop_duplicates('cid'); posts['label'] = posts.did.map(lab)
# Lingua di ogni post: prima l'alfabeto (giapponese, coreano, cinese, cirillico, arabo), poi per le lingue latine
# vince quella con più parole comuni (stopword) riconosciute.
SW = {'en': 'the and is are you that this for with not have it of to in was but they what just like', 'pt': 'que não uma para com os do da em mais muito você isso está mas eu',
      'es': 'que el los las del una por con para muy pero como está esto yo es', 'de': 'und der die das nicht ist ich ein eine mit auf auch sie zu',
      'fr': 'les des est pas une pour dans avec sur qui je il et ce', 'it': 'che non una per con sono il della gli anche ma più come'}
SW = {k: set(v.split()) for k, v in SW.items()}
WORD = re.compile(r"[a-zà-öø-ÿ']+")
def lang(t):
    if re.search(r'[぀-ヿ]', t): return 'ja'
    if re.search(r'[가-힯]', t): return 'ko'
    if re.search(r'[一-鿿]', t): return 'zh'
    if re.search(r'[Ѐ-ӿ]', t): return 'cyr'
    if re.search(r'[؀-ۿ]', t): return 'ar'
    w = WORD.findall(t.lower())
    sc = {k: sum(x in s for x in w) for k, s in SW.items()}
    best = max(sc, key=sc.get)
    return best if sc[best] > 0 else 'unk'
posts['lang'] = posts.text.fillna('').map(lang)
# Conteggio delle parole di almeno tre lettere, senza stopword.
STOP = set().union(*SW.values()) | set('i a an of on at be so if or my me we he she his her them our your its their was were been has had do does did will would can could should there here then than about from into out up all no yes how who why when an im dont its thats'.split())
def counts(texts):
    c = collections.Counter()
    for t in texts:
        c.update(w.strip("'") for w in WORD.findall(t.lower()) if len(w.strip("'")) >= 3 and w.strip("'") not in STOP)
    return c
# z-score del log-odds di ogni parola tra il gruppo a e il gruppo b; il prior è proporzionale alla frequenza generale.
def logodds(ca, cb, prior):
    na, nb, a0 = sum(ca.values()), sum(cb.values()), sum(prior.values())
    res = {}
    for w in [w for w in prior if ca[w] + cb[w] >= 20]:
        aw = prior[w]
        d = np.log((ca[w] + aw) / (na + a0 - ca[w] - aw)) - np.log((cb[w] + aw) / (nb + a0 - cb[w] - aw))
        res[w] = d / np.sqrt(1 / (ca[w] + aw) + 1 / (cb[w] + aw))
    return pd.Series(res).sort_values()
en = posts[posts.lang == 'en']
prior = collections.Counter({w: n * 0.01 for w, n in counts(en.text).items()})
by = {l: counts(en[en.label == l].text) for l in ('left', 'right', 'neutral', 'Unclear')}
z_nu = logodds(by['neutral'], by['left'] + by['right'], prior)
z_unc = logodds(by['Unclear'], by['left'] + by['right'] + by['neutral'], prior)
R = {'post_inglesi': int(len(en)), 'quota_inglesi': float(len(en) / len(posts)),
     'neutrali_contro_politici': {'neutrali': z_nu.tail(20).index[::-1].tolist(), 'politici': z_nu.head(20).index.tolist()},
     'incerti_contro_etichettati': {'incerti': z_unc.tail(20).index[::-1].tolist(), 'etichettati': z_unc.head(20).index.tolist()}}
print(f"post in inglese: {R['post_inglesi']} ({R['quota_inglesi']:.1%})")
for k in ('neutrali_contro_politici', 'incerti_contro_etichettati'):
    for g, ws in R[k].items(): print(f'{k} / {g}: {", ".join(ws)}')
json.dump(R, open(out, 'w'), indent=1, ensure_ascii=False)
