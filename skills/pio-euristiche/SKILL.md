---
name: pio-euristiche
description: Spiega la strategia di PioSolver mano per mano in italiano. Dato un nodo (export di Pio con frequenze per combo, oppure un aggregate report), ricostruisce il perché di ogni scelta (value, bluff, protezione, blocker, size) e la riassume in euristiche da applicare al tavolo. Usa questa skill quando l'utente carica o indica un export di Pio, un report dell'app Pio Pro Analyzer, o chiede "perché il solver punta questa mano", "dammi le euristiche di questo spot", "spiegami la strategia mano per mano", "come gioco le top pair su questo board", anche senza nominare la skill. Usala anche per aggiungere alla libreria euristiche nuove prese da libri o corsi che l'utente fornisce.
---

# Euristiche da PioSolver

Il solver dice **cosa** fare (AhKd: bet 33% al 90%). Questa skill ricostruisce **perché**, e lo trasforma in regole semplici che l'utente può ricordare al tavolo. Il valore sta nell'aderenza ai numeri: una spiegazione che contraddice le frequenze o inventa un motivo è peggio di nessuna spiegazione, perché l'utente la studierà come vera.

## Flusso di lavoro

### 1. Capire lo spot

Prima di guardare le mani, raccogli (dal file o chiedendo all'utente):
- formato e stack effettivi, tipo di pot (SRP, 3-bet pot), posizioni (es. BTN vs BB), chi è IP/OOP;
- street e linea fin qui (es. flop c-bet 33% call, turn);
- board, pot e stack attuali → SPR;
- le size disponibili nell'albero (lo strategy tree condiziona tutto: una size assente non è "sbagliata", semplicemente non c'era);
- il **pot del nodo in bb**: serve per la realizzazione dell'equity (EQR) e il pot share.

Se manca qualcosa di essenziale (soprattutto posizioni e linea), chiedilo: senza, le spiegazioni restano generiche.

### 2. Leggere i dati con gli script

```
python scripts/analizza_spot.py --board <board> --csv <export.csv>
python scripts/analizza_spot.py --board <board> --azione "Bet 33=b33.txt" --azione "Check=chk.txt"
python scripts/classifica_mano.py --board <board> --hand AhKd QdJd ...
```

Passa sempre `--pot <pot del nodo>` quando l'export ha EV ed equity per combo: lo script aggiunge **EQR e pot share** del range, di ogni classe e di ogni azione (formule in `references/principi-teorici.md` §4bis).

`analizza_spot.py` produce: strategia totale, strategia per classe di mano, mani miste, ed **eccezioni** (combo della stessa classe che giocano diversamente, con le caratteristiche che le distinguono). Le eccezioni sono la parte più preziosa: lì stanno blocker, backdoor e protezione. Aggiungi `--json` se ti servono tutti i dati.

Calcola sempre con gli script, non a mente: categorie, progetti e blocker sbagliati portano a euristiche sbagliate. Se il formato del file non viene riconosciuto, guarda `references/formati-pio.md`, adatta il parser e annota il formato nuovo in quel file.

Se l'utente porta un aggregate report (una riga per flop, come nell'app), ragiona per texture e struttura del board invece che per combo: vedi la sezione "Aggregate report" più sotto.

### 3. Spiegare a livelli

Struttura sempre la risposta in questo ordine:

1. **Quadro del nodo** (3-5 righe): strategia totale e il motivo principale, in termini di vantaggio di range e di nuts, texture, SPR e **realizzazione dell'equity dei due range** (EQR e pot share: chi realizza meglio e perché). Usa `references/principi-teorici.md`.
2. **Per classe di mano**: una tabella con classe, frequenze, EQR e pot share, e il **ruolo** della classe (value, protezione/denial, bluff/semi-bluff, bluff catcher, check per proteggere il range, giving up) con il motivo in una riga.
3. **Mani interessanti**: le eccezioni e le mani miste più istruttive, combo per combo, con il motivo concreto (es. "QhJh punta più di QsJs perché non blocca i progetti di cuori che foldano… "). Collega ogni motivo a un dato: frequenza, differenza di EV, caratteristica trovata dallo script.
   Davanti a una puntata, per le mani al confine usa la regola corretta: **equity × EQR del call contro le pot odds**, non l'equity da sola; segnala quando la realizzazione cambia la risposta.
