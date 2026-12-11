# Principi teorici per spiegare il solver

Questi sono i "perché" con cui si spiega quasi ogni scelta del solver. Sono principi generali di teoria dei giochi applicata al poker, scritti con parole nostre. Ogni volta che l'utente aggiunge un libro o un corso, le regole nuove vanno in una sezione "Da <fonte>" in fondo, con il riferimento.

Ricorda: il solver non "ragiona" così. Massimizza l'EV. Questi principi sono il modo in cui noi riassumiamo il risultato. Vanno sempre verificati sui numeri del nodo.

## 1. Il nodo: frequenza e size

- **Vantaggio di range → frequenza.** Chi ha più equity media sul board può puntare più spesso, anche con size piccole e molte mani. Esempio tipico: PFR IP su board alti e secchi (K72r) ha più Kx forti e overpair → c-bet alta frequenza, size piccola.
- **Vantaggio di nuts → size.** Chi ha più mani al top (set, doppie, nuts) e l'avversario no può usare size grandi e overbet, con un range polarizzato. Se i nuts sono divisi, size più piccole.
- **Range polarizzato → size grande.** Se il range di bet è fatto di mani molto forti e bluff, una size grande massimizza il valore e la fold equity. Se è lineare/merged (molte mani medie che vogliono value da peggio), size piccola.
- **Texture statica vs dinamica.** Su board statici (le carte successive cambiano poco) si può checkare di più e puntare piccolo; su board dinamici (molti progetti) si punta per protezione e per far pagare i progetti, spesso più grande.
- **SPR e geometria.** Con SPR basso le mani medio-forti diventano mani da stack-off e il gioco si semplifica. La size spesso è scelta per arrivare al river con un jam di dimensione sensata (geometric sizing).
- **Posizione.** IP realizza meglio l'equity: può checkare dietro mani medie e prendere free card. OOP checka di più e protegge il range di check.

## 2. Il ruolo di ogni mano

Per ogni classe chiediti quale di questi ruoli ha nel nodo:

| Ruolo | Quando | Azione tipica |
|---|---|---|
| **Value** | batte buona parte delle mani che chiamano | bet, più grande se il range che chiama è forte |
| **Protezione / equity denial** | è avanti ora, ma soffre molte carte (overcard, progetti) | bet, spesso piccola |
| **Semi-bluff** | ora è dietro, ma ha equity se chiamata (FD, OESD, combo draw) | bet, soprattutto i progetti forti |
| **Bluff puro** | nessun showdown value, fa foldare mani migliori | bet con le combo dai blocker giusti |
| **Bluff catcher** | batte solo i bluff dell'avversario | check / call |
| **Showdown value / pot control** | vince spesso allo showdown ma non prende value da peggio | check |
| **Protezione del range di check** | mani forti tenute nel check perché il check non sia "debole" | check (spesso misto) |
| **Giving up** | né equity né fold equity utile | check / fold |

Le mani forti ma "lente" (es. set su board secco) possono checkare una parte del tempo: non serve protezione e il check protegge il range.

## 3. Blocker e unblocker

- **Per bluffare**: preferisci combo che **bloccano le mani con cui l'avversario continua** (es. tenere l'A del seme del flush sul river) e **non bloccano quelle con cui folda** (unblocker dei suoi fold, es. non avere carte del progetto mancato).
- **Per fare value**: preferisci combo che **non bloccano** le mani con cui l'avversario paga.
- **Per chiamare** (bluff catch): preferisci combo che bloccano il suo value e non bloccano i suoi bluff.
- I blocker contano soprattutto al **river**, quando le range sono strette. Al flop pesano di più i **backdoor** e l'equity grezza.

## 4. Backdoor ed equity realization

- Al flop, tra due mani d'aria uguali, punta di più quella con **backdoor flush draw** (BDFD) o **backdoor straight draw**: ha più carte turn buone per continuare.
- BDFD con due carte del seme (BDFD_2CARD) vale più di quella con una (BDFD_1CARD) perché arriva al colore più spesso con mani migliori.
- Le mani con equity ma che la realizzano male (OOP, mani dominate) tendono a puntare o foldare più che a chiamare.

## 4bis. Realizzazione dell'equity (EQR) e pot share

L'equity dice quanto vincerebbe una mano se le carte uscissero tutte senza più puntate. Nessuna mano la incassa così: chi è OOP, chi ha una mano dominata o senza progetti ne perde una parte (folda prima dello showdown, paga senza farsi pagare); chi è IP o ha mani con potenziale di nuts ne prende di più (value dalle mani peggiori, fold equity). La realizzazione misura questa differenza.

