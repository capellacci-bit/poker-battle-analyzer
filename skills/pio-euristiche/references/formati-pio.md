# Formati dei file di PioSolver

Cosa sappiamo dei file che la skill deve leggere. Le ricerche online non hanno trovato documentazione pubblica dei formati di export: tutto ciò che è segnato "da verificare" va confermato su un file reale dell'utente, poi aggiornato qui.

## 1. Aggregate report per flop (già usato dall'app)

Letto da `app.py` nelle tab "Structure View" e "Battle Mode".
- Alcune righe di intestazione, poi una riga di header che contiene `Flop` (e `Equity` nella Structure View).
- Una riga per flop; il flop è scritto con spazi (`Ks 7d 2c`).
- Le colonne di frequenza contengono `BET` e `freq` o `%` nel nome; la size è il numero nel nome della colonna.
- Separatore virgola; i decimali possono avere la virgola, e i valori il simbolo `%`.

## 2. Report per categoria di mano (tab Overview/Detail dell'app)

Letto da `load_and_process` in `app.py`.
- Colonne `flop` (e opzionalmente `turn`).
- Colonne numeriche nel formato `<prefisso size> <CATEGORIA>`, es. `b33 TOP_PAIR`, con `c` per il check e `OVERALL` per il totale.
- Le categorie corrispondono a `HAND_RANKING` in `app.py`. `scripts/classifica_mano.py` usa gli stessi nomi.

## 3. Strategia per combo di un nodo (da verificare)

È il formato che serve per spiegare **mano per mano**. Due ipotesi gestite da `scripts/analizza_spot.py`:
- **CSV/TSV** con una colonna di combo (`AhKd`) e una colonna per azione; colonne opzionali `Weight`, `EV <azione>`, `Equity`. Frequenze 0-1 o 0-100.
- **Range per azione** nel formato testo di Pio, `AhKd:0.5,AcKd:1,...`, un file per azione.

Quando l'utente porta il primo export reale:
1. annota qui da dove l'ha esportato (PioViewer: quale menu o comando, oppure script/UPI);
2. copia le prime 5 righe come esempio;
3. se il parser non lo riconosce, adattalo e aggiungi un esempio in `esempi/`.

## 4. Script UPI (opzionale, più avanti)

PioSolver ha un'interfaccia di scripting (UPI) per estrarre strategie da file `.cfr` in modo automatico. Utile per estrarre molti nodi in serie. Richiede PioSolver sul PC dell'utente: da questa sessione cloud non si può lanciare.