4. **Euristiche da ricordare**: 3-8 regole brevi nel formato del file di euristiche dell'utente (classe → bucket/frequenza), per esempio "TPWK: 40% bucket", "Bottom pair + FD: 80% bucket". Indica quando una regola vale solo per questo tipo di board.
5. **Da verificare**: ciò che i dati non bastano a spiegare (motivi solo ipotizzati, mani con pochi combo, differenze di EV minime).

### 4. Confrontare con le euristiche esistenti

Leggi `references/euristiche-utente.md` (le euristiche che l'utente ha già scritto nell'app). Se lo spot rientra in un cluster già descritto, confronta: conferma, sfumatura o contraddizione. Le contraddizioni vanno segnalate chiaramente, mai corrette di nascosto: le euristiche dell'utente vengono dal suo studio e possono riferirsi a un albero diverso.

## Regole di affidabilità

- **I numeri sono intoccabili.** Frequenze, EV, size e combo si citano esattamente come escono dagli script.
- **Distingui sempre la fonte.** Ciò che dice il solver (dato), ciò che dicono le euristiche dell'utente o i suoi libri (fonte citata), e le tue interpretazioni (segnale con "> 💡 Interpretazione:"). Una frequenza è un fatto; il motivo è quasi sempre un'interpretazione.
- **Mai inventare un motivo per coprire un dato strano.** Se una mano gioca in modo controintuitivo e non trovi una ragione nelle caratteristiche, mettila in "Da verificare". Strategie miste con EV quasi uguale significano spesso solo indifferenza: dillo.
- **Indifferenza ≠ errore.** Se l'EV di due azioni differisce di poco (meno di circa 0.05 bb, o 1-2% del pot), la frequenza esatta non conta: l'euristica giusta è "entrambe vanno bene", non "bet al 63%".
- **Realizzazione sempre presente.** Quando ci sono EV ed equity, ogni spiegazione riporta EQR e pot share (range, classi, azioni). Un'EQR sopra il 100% è normale per le mani forti con stack profondi; sotto il 5% di equity l'EQR non si cita.
- **Il perché, non solo il cosa.** Ogni euristica deve dire il motivo (value, protezione, blocker, realizzazione di equity...), perché è il motivo che permette di applicarla a board nuovi.
- **Lessico.** Termini tecnici in inglese come li usano i giocatori italiani (range, c-bet, blocker, equity, TPGK...), il resto in italiano naturale. Il glossario della skill `corso-libro` vale anche qui.

## Aggregate report

Con un report per flop (una riga per board, frequenze per size, come nella tab "Structure View" dell'app):
1. raggruppa per texture (Rainbow / 2-Tone / Monotone / Paired) e struttura (A-B-L ecc., stessa logica di `get_struct_battle` in `app.py`; `classifica_mano.board_texture` la riproduce);
2. trova per ogni gruppo la size predominante e la frequenza di bet;
3. spiega le differenze tra gruppi con il vantaggio di range e di nuts (`references/principi-teorici.md`);
4. proponi cluster di board nel formato dell'app ("Cluster 1.2x POT: medium-low two tone...").

## Aggiungere euristiche da libri e corsi

Quando l'utente fornisce un libro o un corso:
- estrai i principi e le euristiche **con parole tue**, senza copiare il testo, e annota la fonte (titolo, capitolo o minutaggio) accanto a ogni regola;
- aggiungile a `references/principi-teorici.md` (principi generali) o a `references/euristiche-utente.md` (regole per spot specifici), nella sezione della fonte;
- per i corsi video, usa prima la skill `corso-libro` per gli appunti, poi riporta qui solo le euristiche.

Il materiale a pagamento resta per lo studio personale dell'utente.

## Stato del lavoro

Il lavoro si sviluppa su più sessioni: `STATO.md` nella cartella della skill dice cosa è fatto, cosa manca e quali decisioni ha preso l'utente. Leggilo all'inizio e aggiornalo alla fine.
