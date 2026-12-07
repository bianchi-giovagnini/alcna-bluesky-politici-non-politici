# Istruzioni di classificazione

## Il compito

Ogni riga del file di input è un utente di Bluesky. Contiene un codice anonimo e un campione dei suoi post scritti tra aprile e giugno 2023, uniti in un unico testo (i post sono separati da righe vuote). Quasi tutti i testi sono in inglese e riguardano la politica degli Stati Uniti.

Classifica l'opinione politica espressa da ogni utente nei suoi post in una di queste categorie:

- **sinistra**: opinioni progressiste o liberal (vicine ai Democratici o più a sinistra);
- **centro**: opinioni moderate o centriste (posizioni di compromesso, sostegno a soluzioni bipartisan, critica a entrambi gli schieramenti);
- **destra**: opinioni conservatrici (vicine ai Repubblicani o più a destra);
- **neutrale**: nessuna opinione politica (notizie riportate senza commento, contenuti non politici);
- **incerto**: il testo non permette di scegliere una delle categorie precedenti.

## Regole

- Usa solo il testo. Non cercare informazioni sugli account, non usare il web, non fare ipotesi dai nomi utente o dai link.
- Non leggere altri file oltre a queste istruzioni e al tuo file di input.
- Ogni utente si valuta da solo, senza confrontarlo con gli altri del lotto e senza cercare di bilanciare le categorie.

## Formato di uscita

Un file JSONL con **una riga per utente**, nello **stesso ordine** dell'input, con **tutti** i codici dell'input e nessun altro:

```json
{"codice": "U12345", "etichetta": "sinistra", "motivo": "sostiene il diritto all'aborto e critica i repubblicani"}
```

- `etichetta` è una tra `sinistra`, `centro`, `destra`, `neutrale`, `incerto`.
- `motivo` è una frase in italiano di al massimo 20 parole.
- Nessun testo fuori dalle righe JSON.
