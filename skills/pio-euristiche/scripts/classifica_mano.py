#!/usr/bin/env python3
"""Classifica una mano (combo) su un board: categoria, progetti, blocker.

Le categorie usano gli stessi nomi di HAND_RANKING in app.py (TOP_PAIR,
2ND_PAIR, FLUSH_DRAW, BDFD_2CARD, ...), così i risultati si confrontano
direttamente con gli aggregate report di Pio caricati nell'app.

Uso:
    python classifica_mano.py --board Ks7d2c --hand AhKd
    python classifica_mano.py --board "Ks 7d 2c 9h" --hand AhKd QsJs 7c7h
    python classifica_mano.py --board Ks7d2c --hand AhKd --json
"""
import argparse
import itertools
import json
import re
import sys

RANKS = "23456789TJQKA"
RV = {r: i + 2 for i, r in enumerate(RANKS)}  # 2..14
CARD_RE = re.compile(r"([2-9TJQKA])([shdc])", re.I)


def parse_cards(text):
    cards = [(m.group(1).upper(), m.group(2).lower()) for m in CARD_RE.finditer(str(text))]
    if len(set(cards)) != len(cards):
        raise ValueError(f"carte duplicate in {text!r}")
    return cards


def _straight_high(values):
    """Carta alta della scala migliore in un insieme di valori, o 0."""
    vs = set(values)
    if 14 in vs:
        vs.add(1)
    for top in range(14, 4, -1):
        if all(v in vs for v in range(top - 4, top + 1)):
            return top
    return 0


def _straight_uses_hole(hole_vals, board_vals):
    """La mano ha una scala che il board da solo non ha (o più alta)."""
    hero = _straight_high(hole_vals + board_vals)
    return hero > 0 and hero > _straight_high(board_vals)


def _flush_suit(cards):
    for s in "shdc":
        if sum(1 for c in cards if c[1] == s) >= 5:
            return s
    return None


def made_hand(hole, board):
    """Categoria della mano fatta, relativa al board (nomi come in app.py)."""
    allc = hole + board
    hv = [RV[c[0]] for c in hole]
    bv = [RV[c[0]] for c in board]
    board_ranks_desc = sorted(set(bv), reverse=True)
    cnt = {v: (hv + bv).count(v) for v in set(hv + bv)}

    # Straight flush
    fs = _flush_suit(allc)
    if fs:
        suited_vals = [RV[c[0]] for c in allc if c[1] == fs]
        board_suited = [RV[c[0]] for c in board if c[1] == fs]
        if _straight_high(suited_vals) and _straight_high(suited_vals) > _straight_high(board_suited):
            if any(c[1] == fs for c in hole):
                return "STRAIGHT_FLUSH"
    # Quads con almeno una carta propria
    for v, n in cnt.items():
        if n == 4 and v in hv:
            return "QUADS"
    # Full house con almeno una carta propria che conta
    trips = sorted([v for v, n in cnt.items() if n >= 3], reverse=True)
    pairs = sorted([v for v, n in cnt.items() if n >= 2], reverse=True)
    if trips:
        t = trips[0]
        rest = [p for p in pairs if p != t]
        if rest and (t in hv or rest[0] in hv):
            return "TOP_FULLHOUSE" if t == board_ranks_desc[0] and t in hv else "FULLHOUSE"
    # Flush
    if fs and any(c[1] == fs for c in hole):
        return "FLUSH"
    # Straight
    if _straight_uses_hole(hv, bv):
        return "STRAIGHT"
    # Set / trips
    if hv[0] == hv[1] and hv[0] in bv:
        return "SET"
    for v in hv:
        if v in bv and cnt[v] >= 3:
            return "TRIPS"
    # Due coppie con entrambe le carte
    if hv[0] != hv[1] and hv[0] in bv and hv[1] in bv:
        return "TWO_PAIR"
    # Coppia servita
    if hv[0] == hv[1]:
        p = hv[0]
        if p > board_ranks_desc[0]:
            return "OVERPAIR"
        if len(board_ranks_desc) > 1 and p > board_ranks_desc[1]:
            return "POCKET"  # tra la prima e la seconda carta del board
        if p < board_ranks_desc[-1]:
            return "UNDERPAIR"
        return "LOW_PAIR"
    # Una carta che accoppia il board
    for v in sorted(hv, reverse=True):
        if v in bv:
            idx = board_ranks_desc.index(v)
            return ["TOP_PAIR", "2ND_PAIR", "3RD_PAIR"][idx] if idx < 3 else "LOW_PAIR"
    # Nessuna coppia
    hi = max(hv)
    if hi == 14:
        return "ACE_HIGH"
    if hi == 13:
        return "KING_HIGH"
    return "NOTHING"


def kicker_info(hole, board, category):
    """Per TOP_PAIR: GK (good kicker) o WK (weak kicker)."""
    if category != "TOP_PAIR":
        return None
    hv = [RV[c[0]] for c in hole]
    bv = set(RV[c[0]] for c in board)
    top = max(bv)
    kick = [v for v in hv if v != top]
    if not kick:
        return None
    available = sorted([v for v in range(2, 15) if v not in bv], reverse=True)
    pos = available.index(kick[0]) if kick[0] in available else 99
    return "GK" if pos < 2 else "WK"


