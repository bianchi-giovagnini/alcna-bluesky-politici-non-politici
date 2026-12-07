"""Controlla ogni output/lotto_XX.jsonl rispetto a input/lotto_XX.jsonl: JSON valido, stessi codici nello stesso ordine,
punteggi in [0, 1], etichetta valida e coerente con la regola di istruzioni_etichettatura.md.
Legge solo i codici dell'input, mai il significato dei testi. Stampa una riga per lotto e un riepilogo finale.
Uso (dentro la cartella del pacchetto): python3 verifica.py
"""
import glob, json, os
CL = ['sinistra', 'destra', 'neutrale']
# Regola fissa delle istruzioni: classe col punteggio più alto se >= 0,5 e senza pari merito.
def rule(r):
    s = sorted(((r[c], c) for c in CL), reverse=True)
    return s[0][1] if s[0][0] >= 0.5 and s[0][0] > s[1][0] else 'incerto'
ok, todo = [], []
for fi in sorted(glob.glob('input/lotto_*.jsonl')):
    name = os.path.basename(fi); fo = os.path.join('output', name)
    # Codici attesi, nell'ordine dell'input.
    codes = [json.loads(l)['codice'] for l in open(fi) if l.strip()]
    if not os.path.exists(fo): todo.append(name); print(f'{name}: da fare'); continue
    err = []
    try:
        rows = [json.loads(l) for l in open(fo) if l.strip()]
    except Exception as e:
        rows = []; err.append(f'JSON non valido ({e})')
    if rows and [r.get('codice') for r in rows] != codes: err.append('codici diversi o in ordine diverso dall\'input')
    for r in rows:
        try:
            if not all(0 <= float(r[c]) <= 1 for c in CL): err.append(f'{r["codice"]}: punteggio fuori da 0-1')
            elif r['etichetta'] != rule({c: float(r[c]) for c in CL}): err.append(f'{r["codice"]}: etichetta incoerente con i punteggi')
        except Exception:
            err.append(f'{r.get("codice")}: campi mancanti')
    if err: todo.append(name); print(f'{name}: DA RIFARE - ' + '; '.join(err[:3]))
    else: ok.append(name); print(f'{name}: ok ({len(rows)} utenti)')
print(f'\nRIEPILOGO: {len(ok)} lotti ok, {len(todo)} da fare o da rifare' + (': ' + ', '.join(todo) if todo else ''))