- **Formule** (stesse nell'app, nello script e nel solver preflop):
  - **EQR = EV ÷ (equity × pot del nodo)**;
  - **pot share = EV ÷ pot = equity × EQR**.
  L'EV è nella convenzione di Pio: la quota del pot attuale che la mano si porta a casa, al netto di quello che deve ancora investire (le EV dei due range sommano circa al pot, meno il rake).
- **Lettura**: 100% = incassa esattamente la sua equity; sotto = la perde in parte; sopra = guadagna più della sua equity. Valori ben sopra il 100% sono normali per le mani forti con stack profondi (KK su K72 al 200%: vincerà anche i soldi che devono ancora entrare).
- **Su un gruppo di mani** (classe, cella, range) si fa il rapporto delle somme pesate per le combo che arrivano al nodo, non la media delle EQR delle combo. **Sotto il 5% di equity** l'EQR non vuol dire niente: non si usa.
- **Per azione**: EQR dell'azione = EV dell'azione ÷ (equity attuale × pot). Fold = 0%. Confrontare le EQR delle azioni di una mano dice quale linea le fa realizzare meglio la stessa equity.
- **Regola delle pot odds corretta**: davanti a una puntata C con pot P (puntata compresa), il call rende se **equity × EQR del call ≥ C ÷ (P + C)**, con l'EQR misurata nel pot dopo il call. L'equity da sola sopravvaluta i call OOP e con mani dominate, e sottovaluta quelli IP e con mani che fanno nuts nascosti.
- **Cosa alza la realizzazione**: posizione (IP), iniziativa e vantaggio di range, potenziale di nuts e progetti forti (suited, connessi), mani che non sono dominate, SPR basso per le mani forti.
- **Cosa la abbassa**: giocare OOP, mani dominate (A debole offsuit, Kx con kicker basso), mani "a metà" senza progetti, SPR alto con mani marginali, range molto capped contro range polarizzati.
- **Preflop**: la realizzazione spiega gran parte delle difese della BB e degli open del BTN. Il nostro solver preflop la calcola giocando il postflop, senza fattori fissi; la diagnostica stampa l'EQR per mano di ogni azione che vede il flop.
- **Nelle spiegazioni** dichiara sempre EQR e pot share del range (entrambi i giocatori), delle classi e delle azioni quando ci sono EV ed equity. I valori tipici (per posizione, tipo di pot, classe di mano) si prendono dalle soluzioni esatte, non a memoria: finché non li abbiamo misurati, scrivili come da verificare.

## 5. Indifferenza e strategie miste

- Una mano mista (es. 55% bet / 45% check) di solito ha EV quasi uguale tra le azioni: le due linee vanno bene. L'euristica pratica è scegliere una delle due in modo semplice (es. "bet le combo con BDFD, check le altre").
- Le euristiche "a bucket" dell'utente (20/40/60/80%) sono proprio questo: arrotondare le frequenze in pochi livelli facili da ricordare.

## 6. Turn e river: come cambia il vantaggio

- Carte che **migliorano il range del caller** (completano progetti, carte medie su cui il caller ha più doppie) → l'aggressore rallenta, size più piccole o check.
- Carte che **migliorano l'aggressore** (overcard alte, broadway su range PFR) → barrel più frequenti, anche overbet.
- Board che si **accoppia** → spesso size piccole: le mani forti sono poche per entrambi.
- **Delayed c-bet**: dopo un check IP al flop, il turn si punta di più se la carta è buona per il range che aveva checkato.

## 7. Come trasformare un nodo in euristiche

1. Parti dal totale: quanto si punta e con che size, e perché (sezione 1).
2. Raggruppa per classe e assegna il ruolo (sezione 2).
3. Guarda le eccezioni: quasi sempre si spiegano con blocker, backdoor o kicker (sezioni 3-4).
4. Arrotonda in bucket e scrivi la regola con il suo motivo.
5. Verifica la regola su almeno un altro board della stessa famiglia prima di generalizzarla.

## Fonti consultate online (secondarie, da verificare)

- Range advantage → frequenza, nut advantage → size: guida [VIP-Grinders](https://www.vip-grinders.com/poker-strategy/range-advantage/).
- Blocker e bluff catcher: articolo GTO Wizard ripreso da [PokerNews](https://www.pokernews.com/strategy/understanding-blockers-in-poker-46531.htm).
- Esempi recenti di bluff al river spiegati con i blocker: [PokerNews](https://www.pokernews.com/strategy/neves-hero-call-schneider-river-bluff-ggmillion-final-table-51972.htm).

## Da libri e corsi dell'utente

(vuoto: aggiungi qui una sezione per ogni fonte, con titolo e capitolo accanto a ogni regola)
