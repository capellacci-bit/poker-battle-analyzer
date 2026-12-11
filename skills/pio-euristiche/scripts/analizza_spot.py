#!/usr/bin/env python3
"""Analizza la strategia mano per mano di un nodo di PioSolver.

Legge un export con una riga per combo e produce il materiale da cui
la skill ricava le euristiche:
  1. strategia media per classe di mano (TOP_PAIR GK, FLUSH_DRAW, ...);
  2. mani miste (nessuna azione sopra la soglia);
  3. eccezioni: combo che nella stessa classe giocano diversamente,
     con le caratteristiche che le distinguono (blocker, backdoor, ...).

Formati accettati (da verificare sugli export reali, vedi
references/formati-pio.md):
  A) CSV/TSV con una colonna di combo (AhKd) e una colonna per azione
     con la frequenza (0-1 o 0-100). Colonne opzionali: peso/weight,
     EV <azione>, equity.
  B) Un file di range per azione, nel formato di Pio "AhKd:0.5,AcKd:1,..."
     passato con --azione "Bet 33=file.txt" (una volta per azione).

Uso:
    python analizza_spot.py --board Ks7d2d --csv strategia.csv
    python analizza_spot.py --board Ks7d2d --azione "Bet 33=b33.txt" --azione "Check=chk.txt"
    python analizza_spot.py ... --json > analisi.json
    python analizza_spot.py --board Ks7d2d --csv strategia.csv --pot 5.5

Realizzazione dell'equity (serve --pot, il pot del nodo in bb, e nel CSV
EV ed equity per combo):
  EQR = EV ÷ (equity × pot); pot share = EV ÷ pot = equity × EQR.
  EV è nella convenzione di Pio: quota del pot attuale che la mano si porta
  a casa, al netto di quanto deve ancora investire (le EV dei due range
  sommano circa al pot). Su un gruppo: somme pesate (rapporto delle somme).
  Sotto il 5% di equity l'EQR non si calcola. EQR per azione = EV
  dell'azione ÷ (equity × pot); fold = 0.
"""
import argparse
import csv
import io
import json
import os
import re
import sys
from collections import defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from classifica_mano import RV, board_texture, classify  # noqa: E402

COMBO_RE = re.compile(r"^\s*([2-9TJQKA][shdc][2-9TJQKA][shdc])\s*$", re.I)
SOGLIA_MISTA = 75.0      # % sotto cui una mano è "mista"
SOGLIA_ECCEZIONE = 30.0  # punti % di scarto dalla media della classe

ORDINE_CLASSI = [
    "STRAIGHT_FLUSH", "QUADS", "TOP_FULLHOUSE", "FULLHOUSE", "FLUSH", "STRAIGHT", "SET",
    "TRIPS", "TWO_PAIR", "OVERPAIR", "TOP_PAIR GK", "TOP_PAIR WK", "TOP_PAIR", "POCKET",
    "2ND_PAIR", "3RD_PAIR", "LOW_PAIR", "UNDERPAIR", "COMBO_DRAW", "NUT_FLUSH_DRAW", "FLUSH_DRAW",
    "8OUT_STRAIGHT_DRAW", "4OUT_STRAIGHT_DRAW", "ACE_HIGH", "KING_HIGH", "NOTHING",
]
MAX_ELENCO = 15  # mani mostrate per elenco nel markdown (il JSON le ha tutte)


def norm_combo(c):
    c = c.strip()
    return c[0].upper() + c[1].lower() + c[2].upper() + c[3].lower()


def to_float(x):
    try:
        return float(str(x).replace(",", ".").replace("%", "").strip())
    except ValueError:
        return None


def leggi_csv(path):
    raw = open(path, encoding="utf-8-sig").read()
    # salta eventuali righe di intestazione di Pio prima della tabella
    lines = raw.splitlines()
    try:
        dialect = csv.Sniffer().sniff("\n".join(lines[:20]), delimiters=",;\t")
    except csv.Error:
        dialect = csv.excel
    rows = list(csv.reader(io.StringIO(raw), dialect))
    start = next((i for i, r in enumerate(rows) if any(COMBO_RE.match(c) for c in r)), None)
    if start is None or start == 0:
        raise SystemExit("Non trovo righe con combo (es. AhKd) e un'intestazione sopra.")
    header = [h.strip() for h in rows[start - 1]]
    data = [r for r in rows[start:] if r and any(COMBO_RE.match(c) for c in r)]
    hand_col = next(i for i, c in enumerate(data[0]) if COMBO_RE.match(c))
    weight_col = next((i for i, h in enumerate(header)
                       if i != hand_col and re.fullmatch(r"\s*(weight|peso|combos?|n\.? ?combo)\s*", h, re.I)), None)
    ev_cols = {i: h for i, h in enumerate(header) if re.search(r"\bev\b", h, re.I)}
    eq_col = next((i for i, h in enumerate(header)
                   if i != hand_col and re.search(r"equity|\beq\b", h, re.I)), None)
    skip = {hand_col, weight_col, eq_col, *ev_cols}
    act_cols = {i: h for i, h in enumerate(header)
                if i not in skip and h and all(to_float(r[i]) is not None for r in data[:50] if i < len(r))}
    if not act_cols:
        raise SystemExit("Non trovo colonne numeriche di azione (frequenze).")
    combos = {}
    for r in data:
        c = norm_combo(r[hand_col])
        freqs = {h: to_float(r[i]) or 0.0 for i, h in act_cols.items()}
        evs = {}
        for i, h in ev_cols.items():
            v = to_float(r[i])
            if v is not None:
                evs[h] = v
        combos[c] = {
            "freq": freqs,
            "ev": evs,
            "peso": to_float(r[weight_col]) if weight_col is not None else 1.0,
            "equity": to_float(r[eq_col]) if eq_col is not None else None,
        }
    return combos


