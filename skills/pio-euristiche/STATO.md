# Stato del lavoro – skill pio-euristiche

## Fatto (27/11/2026)
- `scripts/classifica_mano.py`: categoria della mano (stessi nomi di HAND_RANKING in app.py), kicker GK/WK, progetti (FD, nut FD, OESD, gutshot, backdoor), blocker, texture e struttura del board. Provato a mano su casi noti di flop, turn e river.
- `scripts/analizza_spot.py`: legge un export per combo (CSV o range per azione) e produce strategia per classe, mani miste ed eccezioni con le caratteristiche che le distinguono. Provato solo su dati inventati.
- `references/euristiche-utente.md`: euristiche SRP BTN vs BB copiate dalla tab Range di app.py.
- `references/principi-teorici.md`: principi generali per spiegare il solver.
- `references/formati-pio.md`: formati noti (dall'app) e da verificare.

## Fatto (11/12/2026)
- Realizzazione dell'equity (EQR) e pot share in tutta la skill: formule e regole in `principi-teorici.md` §4bis, flusso in `SKILL.md`, calcolo in `analizza_spot.py --pot` (range, classi, azioni). Provato sull'esempio finto con una colonna di equity aggiunta.
- Le stesse formule sono nell'app postflop (vista B6) e nella diagnostica del solver preflop.

## Manca
1. **Un export reale di Pio per combo** (il formato in `formati-pio.md` §3 è un'ipotesi): serve per collaudare il parser.
2. **PioLens**: non trovato in GitHub, Drive o Gmail. Serve il codice o la cartella per riusarne il parser.
3. **Libri e corsi** dell'utente da cui estrarre euristiche (sezione "Da libri e corsi" in `principi-teorici.md`).
4. Fonte delle euristiche già in app.py (corso? studio personale?).
5. Euristiche per CO/HJ/LJ vs BB.
6. Eventuale tab "Spiegazione" in app.py che usa `analizza_spot.py`.
7. Installare la skill nell'account (cartella da zippare e caricare come le altre skill).

## Decisioni dell'utente
- 11/12/2026: la realizzazione dell'equity è molto importante ovunque (postflop, preflop, euristiche) e va calcolata bene.
