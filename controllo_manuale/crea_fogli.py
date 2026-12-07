"""Controllo manuale della rietichettatura: lo stesso compito fatto a mano su 60 utenti del campione principale.

30 di destra ufficiale + 10 di sinistra + 10 neutrali + 10 Unclear (seme 2), mescolati, con codici nuovi H01..H60 (non quelli del pacchetto).
Se esiste <out>/controllo_umano/traduzioni_it.jsonl (traduzioni italiane di un modello senza contesto del progetto),
il foglio mostra prima il testo italiano e accanto l'originale inglese.
  <out>/controllo_umano/foglio_A.xlsx, foglio_S.xlsx           fogli identici: istruzioni + 60 testi + menu a tendina da compilare
  <out>/controllo_umano/chiave_umani.csv                       codice H -> codice del pacchetto, utente, etichetta ufficiale (segreta)
Uso (da Progetto/): python3 controllo_manuale/crea_fogli.py etichettatura
"""
import csv, json, os, random, sys
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.worksheet.datavalidation import DataValidation
# Argomento: cartella dell'etichettatura; si leggono la chiave dei codici e i testi del pacchetto.
out = sys.argv[1]; d0 = f'{out}/controllo_umano'; os.makedirs(d0, exist_ok=True)
key = [r for r in csv.DictReader(open(f'{out}/chiave_codici.csv')) if r['insieme'] == 'campione']
text = {}
for f in sorted(os.listdir(f'{out}/pacchetto/input')):
    for l in open(f'{out}/pacchetto/input/{f}'):
        r = json.loads(l); text[r['codice']] = r['testo']
# 60 utenti estratti a caso dal campione (non scelti tra i casi dubbi): 30 di destra ufficiale e 10 per gli altri
# gruppi, mescolati e con codici nuovi H01-H60, così dal foglio non si capisce l'etichetta ufficiale.
rng = random.Random(2)
pick = []
for lab, n in [('right', 30), ('left', 10), ('neutral', 10), ('Unclear', 10)]:
    pick += rng.sample(sorted((r for r in key if r['label'] == lab), key=lambda r: r['codice']), n)
rng.shuffle(pick)
rows = [(f'H{i + 1:02d}', r) for i, r in enumerate(pick)]
trf = f'{d0}/traduzioni_it.jsonl'
it = {json.loads(l)['codice']: json.loads(l)['testo_it'] for l in open(trf)} if os.path.exists(trf) else {}
# Chiave segreta: non va mai data a chi compila i fogli.
with open(f'{d0}/chiave_umani.csv', 'w', newline='') as f:
    w = csv.writer(f); w.writerow(['codice_umano', 'codice', 'user', 'label']); w.writerows([[h, r['codice'], r['user'], r['label']] for h, r in rows])
# Istruzioni per le annotatrici: stesse definizioni date al modello, scritte per una persona.
ISTR = [
    'Controllo umano dell\'etichettatura (ALCNA, Bluesky). Da fare da sola, senza parlarne con l\'altra persona finché entrambe non avete finito.',
    '',
    'Ogni riga del foglio «Utenti» è un utente di Bluesky: un codice e un campione dei suoi post politici di aprile-giugno 2023 (contesto USA), separati da righe vuote. I post sono tradotti in italiano; accanto c\'è l\'originale in inglese, da guardare quando la traduzione lascia dubbi (ironia, giochi di parole).',
    'Per ogni utente scegli nella colonna «Etichetta» quale orientamento politico esprime l\'AUTORE dei post:',
    '  sinistra = posizioni di sinistra, progressiste o liberal nel senso statunitense (vicine ai Democratici o più a sinistra, critica a repubblicani e conservatori da sinistra);',
    '  destra = posizioni di destra o conservatrici nel senso statunitense (vicine ai Repubblicani o più a destra, critica a democratici e progressisti da destra);',
    '  neutrale = nessun orientamento sinistra-destra (contenuti senza presa di posizione, informazione equilibrata, temi su cui non si schiera);',
    '  incerto = dal testo non si riesce a dire (troppo scarso, ambiguo o contraddittorio).',
    '',
    'Regole: giudica la posizione dell\'autore, non quella delle persone citate (attenzione a ironia, sarcasmo e citazioni riportate per criticarle). Usa solo il testo: non cercare gli account online e non guardare altri file del progetto. Valuta ogni utente da solo, senza cercare di bilanciare le classi.',
    'Nella colonna «Sicurezza» indica quanto sei sicura (1 = poco, 2 = abbastanza, 3 = molto). «Note» è facoltativa.',
    'Tempo indicativo: un\'ora. Alla fine salva il file e mandalo ad A.',
]
# Un foglio per annotatrice (A e S): scheda «Istruzioni» e scheda «Utenti» da compilare.
for who in ['A', 'S']:
    wb = Workbook(); ws = wb.active; ws.title = 'Istruzioni'
    for i, t in enumerate(ISTR, 1):
        c = ws.cell(i, 1, t); c.alignment = Alignment(wrap_text=True, vertical='top')
    ws.column_dimensions['A'].width = 120; ws['A1'].font = Font(bold=True)
    u = wb.create_sheet('Utenti')
    H = ['Codice', 'Testo dei post (italiano)', 'Testo originale (inglese)', 'Etichetta', 'Sicurezza', 'Note'] if it else ['Codice', 'Testo dei post', 'Etichetta', 'Sicurezza', 'Note']
    for j, h in enumerate(H, 1):
        c = u.cell(1, j, h); c.font = Font(bold=True); c.fill = PatternFill('solid', fgColor='E7F1FB')
    # Menu a tendina per l'etichetta e per la sicurezza, così non ci sono errori di battitura da correggere dopo.
    dv = DataValidation(type='list', formula1='"sinistra,destra,neutrale,incerto"', allow_blank=True); u.add_data_validation(dv)
    dv2 = DataValidation(type='list', formula1='"1,2,3"', allow_blank=True); u.add_data_validation(dv2)
    for i, (h, r) in enumerate(rows, 2):
        u.cell(i, 1, h); txts = [it[h], text[r['codice']]] if it else [text[r['codice']]]
        for j, t in enumerate(txts, 2):
            c = u.cell(i, j, t); c.alignment = Alignment(wrap_text=True, vertical='top')
        e = 2 + len(txts); L = 'ABCDEF'
        dv.add(f'{L[e - 1]}{i}'); dv2.add(f'{L[e]}{i}')
    # Larghezza delle colonne e prima colonna bloccata.
    for col, wd in zip('ABCDEF', [9, 80, 60, 13, 11, 30] if it else [9, 110, 13, 11, 30]): u.column_dimensions[col].width = wd
    u.freeze_panes = 'B2'
    wb.save(f'{d0}/foglio_{who}.xlsx')
print(f'{len(rows)} utenti; fogli in {d0}')