def leggi_range_azioni(specs):
    """--azione 'Nome=file' con range nel formato Pio 'AhKd:0.5,AcKd,...'"""
    combos = defaultdict(lambda: {"freq": {}, "ev": {}, "peso": 1.0, "equity": None})
    nomi = []
    for spec in specs:
        nome, _, path = spec.partition("=")
        nomi.append(nome)
        testo = open(path, encoding="utf-8-sig").read()
        for tok in re.split(r"[,\s]+", testo):
            if not tok:
                continue
            c, _, w = tok.partition(":")
            if not COMBO_RE.match(c):
                raise SystemExit(f"{path}: '{tok}' non è una combo (servono combo singole, es. AhKd:0.5)")
            combos[norm_combo(c)]["freq"][nome] = float(w) if w else 1.0
    for d in combos.values():
        for n in nomi:
            d["freq"].setdefault(n, 0.0)
        # il peso della combo nel range è la somma delle frequenze di tutte le azioni
        tot = sum(d["freq"].values())
        d["peso"] = tot
        if tot > 0:
            d["freq"] = {k: v / tot for k, v in d["freq"].items()}
    return dict(combos)


def normalizza_percentuali(combos):
    massimo = max((v for d in combos.values() for v in d["freq"].values()), default=0)
    fattore = 100.0 if massimo <= 1.0001 else 1.0
    for d in combos.values():
        d["freq"] = {k: v * fattore for k, v in d["freq"].items()}
        s = sum(d["freq"].values())
        if s > 0 and abs(s - 100) > 1:  # riporta a 100 se l'export non somma a 100
            d["freq"] = {k: v * 100 / s for k, v in d["freq"].items()}


SENZA_COPPIA = {"ACE_HIGH", "KING_HIGH", "NOTHING"}
PRIORITA_PROGETTI = ["COMBO_DRAW", "NUT_FLUSH_DRAW", "FLUSH_DRAW", "8OUT_STRAIGHT_DRAW", "4OUT_STRAIGHT_DRAW"]


EQ_MIN = 0.05  # sotto questa equity l'EQR non vuol dire niente


def ev_mano(r, azioni):
    """EV della combo: colonna EV totale se c'è, altrimenti media delle EV per azione pesata sulle frequenze."""
    if r.get("ev_tot") is not None:
        return r["ev_tot"]
    evs = r["ev_az"]
    if azioni and all(a in evs for a in azioni if r["freq"].get(a, 0) > 0):
        return sum(r["freq"][a] / 100 * evs[a] for a in azioni if r["freq"].get(a, 0) > 0)
    return None


def realizzazione(rs, azioni, pot, peso_az=None):
    """EQR e pot share di un gruppo di combo; peso_az = azione: pesa anche per la frequenza dell'azione."""
    v = e = w = 0.0
    for r in rs:
        ev = ev_mano(r, azioni) if peso_az is None else r["ev_az"].get(peso_az, 0.0 if peso_az.lower().startswith("fold") else None)
        if ev is None or r["equity"] is None:
            continue
        k = (r["peso"] or 1) * (1 if peso_az is None else r["freq"].get(peso_az, 0) / 100)
        if k <= 0:
            continue
        v += k * ev; e += k * r["equity"]; w += k
    if not w or not pot:
        return None, None
    eq = e / w
    return (round(v / w / (eq * pot), 3) if eq >= EQ_MIN else None), round(v / w / pot, 3)


def classe(info):
    """Mano fatta se c'è almeno una coppia, altrimenti il progetto migliore."""
    if info["categoria"] in SENZA_COPPIA:
        for d in PRIORITA_PROGETTI:
            if d in info["progetti"]:
                return d
    return f"{info['categoria']} {info['kicker']}" if info["kicker"] else info["categoria"]


