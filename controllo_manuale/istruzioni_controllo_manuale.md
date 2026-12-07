# Istruzioni del controllo manuale

Queste sono le istruzioni date alle due annotatrici, A e S, nella scheda «Istruzioni» del foglio Excel. Ogni annotatrice ha letto i post di 60 utenti (codici anonimi H01–H60) senza conoscere l'etichetta ufficiale. Le definizioni delle classi sono le stesse date al modello linguistico (`etichettatura_llm/istruzioni_etichettatura.md`).

## Testo delle istruzioni

Controllo umano dell'etichettatura (ALCNA, Bluesky). Da fare da sola, senza parlarne con l'altra persona finché entrambe non avete finito.

Ogni riga del foglio «Utenti» è un utente di Bluesky: un codice e un campione dei suoi post politici di aprile-giugno 2023 (contesto USA), separati da righe vuote. I post sono tradotti in italiano; accanto c'è l'originale in inglese, da guardare quando la traduzione lascia dubbi (ironia, giochi di parole).

Per ogni utente scegli nella colonna «Etichetta» quale orientamento politico esprime l'AUTORE dei post:

- sinistra = posizioni di sinistra, progressiste o liberal nel senso statunitense (vicine ai Democratici o più a sinistra, critica a repubblicani e conservatori da sinistra);
- destra = posizioni di destra o conservatrici nel senso statunitense (vicine ai Repubblicani o più a destra, critica a democratici e progressisti da destra);
- neutrale = nessun orientamento sinistra-destra (contenuti senza presa di posizione, informazione equilibrata, temi su cui non si schiera);
- incerto = dal testo non si riesce a dire (troppo scarso, ambiguo o contraddittorio).

Regole: giudica la posizione dell'autore, non quella delle persone citate (attenzione a ironia, sarcasmo e citazioni riportate per criticarle). Usa solo il testo: non cercare gli account online e non guardare altri file del progetto. Valuta ogni utente da solo, senza cercare di bilanciare le classi.

Nella colonna «Sicurezza» indica quanto sei sicura (1 = poco, 2 = abbastanza, 3 = molto). «Note» è facoltativa.

Tempo indicativo: un'ora. Alla fine salva il file e mandalo ad A.

## Il foglio da compilare

La scheda «Utenti» ha una riga per utente con le colonne: Codice, Testo dei post (italiano), Testo originale (inglese), Etichetta (menu a tendina: sinistra, destra, neutrale, incerto), Sicurezza (1, 2, 3), Note.

Il foglio si genera con `crea_fogli.py`; il confronto a due classi (politico / non politico) è la parte D di `binario/code/etichette.py`, quello a quattro classi è in `studio_precedente/code/controllo_manuale.py`. I testi degli utenti, le traduzioni, la chiave dei codici e i fogli compilati non sono pubblicati.
