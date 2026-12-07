# Istruzioni di etichettatura

## Il compito

Ogni riga del file di input è un utente di Bluesky. Contiene un codice anonimo e un campione dei suoi post scritti tra aprile e giugno 2023, uniti in un unico testo (i post sono separati da righe vuote). Quasi tutti i testi sono in inglese e si riferiscono al contesto degli Stati Uniti.

Per ogni utente devi stimare il suo **orientamento politico** sull'asse sinistra–destra, basandoti **solo** sul testo che ricevi.

## I tre punteggi

Assegna tre punteggi **indipendenti** tra 0 e 1, con due decimali. Non sono probabilità: non devono sommare a 1.

- **sinistra**: quanto i post esprimono posizioni di sinistra, progressiste o liberal nel senso statunitense (vicine ai Democratici o più a sinistra, sostegno a cause progressiste, critica a repubblicani e conservatori da sinistra).
- **destra**: quanto i post esprimono posizioni di destra o conservatrici nel senso statunitense (vicine ai Repubblicani o più a destra, sostegno a cause conservatrici, critica a democratici e progressisti da destra).
- **neutrale**: quanto i post sono privi di un orientamento sinistra–destra (contenuti senza presa di posizione, informazione equilibrata, argomenti su cui non si schierano).

Scala indicativa: 0 = per niente; 0,5 = presente ma non netto; 1 = chiaro e ripetuto.

## L'etichetta

L'etichetta segue dai punteggi, con questa regola fissa:

1. prendi il punteggio più alto tra sinistra, destra e neutrale;
2. se è almeno 0,5 ed è più alto degli altri due, l'etichetta è quella classe (`sinistra`, `destra` o `neutrale`);
3. altrimenti (nessun punteggio arriva a 0,5, oppure c'è un pari merito al massimo) l'etichetta è `incerto`.

`incerto` vuol dire che dal testo non si riesce a dire l'orientamento: testo troppo scarso, ambiguo o contraddittorio.

## Regole

- Giudica la posizione dell'**autore**, non quella delle persone citate. Attenzione all'ironia, al sarcasmo e alle citazioni riportate per criticarle.
- Usa solo il testo. Non cercare informazioni sugli account, non usare il web, non fare ipotesi dai nomi utente o dai link.
- Non leggere altri file oltre a queste istruzioni e al tuo file di input.
- Ogni utente si valuta da solo, senza confrontarlo con gli altri del lotto e senza cercare di bilanciare le classi.

## Formato di uscita

Un file JSONL con **una riga per utente**, nello **stesso ordine** dell'input, con **tutti** i codici dell'input e nessun altro:

```json
{"codice": "U12345", "sinistra": 0.80, "destra": 0.05, "neutrale": 0.10, "etichetta": "sinistra", "motivo": "critica ripetuta ai repubblicani su aborto e armi"}
```

- `etichetta` è una tra `sinistra`, `destra`, `neutrale`, `incerto`, e deve rispettare la regola sopra.
- `motivo` è una frase in italiano di al massimo 20 parole.
- Nessun testo fuori dalle righe JSON.