def analizza(combos, board, pot=None):
    normalizza_percentuali(combos)
    azioni = list(next(iter(combos.values()))["freq"].keys())
    # EV: colonna "EV" = EV della combo; "EV <azione>" = EV di quell'azione. Equity in 0-1.
    eqs = [d["equity"] for d in combos.values() if d["equity"] is not None]
    eq_f = 0.01 if eqs and max(eqs) > 1.0001 else 1.0
    for d in combos.values():
        if d["equity"] is not None:
            d["equity"] *= eq_f
        d["ev_tot"] = None; d["ev_az"] = {}
        for k, v in d["ev"].items():
            nome = re.sub(r"^\s*ev\b\s*", "", k, flags=re.I).strip()
            if not nome or nome.lower() in ("totale", "total", "tot"):
                d["ev_tot"] = v
            else:
                m = next((a for a in azioni if a.lower() == nome.lower()), None)
                d["ev_az"][m or nome] = v
    righe = []
    for c, d in combos.items():
        if d["peso"] is not None and d["peso"] <= 0:
            continue
        try:
            info = classify(c, board)
        except ValueError:
            continue  # combo che usa carte del board
        righe.append({**info, "classe": classe(info), **d})

    def media(rs, a):
        w = sum(r["peso"] or 1 for r in rs)
        return sum((r["peso"] or 1) * r["freq"][a] for r in rs) / w if w else 0

    tot = {a: round(media(righe, a), 1) for a in azioni}
    per_classe = defaultdict(list)
    for r in righe:
        per_classe[r["classe"]].append(r)

    tab_classi = []
    for cl in sorted(per_classe, key=lambda x: ORDINE_CLASSI.index(x) if x in ORDINE_CLASSI else 99):
        rs = per_classe[cl]
        f = {a: round(media(rs, a), 1) for a in azioni}
        ev = defaultdict(list)
        for r in rs:
            for k, v in r["ev"].items():
                ev[k].append(v)
        q, sh = realizzazione(rs, azioni, pot)
        tab_classi.append({
            "classe": cl, "combo": len(rs), "peso": round(sum(r["peso"] or 1 for r in rs), 2),
            "freq": f, "ev_medio": {k: round(sum(v) / len(v), 3) for k, v in ev.items()},
            "eqr": q, "pot_share": sh,
            # EQR se tutta la classe prendesse quell'azione (EV dell'azione, pesi = combo)
            "eqr_per_azione": {a: q2 for a in azioni
                               for q2 in [realizzazione([{**r, "ev_tot": r["ev_az"].get(a, 0.0 if a.lower().startswith("fold") else None)} for r in rs], [], pot)[0]]
                               if q2 is not None},
        })

    # più vicine al 50/50 per prime
    miste = sorted([r for r in righe if max(r["freq"].values()) < SOGLIA_MISTA],
                   key=lambda r: max(r["freq"].values()))

    eccezioni = []
    for cl, rs in per_classe.items():
        if len(rs) < 3:
            continue
        f_cl = {a: media(rs, a) for a in azioni}
        dom = max(f_cl, key=f_cl.get)
        diverse = [r for r in rs if abs(r["freq"][dom] - f_cl[dom]) >= SOGLIA_ECCEZIONE]
        if not diverse:
            continue
        # caratteristiche più frequenti nelle eccezioni che nel resto della classe
        resto = [r for r in rs if r not in diverse]

        def feats(r):
            return set(r["progetti"]) | set(r["blocker"])
        conta = defaultdict(lambda: [0, 0])
        for r in diverse:
            for x in feats(r):
                conta[x][0] += 1
        for r in resto:
            for x in feats(r):
                conta[x][1] += 1
        segnali = []
        for x, (a, b) in conta.items():
            pa = a / len(diverse)
            pb = b / len(resto) if resto else 0
            if pa - pb >= 0.5:
                segnali.append(f"{x} ({pa:.0%} delle eccezioni vs {pb:.0%} del resto)")
            elif pb - pa >= 0.5:
                segnali.append(f"senza {x} ({1 - pa:.0%} delle eccezioni vs {1 - pb:.0%} del resto)")
        eccezioni.append({
            "classe": cl, "azione_dominante": dom, "freq_media": round(f_cl[dom], 1),
            "mani": [{"mano": r["mano"], "freq": round(r["freq"][dom], 1),
                      "progetti": r["progetti"], "blocker": r["blocker"]} for r in diverse],
            "segnali": segnali,
        })

    rq, rsh = realizzazione(righe, azioni, pot)
    return {
        "board": board_texture(board),
        "azioni": azioni,
        "pot": pot,
        "realizzazione_range": {"eqr": rq, "pot_share": rsh,
                                # range che prende davvero ogni azione (pesi = combo × frequenza)
                                "per_azione": {a: realizzazione(righe, azioni, pot, a)[0] for a in azioni}},
        "strategia_totale": tot,
        "combo_analizzate": len(righe),
        "classi": tab_classi,
        "mani_miste": [{"mano": r["mano"], "classe": r["classe"],
                        "freq": {a: round(v, 1) for a, v in r["freq"].items()},
                        "progetti": r["progetti"], "blocker": r["blocker"]} for r in miste],
        "eccezioni": eccezioni,
    }


