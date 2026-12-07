"""Estrae le righe JSON da risposte/lotto_XX.txt (le risposte del modello, salvate così come sono) in output/lotto_XX.jsonl.
Non si corregge nulla: si scarta solo il testo che non è una riga JSON (per esempio i delimitatori di codice). Uso: python3 salva.py
"""
import glob, json, os
os.makedirs('output', exist_ok=True)
for f in sorted(glob.glob('risposte/lotto_*.txt')):
    rows = []
    for l in open(f, encoding='utf-8-sig'):
        # Tiene solo le righe che sono oggetti JSON, senza correggerle.
        l = l.strip().rstrip(',')
        if l.startswith('{') and l.endswith('}'):
            try: rows.append(json.loads(l))
            except ValueError: print(f, 'riga non valida:', l[:60])
    name = os.path.basename(f)[:-4]
    with open(f'output/{name}.jsonl', 'w', encoding='utf-8') as o:
        for r in rows: o.write(json.dumps(r) + '\n')
    print(name, len(rows), 'righe')
