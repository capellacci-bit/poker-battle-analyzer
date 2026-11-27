# Euristiche dell'utente

Euristiche già scritte dall'utente nella tab "Range" di `app.py` (Mappa Strategica Dinamiche SRP). Sono **materiale dell'utente**: si confrontano con il solver, non si correggono di nascosto. Le percentuali "bucket" indicano la frequenza di bet arrotondata; "75/25" indica bet/check.

Copiate così come sono nel codice; la fonte originale (corso, libro o studio personale) è da chiedere all'utente.

## SRP IP PFR – BTN vs BB

### Flop – Cluster 1.2x POT

**Board:**
- Medium-low two tone (no straight): T9x, T8x, T7x, 98x, 97x, 96x
- Double broadway two tone (BBL): KQ7tt, AJ8tt, QT5tt, JT6tt, AJ5tt
- Ax double broadway rainbow: AQ8r, AK7r, AJ3r

**Mani:**
| Classe | Bet |
|---|---|
| Top set AA | 40% bucket |
| Top set non AA | 80% bucket |
| Middle e bottom set | pure bet |
| 2pair (90/10) | 80% bucket |
| TPGK / overpair (90/10) | 80% bucket |
| TPWK | 40% bucket |
| Middle pair | 20% bucket (unblocker offsuit, es. cuori/fiori su quadri/picche, o BDFD suited) |
| 22-55 con BDFD | 60% bucket |
| 22-55 senza BDFD | 20% bucket |
| Bottom pair + FD | 80% bucket |
| Bottom pair + BDFD | 40% bucket |
| Bottom pair senza progetti | 20% bucket |
| Draws (OESD e FD) | 60% bucket |
| Trash offsuit con BDFD | 60% bucket |
| Trash suited | 20% bucket |
| Trash offsuit senza BDFD | 20% bucket |

### Flop – Cluster 67% POT

**Board:** straight boards (T98, T97, T87, 987), low semi-rainbow (T63r, 852r, 864r), J-K high two tone (J96tt, K98tt, J75tt).

| Classe | Bet |
|---|---|
| 2pair+ / TPGK | 80% |
| TPWK / middle pair | 60% |
| Draws (OESD/FD) | 80% |
| Air | 30% |

### Flop – Cluster 30% POT

**Two tone:**
| Classe | Bet |
|---|---|
| 2pair+ (88/12) | 80% bucket |
| TPGK / overpair | 80% bucket |
| TPWK | 60% bucket |
| Middle pair | 40% bucket |
| Low pair / low pockets | 60% bucket |
| Draws | 80% bucket |
| No pair no draw | 60% bucket |
| Ace high kicker alto | 60% bucket |
| Ace high kicker medio | 40% bucket |
| Ace high kicker basso | 60% bucket |

**Rainbow:**
| Classe | Bet |
|---|---|
| 2pair+ (88/12) | pure bet |
| TPGK / overpair | pure bet |
| TPWK | 80% bucket |
| Middle pair | 80% bucket |
| Low pair / low pockets | 60% bucket |
| Draws | 80% bucket |
| No over trash | 60% bucket |
| No over con BDFD | 80% bucket |
| One over trash | 80% bucket |
| One over con BDFD | 80% bucket |

### Turn – c-bet (dopo c-bet flop)

- **1.9x POT** – board double broadway, turn blank offsuit (flop double broadway o il turn lo rende tale). Il K potrebbe essere un'eccezione.
- **1.2x POT** – tutto il resto; runout blankish (Q72 9).
- **67% POT** – flop paired (quasi tutti i turn), turn che accoppia, terza carta a colore, runout che completano la scala.

Mani (uguali per 1.2x e 67%):
| Classe | Bet/Check |
|---|---|
| 2pair+ | 75/25 |
| TPGK | 75/25 |
| Draws (OESD+FD) | 50/50 |
| One overcard | 50/50 |
| TPWK | 25/75 |
| Air | 25/75 |

### Turn – delayed c-bet (check flop)

- **1.2x POT** – runout double broadway, flop polarizzanti (QT5tt + blank, Q74tt + broadway), board basso two tone che diventa polarizzante al turn.
- **67% POT** – tutto il resto, runout blankish, terza carta a colore (se non paired).
- **30% POT** – turn che accoppia o flop paired, quarta carta di scala, triple broadway.

67%:
| Classe | Bet/Check |
|---|---|
| 2pair+ | 75/25 |
| TPGK | 75/25 |
| TPWK | 35/65 |
| Draws (OESD+FD) | 40/60 |
| Air | 25/75 |
| Ax kicker debole | 50/50 |
| Ax kicker alto | pure check |
| Middle pair | 25/75 |

30%:
| Classe | Bet/Check |
|---|---|
| 2pair+ | 68/32 (75/25 – 60/40) |
| TPGK | 70/30 (75/25 – 80/20) |
| TPWK | 50/50 |
| Draws | 50/50 |
| Air | 40/60 |
| Middle pair | 40/60 |

## Altri spot

CO vs BB, HJ vs BB, LJ vs BB: pulsanti presenti nell'app ma ancora senza contenuto. Da riempire con gli export dell'utente.