def stampa_markdown(res):
    b = res["board"]
    az = res["azioni"]
    out = [f"# Analisi nodo – board {b['board']}",
           f"Texture: {', '.join(b['texture'])} · struttura {b['struttura']} · "
           f"{res['combo_analizzate']} combo", "",
           "## Strategia totale", "| " + " | ".join(az) + " |", "|" + "---|" * len(az),
           "| " + " | ".join(f"{res['strategia_totale'][a]}%" for a in az) + " |", "",
           ]
    pc = lambda x: "–" if x is None else f"{x * 100:.0f}%"
    rr = res.get("realizzazione_range") or {}
    con_eqr = res.get("pot") and rr.get("pot_share") is not None
    if con_eqr:
        out += ["## Realizzazione dell'equity",
                f"Range: EQR {pc(rr['eqr'])} · pot share {pc(rr['pot_share'])} (pot {res['pot']} bb). "
                "Per azione (combo che la prendono): " + " · ".join(f"{a} {pc(v)}" for a, v in rr["per_azione"].items()), ""]
    elif res.get("pot"):
        out += ["## Realizzazione dell'equity", "Servono EV ed equity per combo nel file: qui mancano.", ""]
    out += ["## Per classe di mano", "| Classe | Combo | " + " | ".join(az) + " | EV medio |" + (" EQR | Pot share | EQR per azione |" if con_eqr else ""),
            "|---|---|" + "---|" * len(az) + "---|" + ("---|---|---|" if con_eqr else "")]
    for c in res["classi"]:
        ev = ", ".join(f"{k} {v}" for k, v in c["ev_medio"].items()) or "-"
        riga = f"| {c['classe']} | {c['combo']} | " + " | ".join(f"{c['freq'][a]}%" for a in az) + f" | {ev} |"
        if con_eqr:
            riga += f" {pc(c['eqr'])} | {pc(c['pot_share'])} | " + (", ".join(f"{a} {pc(v)}" for a, v in c["eqr_per_azione"].items()) or "–") + " |"
        out.append(riga)
    out += ["", f"## Mani miste (nessuna azione sopra {SOGLIA_MISTA:.0f}%): {len(res['mani_miste'])} combo"]
    if not res["mani_miste"]:
        out.append("Nessuna.")
    per_cl = defaultdict(int)
    for m in res["mani_miste"]:
        per_cl[m["classe"]] += 1
    if per_cl:
        out.append("Per classe: " + ", ".join(f"{k} {v}" for k, v in sorted(per_cl.items(), key=lambda x: -x[1])))
        out.append(f"Le {min(MAX_ELENCO, len(res['mani_miste']))} più vicine al 50/50:")
    for m in res["mani_miste"][:MAX_ELENCO]:
        f = ", ".join(f"{a} {v}%" for a, v in m["freq"].items())
        out.append(f"- **{m['mano']}** ({m['classe']}): {f} · progetti {','.join(m['progetti']) or '-'} · "
                   f"blocker {','.join(m['blocker']) or '-'}")
    out += ["", "## Eccezioni dentro la stessa classe"]
    if not res["eccezioni"]:
        out.append("Nessuna.")
    for e in res["eccezioni"]:
        out.append(f"### {e['classe']} – media {e['azione_dominante']} {e['freq_media']}% "
                   f"({len(e['mani'])} combo fuori media)")
        for m in e["mani"][:MAX_ELENCO]:
            out.append(f"- {m['mano']}: {e['azione_dominante']} {m['freq']}% · progetti "
                       f"{','.join(m['progetti']) or '-'} · blocker {','.join(m['blocker']) or '-'}")
        if e["segnali"]:
            out.append("Cosa le distingue: " + "; ".join(e["segnali"]))
    return "\n".join(out)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--board", required=True)
    ap.add_argument("--csv")
    ap.add_argument("--azione", action="append", default=[])
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--pot", type=float, help="pot del nodo in bb: attiva realizzazione (EQR) e pot share")
    a = ap.parse_args()
    if a.csv:
        combos = leggi_csv(a.csv)
    elif a.azione:
        combos = leggi_range_azioni(a.azione)
    else:
        ap.error("serve --csv oppure almeno un --azione")
    res = analizza(combos, a.board, a.pot)
    print(json.dumps(res, indent=2, ensure_ascii=False) if a.json else stampa_markdown(res))


if __name__ == "__main__":
    main()