def draws(hole, board):
    """Progetti: flush draw, straight draw, backdoor. Vuoto al river."""
    out = []
    if len(board) >= 5:
        return out
    allc = hole + board
    hv = [RV[c[0]] for c in hole]
    bv = [RV[c[0]] for c in board]
    # Flush draw / backdoor
    fd = False
    for s in "shdc":
        n_all = sum(1 for c in allc if c[1] == s)
        n_hole = sum(1 for c in hole if c[1] == s)
        if n_hole == 0 or _flush_suit(allc):
            continue
        if n_all == 4:
            fd = True
            # nut flush draw: teniamo la carta più alta del seme che non è sul board
            top_free = next(v for v in range(14, 1, -1) if (RANKS[v - 2], s) not in board)
            nut = (RANKS[top_free - 2], s) in hole
            out.append("NUT_FLUSH_DRAW" if nut else "FLUSH_DRAW")
        elif n_all == 3 and len(board) == 3:
            out.append("BDFD_2CARD" if n_hole == 2 else "BDFD_1CARD")
    # Straight draw: quanti valori completano una scala nuova
    if not _straight_uses_hole(hv, bv):
        outs = 0
        for v in range(2, 15):
            if v in hv + bv:
                continue
            if _straight_high(hv + bv + [v]) > _straight_high(bv + [v]):
                outs += 1
        if outs >= 2:
            out.append("8OUT_STRAIGHT_DRAW")
        elif outs == 1:
            out.append("4OUT_STRAIGHT_DRAW")
        elif len(board) == 3:
            # backdoor straight draw: servono due carte
            for a, b in itertools.combinations(range(2, 15), 2):
                if _straight_high(hv + bv + [a, b]) > _straight_high(bv + [a, b]):
                    out.append("BDSD")
                    break
    if fd and any(d.endswith("STRAIGHT_DRAW") for d in out):
        out.insert(0, "COMBO_DRAW")
    return out


def blockers(hole, board):
    """Carte rilevanti che la mano tiene (blocker) per le euristiche di bluff."""
    res = []
    bv = [RV[c[0]] for c in board]
    top = max(bv)
    hv = [RV[c[0]] for c in hole]
    # Blocca la top pair avversaria
    if top in hv:
        res.append("blocca_top_pair")
    # Seme dominante sul board (2+ carte): tiene il nut flush card?
    for s in "shdc":
        n_board = sum(1 for c in board if c[1] == s)
        if n_board >= 2:
            missing = [v for v in range(14, 1, -1) if (RANKS[v - 2], s) not in board]
            hole_s = [RV[c[0]] for c in hole if c[1] == s]
            if hole_s and missing and missing[0] in hole_s:
                res.append(f"blocca_nut_flush_{s}")
            elif hole_s:
                res.append(f"carta_seme_{s}")
            else:
                res.append(f"unblocker_seme_{s}")
    # Overcard al board
    overs = sum(1 for v in hv if v > top)
    if overs:
        res.append(f"overcard_{overs}")
    return res


def classify(hand, board):
    hole = parse_cards(hand)
    bd = parse_cards(board)
    if len(hole) != 2 or not 3 <= len(bd) <= 5:
        raise ValueError(f"mano {hand!r} o board {board!r} non validi")
    if set(hole) & set(bd):
        raise ValueError(f"la mano {hand!r} usa carte del board")
    cat = made_hand(hole, bd)
    return {
        "mano": "".join(r + s for r, s in hole),
        "board": "".join(r + s for r, s in bd),
        "categoria": cat,
        "kicker": kicker_info(hole, bd, cat),
        "progetti": draws(hole, bd),
        "blocker": blockers(hole, bd),
    }


def board_texture(board):
    """Texture del board, coerente con get_board_logic di app.py."""
    bd = parse_cards(board)
    flop = bd[:3]
    suits = [c[1] for c in flop]
    vals = sorted([RV[c[0]] for c in flop], reverse=True)
    tags = []
    ns = len(set(suits))
    tags.append({1: "Monotone", 2: "2-Tone", 3: "Rainbow"}[ns])
    if len(set(vals)) == 1:
        tags.append("Tripsed")
    elif len(set(vals)) == 2:
        tags.append("Paired")
    low = sorted([1 if v == 14 else v for v in vals])
    if len(set(vals)) == 3 and (vals[0] - vals[2] <= 4 or low[2] - low[0] <= 4):
        tags.append("Straight Possible")

    if len(bd) > 3:
        full_suits = [c[1] for c in bd]
        if max(full_suits.count(x) for x in "shdc") >= 3:
            tags.append("Flush Possible")

    def cat(v):
        return "A" if v == 14 else "B" if v >= 10 else "M" if v >= 7 else "L"
    struttura = "-".join(cat(v) for v in vals)  # come get_struct_battle in app.py
    return {"board": "".join(r + s for r, s in bd), "texture": tags, "struttura": struttura}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--board", required=True)
    ap.add_argument("--hand", nargs="+", required=True)
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    tex = board_texture(a.board)
    rows = []
    for h in a.hand:
        try:
            rows.append(classify(h, a.board))
        except ValueError as e:
            print(f"ERRORE: {e}", file=sys.stderr)
    if a.json:
        print(json.dumps({"board": tex, "mani": rows}, indent=2, ensure_ascii=False))
        return
    print(f"Board {tex['board']} | {', '.join(tex['texture'])} | struttura {tex['struttura']}")
    for r in rows:
        k = f" ({r['kicker']})" if r["kicker"] else ""
        print(f"{r['mano']:6} {(r['categoria'] + k):18} progetti={','.join(r['progetti']) or '-'} "
              f"blocker={','.join(r['blocker']) or '-'}")


if __name__ == "__main__":
    main()
