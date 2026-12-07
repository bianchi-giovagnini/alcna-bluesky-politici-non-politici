# Bluesky: utenti politici e non politici

Codice del progetto di Advanced Laboratory of Complex Network Analysis, Università di Pisa, a.a. 2026/27, di Alice Giovagnini e Sofia Bianchi.

Ci chiediamo se il comportamento su Bluesky (aprile–giugno 2023) distingue chi parla di politica da chi non ne parla. Le classi sono due: politici (etichetta ufficiale sinistra o destra, 4.761 utenti) e non politici (neutrali, 8.047). Gli Incerti (3.359) sono esclusi. Ogni ipotesi si verifica con un modello nullo (1.000 istanze, salvo dove indicato) e uno z-score, con il p ricavato dalla normale standard.

Il report finale è in [report/Esposizione_e_partecipazione_politica_su_Bluesky.pdf](report/Esposizione_e_partecipazione_politica_su_Bluesky.pdf).

Nei codici e nei risultati A = Alice Giovagnini e S = Sofia Bianchi: le due lettere indicano sia le esecuzioni del modello lanciate da ciascuna (cartelle `esecuzioni/A` e `esecuzioni/S`) sia i fogli del controllo manuale (`foglio_A.xlsx` e `foglio_S.xlsx`).

## Contenuto

| Percorso | Che cosa fa |
| --- | --- |
| `report/` | report finale in PDF |
| `code/user_month_features.py` | estrazione delle variabili per utente e mese (azioni, destinatari, esposizione al feed F) |
| `code/extract_round2.py` | estrazione dell'esposizione al feed RC e degli archi di like e risposte |
| `code/extract_round4.py` | estrazione del ritmo orario delle azioni (usato da H4) |
| `code/extract_round5.py` | estrazione degli archi di citazione |
| `code/features.py` | caricamento della tabella per utente e delle variabili di stile di H4 |
| `code/dati.py` | numeri della descrizione dei dati: copie eliminate dalla deduplica, azioni per tipo e per mese |
| `code/parole.py` | parole che distinguono i neutrali dai politici e gli Incerti dagli altri (log-odds) |
| `code/backboning.py` | noise corrected backbone e disparity filter, copia invariata del codice di M. Coscia, dal repository `sna-unipi/ANC-lectures-notebooks` |
| `binario/code/comune.py` | funzioni comuni, classi P/N e test z |
| `binario/code/extract_binario.py` | estrazione delle sessioni di esposizione e dei primi contatti, un mese per volta |
| `binario/code/etichette.py` | verifica delle etichette (rietichettatura alla cieca e controllo a mano) |
| `binario/code/analisi.py` | H1, H2a, H2b, H3a, H3b, contesto di rete (CTX) e assortatività locale (LOC) |
| `binario/code/h4.py` | H4 (classificazione P/N) e H2a-bis |
| `binario/code/figure.py` | figure della catena dell'esposizione (H2a) e delle pendenze di H3a, in italiano o in inglese |
| `binario/code/gradi.py` | figura delle distribuzioni dei gradi nei quattro strati |
| `binario/results/` | risultati aggregati (JSON e riepiloghi di testo) |
| `controllo_manuale/` | istruzioni del controllo a mano delle annotatrici A e S (60 utenti) e `crea_fogli.py`, che genera i fogli da compilare |
| `etichettatura_llm/` | rietichettatura alla cieca con un modello linguistico (Claude Sonnet e Opus): `campioni.py` (campioni, lotti anonimi e chiavi), le istruzioni (originali, da classificatore semplice e in inglese), `salva.py` (estrae le risposte) e `verifica.py` (controlla i lotti), senza i testi |
| `studio_precedente/code/` | analisi dello studio precedente su sinistra e destra: like agli stessi post (`estrai_like_post.py`, `like_post.py`), rietichettatura contro etichette ufficiali e tra esecuzioni (`rietichettatura.py`), destra riletta e omofilia (`destra.py`), controllo a mano a quattro classi (`controllo_manuale.py`) |
| `studio_precedente/results/` | risultati aggregati dello studio precedente |

## Esecuzione

Tutti i comandi si lanciano dalla cartella principale del repository, con i dati in `ProjectData/` (vedi sotto). Servono circa 8 GB di RAM: le estrazioni leggono un mese per volta.

```bash
pip install -r requirements.txt
D=ProjectData/student_group_2
mkdir -p results/features results/round2 results/round4 results/round5 results/round7 binario/results/estrazione figure

# 1. estrazioni dai dati grezzi
for m in 04 05 06; do
  python3 code/user_month_features.py $D $m results/features/user_month_$m.csv
  python3 code/extract_round2.py $D $m results/round2
  python3 code/extract_round4.py $D $m results/round4
  python3 code/extract_round5.py $D $m results/round5
  python3 binario/code/extract_binario.py $D $m binario/results/estrazione
  python3 studio_precedente/code/estrai_like_post.py $D $m results/round7
done

# 2. dati e test delle ipotesi
python3 code/dati.py $D results/features binario/results/dati.json | tee binario/results/dati.txt
python3 code/parole.py $D binario/results/parole.json | tee binario/results/parole.txt
for s in H1 H2a H2b H3a H3b CTX LOC; do python3 binario/code/analisi.py $s | tee binario/results/$s.txt; done
python3 binario/code/h4.py | tee binario/results/H4.txt
python3 studio_precedente/code/like_post.py | tee studio_precedente/results/like_post.txt

# 3. figure (it oppure en)
python3 binario/code/figure.py figure it
python3 binario/code/gradi.py figure it
```

`etichettatura_llm/campioni.py` costruisce dai dati grezzi i lotti anonimi e le chiavi (`python3 etichettatura_llm/campioni.py $D etichettatura`). Le risposte del modello e i fogli compilati a mano contengono parafrasi dei post e stanno, con le chiavi, nella cartella `etichettatura/`, che non è pubblicata. Per questo `binario/code/etichette.py`, `controllo_manuale/crea_fogli.py`, `studio_precedente/code/rietichettatura.py`, `destra.py` e `controllo_manuale.py` non si possono rilanciare dal repository; i loro risultati aggregati sono in `binario/results/etichette.*` e in `studio_precedente/results/`.

I semi casuali sono fissi in ogni script.

## Dati

I dati non sono pubblici e non sono inclusi. Vanno messi in `ProjectData/`: `student_group_2/` (post, like, follow, esposizione ed etichette ufficiali), `activity_profiles/` ed `etichette_utenti_2023_04-06.csv`. Il dataset è pseudonimizzato e non si pubblica nemmeno in forma derivata: per questo `.gitignore` esclude `ProjectData/`, `results/` e le estrazioni in `binario/results/estrazione/`.

## Autrici

Alice Giovagnini, Sofia Bianchi.
