import streamlit as st
import pandas as pd
import plotly.graph_objects as go

# 1. Controllo password immediato
if "authenticated" not in st.session_state:
    st.session_state["authenticated"] = False

if not st.session_state["authenticated"]:
    st.title("🔐 Accesso Demo")
    pwd = st.text_input("Inserisci Password:", type="password")
    if st.button("Entra"):
        if pwd == "poker2026":
            st.session_state["authenticated"] = True
            st.rerun()
        else:
            st.error("Sbagliata")
    st.stop() # L'app si ferma qui se non sei loggato

# 2. Solo dopo il login carichi il resto
st.write("Benvenuto nella demo!")
# ... resto del tuo codice (Tab, ecc.)

# --- DOPO QUESTA RIGA INCOLLA IL RESTO DEL TUO CODICE ---
import pandas as pd
import plotly.graph_objects as go
# ... resto del codice ...
# --- FINE BLOCCO PASSWORD ---
import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import os, re

# --- 1. CONFIGURAZIONE & CSS ---
st.set_page_config(page_title="Pio Pro Analyzer v71", layout="wide")

st.markdown("""
    <style>
    div[data-baseweb="popover"], div[data-baseweb="listbox"] { max-height: 850px !important; }
    .stMultiSelect div[data-baseweb="select"] { max-height: 600px !important; overflow-y: auto !important; }
    .stMetric { background-color: #1e1e1e; padding: 10px; border-radius: 5px; }
    .board-list-box {
        background-color: #1a1a1a;
        padding: 15px;
        border-radius: 8px;
        border: 1px solid #444;
        max-height: 150px;
        overflow-y: auto;
        font-family: monospace;
        margin-bottom: 20px;
    }
    .board-tag {
        display: inline-block;
        background: #333;
        padding: 2px 8px;
        border-radius: 4px;
        margin: 3px;
        border: 1px solid #555;
    }
    </style>
    """, unsafe_allow_html=True)

if "active_tex" not in st.session_state:
    st.session_state.active_tex = ["Rainbow", "2-Tone", "Monotone", "Paired", "Tripsed", "Straight Possible"]
if "tx_toggle" not in st.session_state:
    st.session_state.tx_toggle = True
if "reset_counter" not in st.session_state:
    st.session_state.reset_counter = 0

# Costanti Professionali
COLOR_CHECK = '#155724' 
BETS_COLORS = ['#450a0a', '#991b1b', '#dc2626', '#ea580c', '#f97316', '#facc15', '#fef08a']
RANKS_ORDER = "23456789TJQKA" 
REQUIRED_TEXTURES = ["Rainbow", "2-Tone", "Monotone", "Paired", "Tripsed", "Straight Possible"]

HAND_RANKING = {
    'OVERALL': 1000,
    'STRAIGHT_FLUSH': 110, 'QUADS': 100, 'TOP_FULLHOUSE': 96, 'FULLHOUSE': 95,
    'FLUSH': 90, 'STRAIGHT': 85, 'SET': 80, 'TRIPS': 75, 
    'TWO_PAIR': 70, 'TWO-PAIR': 70,
    'OVERPAIR': 65, 'TOP_PAIR': 60, 'TOP-PAIR': 60,
    'POCKET': 55, 
    '2ND_PAIR': 50, '2ND-PAIR': 50,
    '3RD_PAIR': 45, '3RD-PAIR': 45,
    'LOW_PAIR': 40, 'LOW-PAIR': 40,
    'UNDERPAIR': 35,
    'ACE_HIGH': 30, 'KING_HIGH': 25,
    'COMBO_DRAW': 20, 'FLUSH_DRAW': 18, 
    '8OUT_STRAIGHT_DRAW': 16, '4OUT_STRAIGHT_DRAW': 14,
    'BDFD_2CARD': 12, 'BDFD_1CARD': 10,
    'NOTHING': 5, 'NO_DRAW': 4, 'AIR': 2
}

# --- 2. FUNZIONI LOGICA ---
def get_board_logic(flop_str):
    cards = re.findall(r'([2-9TJQKA])([shdc])', str(flop_str))
    if not cards: return "N/A", []
    ranks, suits = [c[0] for c in cards], [c[1] for c in cards]
    r_vals = sorted([RANKS_ORDER.find(r) for r in ranks])
    txts = []
    if len(set(suits)) == 1: txts.append("Monotone")
    elif len(set(suits)) == 2: txts.append("2-Tone")
    else: txts.append("Rainbow")
    rc = {r: ranks.count(r) for r in set(ranks)}
    if 3 in rc.values(): txts.append("Tripsed")
    elif 2 in rc.values(): txts.append("Paired")
    if len(r_vals) == 3:
        if (r_vals[2] - r_vals[0]) <= 4: txts.append("Straight Possible")
        if 'A' in ranks:
            low_s = sorted([(-1 if r == 'A' else RANKS_ORDER.find(r)) for r in ranks])
            if (low_s[2] - low_s[0]) <= 4: 
                if "Straight Possible" not in txts: txts.append("Straight Possible")
    return sorted(cards, key=lambda x: RANKS_ORDER.find(x[0]), reverse=True)[0][0], txts

def analyze_turn_texture(row, f_col, t_col):
    flop, turn = str(row[f_col]), str(row[t_col])
    f_cards = re.findall(r'([2-9TJQKA])([shdc])', flop)
    t_res = re.findall(r'([2-9TJQKA])([shdc])', turn)
    if not t_res: return []
    t_rank, t_suit = t_res[0][0], t_res[0][1]
    f_ranks, f_suits = [c[0] for c in f_cards], [c[1] for c in f_cards]
    tags = []
    if t_rank in "TJQKA": tags.append("Broadway")
    if t_rank in f_ranks: tags.append("Paired")
    if f_suits.count(t_suit) >= 2: tags.append("Draw Completed")
    all_ranks = sorted(list(set([RANKS_ORDER.find(r) for r in f_ranks + [t_rank]])))
    for i in range(len(all_ranks)-3):
        if all_ranks[i+3] - all_ranks[i] <= 4:
            if "Draw Completed" not in tags: tags.append("Draw Completed")
            break
    if f_suits.count(t_suit) == 1: tags.append("Draw")
    if not tags and t_rank in "23456789": tags.append("Blank")
    return tags

@st.cache_data
def load_and_process(file_path):
    df = pd.read_csv(file_path, sep=None, engine='python').fillna(0)
    df.columns = [str(c).strip() for c in df.columns]
    f_col = next((c for c in df.columns if c.lower() == 'flop'), None)
    t_col = next((c for c in df.columns if c.lower() == 'turn'), None)
    if f_col:
        analysis = df[f_col].map(get_board_logic)
        df['hc_val'], df['tx_list'], df['flop_name'] = [x[0] for x in analysis], [x[1] for x in analysis], df[f_col]
        if t_col:
            df['turn_tags'] = df.apply(lambda r: analyze_turn_texture(r, f_col, t_col), axis=1)
    
    numeric_cols = [c for c in df.columns if c not in ['flop', 'turn', 'hc_val', 'tx_list', 'flop_name', 'turn_tags']]
    for c in numeric_cols:
        df[c] = pd.to_numeric(df[c].astype(str).str.replace(',', '.'), errors='coerce').fillna(0)
    
    raw_p = list(set([c.split(' ')[0] for c in numeric_cols]))
    prefixes = sorted(raw_p, key=lambda x: int(re.sub(r'\D', '', x)) if re.sub(r'\D', '', x) else 0, reverse=True)
    if 'c' in prefixes: prefixes.remove('c'); prefixes.append('c')
    
    p_map = {p: (f"{int(re.findall(r'\d+', p)[0])/100} BB" if re.findall(r'\d+', p) else "Check") for p in prefixes}
    c_map = {p: (COLOR_CHECK if p.lower() == 'c' else BETS_COLORS[i % len(BETS_COLORS)]) for i, p in enumerate(prefixes)}
    cats = {c.split(' ', 1)[1].strip().upper() for c in numeric_cols if ' ' in c and 'OVER' not in c.upper()}
    return df, prefixes, p_map, list(cats), c_map, f_col, t_col

# --- 3. CARICAMENTO ---
files = [f for f in os.listdir('.') if f.endswith('.csv')]
sf = st.sidebar.selectbox("📂 Database", files) if files else None
if not sf: st.stop()
df, prefixes, p_map, categories, c_map, f_col, t_col = load_and_process(sf)

# --- 4. SIDEBAR ---
st.sidebar.subheader("🎯 Filtri Globali")
hcs_available = sorted(df['hc_val'].unique(), key=lambda x: RANKS_ORDER.find(str(x)), reverse=True)
sel_hc = st.sidebar.multiselect("High Card Flop:", hcs_available, default=hcs_available)

st.sidebar.markdown("---")
st.sidebar.subheader("💰 Size Attive")
act_v = [p for p in prefixes if st.sidebar.checkbox(p_map[p], value=True, key=f"v_{p}")]

if t_col:
    st.sidebar.markdown("---")
    st.sidebar.subheader("🔄 Selezione Turn Manuale")
    turns_available = sorted(df[t_col].unique(), key=lambda x: (RANKS_ORDER.find(str(x)[0]), x[1]), reverse=True)
    all_turns_toggle = st.sidebar.checkbox("Seleziona tutti i Turn", value=True)
    sel_turns = st.sidebar.multiselect("Scegli Turn:", turns_available, default=turns_available if all_turns_toggle else [])

# FILTRAGGIO
df_filtered = df[df['hc_val'].isin(sel_hc)]
df_filtered = df_filtered[df_filtered['tx_list'].apply(lambda tl: any(t in st.session_state.active_tex for t in tl))]
if t_col and sel_turns:
    df_filtered = df_filtered[df_filtered[t_col].isin(sel_turns)]

# --- FUNZIONE HELPER STILE PIO ---
def apply_pio_layout(fig, rows_count, show_legend=True):
    fig.update_layout(
        showlegend=show_legend,
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1, font=dict(color="#888888")),
        barmode='stack',
        template="plotly_dark",
        height=max(600, rows_count*35),
        margin=dict(l=150, r=20, t=50, b=50),
        plot_bgcolor='#1a1a1a',
        paper_bgcolor='#0e0e0e',
        xaxis=dict(
            range=[0, 100],
            gridcolor='#333333',
            dtick=10,
            tickfont=dict(color='#888888'),
            zeroline=False
        ),
        yaxis=dict(
            autorange="reversed",
            tickfont=dict(size=12, family="monospace", color="#cccccc"),
            gridcolor='#222222'
        ),
        bargap=0.3
    )
    for x_val in range(10, 100, 10):
        fig.add_vline(x=x_val, line_width=1, line_dash="dash", line_color="#444444")
    return fig

# --- 5. TABS ---
tab1, tab2, tab3, tab4, tab5 = st.tabs(["Overview", "Detail", "Range", "Structure View", "Battle Mode"])

with tab1:
    flops_available = sorted(df_filtered['flop_name'].unique())
    col_sel, col_btn = st.columns([4, 1])
    with col_sel:
        sel_tab_flops = st.multiselect("Scegli flop:", options=flops_available, default=flops_available, key=f"ms_flops_{st.session_state.reset_counter}")
    with col_btn:
        if st.button("Reset Selezione"):
            st.session_state.reset_counter += 1
            st.rerun()

    st.markdown("---")
    tcols = st.columns([0.6, 1.2, 1.2, 1.2, 1.2, 1.2, 1.5])
    if tcols[0].button("All"):
        st.session_state.tx_toggle = not st.session_state.tx_toggle
        st.session_state.active_tex = REQUIRED_TEXTURES if st.session_state.tx_toggle else []
        st.rerun()
    temp_tex = [tx for i, tx in enumerate(REQUIRED_TEXTURES) if tcols[i+1].checkbox(tx, value=(tx in st.session_state.active_tex), key=f"t1_tx_{tx}")]
    if set(temp_tex) != set(st.session_state.active_tex):
        st.session_state.active_tex = temp_tex
        st.rerun()

    f_df = df_filtered[df_filtered['flop_name'].isin(sel_tab_flops)].copy()
    if not f_df.empty and act_v:
        def get_col(cols, p, c):
            for col in cols:
                cl = col.lower()
                if cl.startswith(p.lower()) and ((c.lower() == 'overall' and ('over' in cl or cl == p.lower())) or (c.lower() != 'overall' and c.lower() in cl)): return col
            return None
        
        p_data = []
        for cat in (['OVERALL'] + categories):
            vals = [f_df[cn].mean() if (cn := get_col(f_df.columns, p, cat)) else 0 for p in act_v]
            s = sum(vals) if sum(vals) > 0 else 1
            nv = [v/s*100 for v in vals]
            clean_name = cat.strip().upper().replace("-", "_").replace(" ", "_")
            c_rank = HAND_RANKING.get(clean_name, 0)
            p_data.append({'cat': cat, 'vals': nv, 'rank': c_rank})
        
        ov_row = [r for r in p_data if r['cat'].upper() == 'OVERALL']
        others = [r for r in p_data if r['cat'].upper() != 'OVERALL']
        others.sort(key=lambda x: x['rank'], reverse=True)
        rows = ov_row + others
        
        fig = go.Figure()
        for i, p in enumerate(act_v):
            v_col = [r['vals'][i] for r in rows]
            fig.add_trace(go.Bar(
                name=p_map[p], y=[r['cat'] for r in rows], x=v_col, 
                orientation='h', marker=dict(color=c_map[p], line=dict(color='rgba(0,0,0,0.2)', width=1)),
                text=[f"{v:.0f}%" if v > 3 else "" for v in v_col],
                textposition='inside', insidetextanchor='middle',
                textfont=dict(size=11, family="Arial Black"),
                width=0.75
            ))
            
        fig = apply_pio_layout(fig, len(rows))
        st.plotly_chart(fig, use_container_width=True, config={'displayModeBar': False})

with tab2:
    if t_col:
        st.markdown("### 🃏 Analisi Runout Turn")
        st.markdown("**Board inclusi in questa analisi:**")
        board_tags = "".join([f'<span class="board-tag">{b}</span>' for b in sorted(sel_tab_flops)])
        st.markdown(f'<div class="board-list-box">{board_tags}</div>', unsafe_allow_html=True)
        
        t2_df = df_filtered[df_filtered['flop_name'].isin(sel_tab_flops)].copy()
        
        if not t2_df.empty:
            c_bb = st.selectbox("Seleziona Size Turn:", [p_map[p] for p in prefixes if p.lower() != 'c'])
            c_p = [p for p, n in p_map.items() if n == c_bb][0]
            
            def g_ov(p): return next((c for c in df.columns if c.lower().startswith(p.lower()) and 'over' in c.lower()), None)
            ob, oc = g_ov(c_p), g_ov('c')
            
            stt = t2_df.groupby(t_col)[[ob, oc]].mean().reset_index()
            stt['r_s'] = stt[t_col].apply(lambda x: RANKS_ORDER.find(str(x)[0]))
            stt = stt.sort_values(by='r_s', ascending=False)
            
            stt['tot'] = (stt[ob] + stt[oc]).replace(0, 1)
            stt['b_n'], stt['c_n'] = (stt[ob]/stt['tot'])*100, (stt[oc]/stt['tot'])*100
            
            f_rn = go.Figure()
            f_rn.add_trace(go.Bar(
                y=stt[t_col], x=stt['b_n'], name=c_bb, orientation='h', 
                marker=dict(color=c_map[c_p], line=dict(color='rgba(0,0,0,0.2)', width=1)), 
                text=[f"{v:.0f}%" for v in stt['b_n']], textposition='inside',
                textfont=dict(size=11, family="Arial Black"), width=0.75
            ))
            f_rn.add_trace(go.Bar(
                y=stt[t_col], x=stt['c_n'], name="Check", orientation='h', 
                marker=dict(color=COLOR_CHECK, line=dict(color='rgba(0,0,0,0.2)', width=1)), 
                text=[f"{v:.0f}%" for v in stt['c_n']], textposition='inside',
                textfont=dict(size=11, family="Arial Black"), width=0.75
            ))
            
            f_rn = apply_pio_layout(f_rn, len(stt))
            f_rn.update_layout(title=f"Strategia Media su {len(sel_tab_flops)} board")
            st.plotly_chart(f_rn, use_container_width=True, config={'displayModeBar': False})

with tab3:
    st.markdown("### 🗺️ Mappa Strategica Dinamiche SRP")
    
    # CSS per le note Exploit
    st.markdown("""
    <style>
        .draggable-note {
            padding: 15px;
            background: #fff3cd;
            border: 1px solid #ffeeba;
            border-radius: 8px;
            resize: both;
            overflow: auto;
            box-shadow: 4px 4px 10px rgba(0,0,0,0.1);
            min-width: 200px;
            min-height: 80px;
            color: #856404;
            font-size: 14px;
            margin-bottom: 15px;
        }
    </style>
    """, unsafe_allow_html=True)

    st.markdown("#### **Dinamiche: SRP IP PFR (BTN vs BB)**")
    r1_c1, r1_c2, r1_c3, r1_c4 = st.columns(4)
    
    if 'btn_bb_active' not in st.session_state: st.session_state.btn_bb_active = False
    if 'cbet_turn_active' not in st.session_state: st.session_state.cbet_turn_active = False
    if 'delayed_turn_active' not in st.session_state: st.session_state.delayed_turn_active = False

    if r1_c1.button("BTN vs BB", use_container_width=True, type="primary" if st.session_state.btn_bb_active else "secondary"):
        st.session_state.btn_bb_active = not st.session_state.btn_bb_active
        st.rerun()

    r1_c2.button("CO vs BB", use_container_width=True)
    r1_c3.button("HJ vs BB", use_container_width=True)
    r1_c4.button("LJ vs BB", use_container_width=True)

    if st.session_state.btn_bb_active:
        st.markdown("---")
        st.subheader("🎯 CLUSTER DI BET AL FLOP: BTN vs BB")
        
        with st.expander("⚠️ AGGIUNGI NOTE EXPLOIT FLOP", expanded=False):
            exploit_flop = st.text_area("Inserisci exploit flop...", key="exp_flop")
            if exploit_flop:
                st.markdown(f'<div class="draggable-note">{exploit_flop}</div>', unsafe_allow_html=True)

        sz_col1, sz_col2, sz_col3 = st.columns(3)
        
        with sz_col1:
            st.markdown("### 💣 Cluster 1.2x POT")
            with st.expander("📂 Board Selection (1.2x)", expanded=True):
                st.markdown("""
                * **Medium-low two tone (No str8):** T9x, T8x, T7x, 98x, 97x, 96x
                * **Double broadway two tone - BBL:** KQ7tt, AJ8tt, QT5tt, JT6tt, AJ5tt
                * **Ax Double broadway rainbow:** AQ8r, AK7r, AJ3r
                """)
            with st.expander("📊 Hand Class Heuristics (1.2x)", expanded=True):
                st.markdown("""
                **🔥 Sets & Strong Value**
                * **Top set: AA** - 40% bucket
                * **Top set: Non AA** - 80% bucket
                * **Middle and bottom set**: **Pure bet**
                * **2pair (90/10)**: Recommended - 80% bucket
                * **TPGK/overpair (90/10)**: Recommended - 80% bucket

                **⚖️ Marginals**
                * **TPWK**: 40% bucket
                * **Middle Pair**: 20% bucket *(offsuit unblockers, like hearts/clubs on diamonds/spades / or bdfd suited)*
                * **22-55 - w/ bdfd**: 60% bucket
                * **22-55 - w/o bdfd**: 20% bucket
                * **Bottom pair + FD**: 80% bucket
                * **Bottom pair + BDFD**: 40% bucket
                * **Bottom pair (no draw)**: 20% bucket

                **💧 Draws & Trash**
                * **Draws (OESD and FD)**: 60% bucket
                * **Offsuit trash with BDFD**: 60% bucket
                * **Suited trash**: 20% bucket
                * **Offsuit trash w/o BDFD**: 20% bucket
                """)

        with sz_col2:
            st.markdown("### 🔥 Cluster 67% POT")
            with st.expander("📂 Board Selection (67%)", expanded=True):
                st.success("* **Straight Boards:** T98, T97, T87, 987\n* **Low Semi-RB:** T63r, 852r, 864r\n* **J-K High TT:** J96tt, K98tt, J75tt")
            with st.expander("📊 Hand Class Heuristics (67%)", expanded=True):
                st.markdown("""
                * **2pair+ / TPGK**: 80%
                * **TPWK / Mid Pair**: 60%
                * **Draws (OESD/FD)**: 80%
                * **Air**: 30%
                """)

        with sz_col3:
            st.markdown("### ☁️ Cluster 30% POT")
            with st.expander("📊 Heuristics - 30% Cbet", expanded=True):
                st.markdown("""
                **30% Cbet - Two Tone boards**
                * **2pair+ 88/12**: Recommended - 80% bucket
                * **TPGK/overpair**: 80% bucket
                * **TPWK**: 60% bucket
                * **Middle Pair**: 40% bucket
                * **Low pair/low pockets**: 60% bucket
                * **Draws**: 80% bucket
                * **No pair no draw**: 60% bucket
                * **Ace High Kicker**: 60% bucket
                * **Ace High Medium Kicker**: 40% bucket
                * **Ace high Low kicker**: 60% bucket
                
                **30% Cbet - Rainbow boards**
                * **2pair+ 88/12**: Pure Bet
                * **TPGK/overpair**: Pure bet
                * **TPWK**: 80% bucket
                * **Middle Pair**: 80% bucket
                * **Low pair/low pockets**: 60% bucket
                * **Draws**: 80% bucket
                * **No over trash**: 60% bucket
                * **No over w bdfd**: 80% bucket
                * **One over trash**: 80% bucket
                * **One over bdfd**: 80% bucket
                """)

        st.markdown("---")
        st.subheader("🔄 DINAMICHE TURN (CBET)")
        
        with st.expander("⚠️ AGGIUNGI NOTE EXPLOIT TURN", expanded=False):
            exploit_turn = st.text_area("Inserisci exploit turn...", key="exp_turn")
            if exploit_turn:
                st.markdown(f'<div class="draggable-note">{exploit_turn}</div>', unsafe_allow_html=True)

        if st.button("🔥 Toggle Scenario: CBET TURN", use_container_width=True, type="primary" if st.session_state.cbet_turn_active else "secondary"):
            st.session_state.cbet_turn_active = not st.session_state.cbet_turn_active
            st.rerun()

        if st.session_state.cbet_turn_active:
            t_sz1, t_sz2, t_sz3 = st.columns(3)
            with t_sz1:
                st.markdown("### 🚀 1.9x POT")
                st.info("""
                **Selection:** Double broadway boards turn comes offsuit blank 
                (either double broadway flop or turn became doublebroadway). 
                K might be an exception.
                """)
            
            with t_sz2:
                st.markdown("### 💣 1.2x POT")
                st.info("""
                **Selection:** Everything else. 
                Blankish runouts - Q72 9.
                """)
                with st.expander("📊 Hand Class Heuristics (120%)", expanded=True):
                    st.markdown("""
                    * **2pair+**: 75/25
                    * **TPGK**: 75/25
                    * **Draws (OESD+FD)**: 50/50
                    * **One overcard**: 50/50
                    * **TPWK**: 25/75
                    * **Air Region**: 25/75
                    """)
            
            with t_sz3:
                st.markdown("### 🔥 67% POT")
                st.info("""
                **Selection:** Paired flops (most turn) - Turn pairs the board.
                3rd to Flush - Straight completing runouts.
                """)
                with st.expander("📊 Hand Class Heuristics (67%)", expanded=True):
                    st.markdown("""
                    * **2pair+**: 75/25
                    * **TPGK**: 75/25
                    * **Draws (OESD+FD)**: 50/50
                    * **One overcard**: 50/50
                    * **TPWK**: 25/75
                    * **Air Region**: 25/75
                    """)

        st.markdown("---")
        st.subheader("⏳ DELAYED CBET TURN")
        
        with st.expander("⚠️ AGGIUNGI NOTE EXPLOIT DELAYED", expanded=False):
            exploit_del = st.text_area("Inserisci exploit delayed...", key="exp_del")
            if exploit_del:
                st.markdown(f'<div class="draggable-note">{exploit_del}</div>', unsafe_allow_html=True)

        if st.button("📂 Toggle Scenario: DELAYED CBET", use_container_width=True, type="primary" if st.session_state.delayed_turn_active else "secondary"):
            st.session_state.delayed_turn_active = not st.session_state.delayed_turn_active
            st.rerun()

        if st.session_state.delayed_turn_active:
            d_sz1, d_sz2, d_sz3 = st.columns(3)
            with d_sz1:
                st.markdown("### 💣 1.2x POT")
                st.info("""
                **Selection:** Double broadway runouts, (polarizing flops) QT5tt + Blank, Q74tt + Broadway, Low two tone board becomes polarizing flop ott.
                """)
            with d_sz2:
                st.markdown("### 🔥 67% POT")
                st.info("""
                **Selection:** Everything in between, Blankish runouts, 3rd to flush (if not paired).
                """)
                with st.expander("📊 Heuristics 67%", expanded=True):
                    st.markdown("""
                    * **2pair+**: 75/25
                    * **TPGK**: 75/25
                    * **TPWK**: 35/65
                    * **Draws (OESD+FD)**: 40/60
                    * **Air Region**: 25/75
                    * **Weak Kicker Ax**: 50/50
                    * **High Kicker Ax**: **Pure check**
                    * **Middle Pair**: 25/75
                    """)
            with d_sz3:
                st.markdown("### ☁️ 30% POT")
                st.info("""
                **Selection:** Paired turns or paired flops, 4th Straight, Triple broadway*
                """)
                with st.expander("📊 Heuristics 30%", expanded=True):
                    st.markdown("""
                    * **2pair+**: 68/32 (75/25 - 60/40)
                    * **TPGK**: 70/30 (75/25 - 80/20)
                    * **TPWK**: 50/50
                    * **Draws**: 50/50
                    * **Air**: 40/60
                    * **Middle Pair**: 40/60
                    """)
with tab4:
    st.markdown("### 📊 Pio Full Grid: Macro Structure View")
    
    uploaded_file = st.file_uploader("Carica report.csv", type="csv", key="tab4_texture_v5_ui")

    if uploaded_file is not None:
        try:
            # 1. LETTURA E PARSING
            raw_content = uploaded_file.getvalue().decode("utf-8").split('\n')
            header_cols = []
            data_start_idx = 0
            for i, line in enumerate(raw_content):
                if 'Flop' in line and 'Equity' in line:
                    header_cols = [c.strip() for c in line.split(',')]
                    data_start_idx = i
                    break
            
            all_data_rows = [line.split(',') for line in raw_content[data_start_idx+1:] if len(line.split(',')) >= len(header_cols)]
            df_t4 = pd.DataFrame(all_data_rows, columns=header_cols)

            def classify_board_t4(flop):
                ranks = re.findall(r'[AKQJT98765432]', flop)
                suits = re.findall(r'[shdc]', flop)
                if not ranks: return []
                tags = []
                rank_counts = pd.Series(ranks).value_counts()
                suit_counts = pd.Series(suits).value_counts()
                # Pairing
                if 3 in rank_counts.values: tags.append("Tripsed")
                elif 2 in rank_counts.values: tags.append("Paired")
                else: tags.append("Unpaired")
                # Texture
                if 3 in suit_counts.values: tags.append("Monotone")
                elif 2 in suit_counts.values: tags.append("2-Tone")
                else: tags.append("Rainbow")
                return tags

            df_t4['Tags'] = df_t4['Flop'].apply(classify_board_t4)
            
            # --- NUOVA INTERFACCIA FILTRI RAPIDI ---
            st.write("##### Quick Filters")
            row_f1, row_f2 = st.columns(2)
            
            with row_f1:
                f_color_t4 = st.segmented_control(
                    "Texture", 
                    options=["All", "Rainbow", "2-Tone", "Monotone"], 
                    default="All", 
                    key="f_t4_c_fast"
                )
            
            with row_f2:
                f_pair_t4 = st.segmented_control(
                    "Pairing", 
                    options=["All", "Unpaired", "Paired", "Tripsed"], 
                    default="All", 
                    key="f_t4_p_fast"
                )
            st.markdown("---")

            # Applicazione Filtri
            filtered_t4 = df_t4.copy()
            if f_color_t4 != "All": 
                filtered_t4 = filtered_t4[filtered_t4['Tags'].apply(lambda x: f_color_t4 in x)]
            if f_pair_t4 != "All": 
                filtered_t4 = filtered_t4[filtered_t4['Tags'].apply(lambda x: f_pair_t4 in x)]

            # 2. ELABORAZIONE DATI
            bet_freq_cols_t4 = [c for c in filtered_t4.columns if 'BET' in c.upper() and ('freq' in c.lower() or '%' in c)]
            for c in bet_freq_cols_t4:
                filtered_t4[c] = pd.to_numeric(filtered_t4[c].astype(str).str.replace(',', '.').str.replace('%', '').str.strip(), errors='coerce').fillna(0)

            t4_size_map = {bc: int(re.search(r'(\d+)', bc).group(1)) if re.search(r'(\d+)', bc) else 0 for bc in bet_freq_cols_t4}
            sorted_bet_cols_desc = sorted(bet_freq_cols_t4, key=lambda x: t4_size_map.get(x, 0), reverse=True)

            def get_struct_t4(b):
                r = re.findall(r'[AKQJT98765432]', str(b))
                m = {'A':'A','K':'B','Q':'B','J':'B','T':'B','9':'M','8':'M','7':'M','6':'M'}
                mapped = [m.get(x, 'L') for x in r]
                prio = {'A':0, 'B':1, 'M':2, 'L':3}
                return "-".join(sorted(mapped, key=lambda x: prio[x]))

            filtered_t4['Structure'] = filtered_t4['Flop'].apply(get_struct_t4)
            summary_t4 = filtered_t4.groupby(['Structure'])[bet_freq_cols_t4].mean().reset_index()
            
            if not summary_t4.empty:
                # Ordinamento per valore board
                summary_t4['sort_idx'] = summary_t4['Structure'].apply(lambda x: x.replace('A','0').replace('B','1').replace('M','2').replace('L','3'))
                summary_t4 = summary_t4.sort_values(['sort_idx']).drop(columns=['sort_idx'])
                summary_t4['TOTAL_BET'] = summary_t4[bet_freq_cols_t4].sum(axis=1)
                summary_t4['CHECK_FREQ'] = 100 - summary_t4['TOTAL_BET']

                # 3. VISUALIZZAZIONE DOPPIA COLONNA
                T4_ROW_H = 55
                T4_OFFSET = 60
                col_tab, col_graph = st.columns([1, 1])

                with col_tab:
                    cat_colors = {'A': '#f43f5e', 'B': '#3b82f6', 'M': '#22c55e', 'L': '#737373'}
                    max_chip_global = max(t4_size_map.values()) if t4_size_map else 100
                    rows_list = []
                    
                    for _, row in summary_t4.iterrows():
                        b_html = "".join([f'<span style="background:{cat_colors.get(p,"#333")}; color:white; padding:4px 10px; margin:0 2px; border-radius:4px; font-weight:900; font-size:14px; display:inline-block; border:1px solid rgba(255,255,255,0.1);">{p}</span>' for p in row['Structure'].split('-')])
                        tip_color = "#4ade80" if row['TOTAL_BET'] > 75 else ("#f87171" if row['TOTAL_BET'] < 25 else "#a3a3a3")
                        tip_txt = "R-BET" if row['TOTAL_BET'] > 75 else ("R-CHK" if row['TOTAL_BET'] < 25 else "MIX")
                        m_col = row[bet_freq_cols_t4].idxmax() if row['TOTAL_BET'] > 5 else None
                        v_disp = t4_size_map.get(m_col, 0) if m_col else 0
                        ratio = v_disp / max_chip_global if max_chip_global > 0 else 0
                        chip_bg = "#fbbf24" if ratio < 0.4 else ("#f97316" if ratio < 0.75 else "#dc2626")
                        if v_disp == 0: chip_bg = "#262626"
                        
                        rows_list.append(f"""
                        <tr style="height:{T4_ROW_H}px; border-bottom:1px solid #262626;">
                            <td style="padding-left:10px;">{b_html}</td>
                            <td style="text-align:center;"><span style="color:{tip_color}; font-weight:800; font-size:11px;">{tip_txt}</span></td>
                            <td style="text-align:center; color:#fbbf24; font-weight:900; font-size:16px;">{row['TOTAL_BET']:.0f}%</td>
                            <td style="text-align:center;">
                                <div style="background:{chip_bg}; color:{'#000' if chip_bg=='#fbbf24' else '#fff'}; padding:3px 8px; border-radius:4px; font-weight:900; display:inline-block; min-width:45px; font-size:14px;">
                                    {v_disp if v_disp > 0 else "X"}
                                </div>
                            </td>
                        </tr>""")

                    full_html = f"""
                    <div style="background-color: transparent;">
                        <table style="width:100%; color:white; border-collapse:collapse; font-family:sans-serif; margin-top:{T4_OFFSET-40}px;">
                            <tr style="color:#737373; font-size:11px; text-transform:uppercase; height:40px; border-bottom:2px solid #333;">
                                <th style="text-align:left; padding-left:10px;">Structure</th>
                                <th style="text-align:center;">Strat</th>
                                <th style="text-align:center;">Bet%</th>
                                <th style="text-align:center;">Chip</th>
                            </tr>
                            {"".join(rows_list)}
                        </table>
                    </div>"""
                    st.components.v1.html(full_html, height=len(summary_t4)*T4_ROW_H + 120, scrolling=False)

                with col_graph:
                    import plotly.graph_objects as go
                    fig_t4 = go.Figure()
                    for bc in sorted_bet_cols_desc:
                        v_s = t4_size_map.get(bc, 0)
                        r = v_s / max_chip_global if max_chip_global > 0 else 0
                        c = "#fbbf24" if r < 0.4 else ("#f97316" if r < 0.75 else "#dc2626")
                        fig_t4.add_trace(go.Bar(
                            y=summary_t4['Structure'], x=summary_t4[bc], orientation='h',
                            marker=dict(color=c, line=dict(width=1, color='#171717')),
                            text=summary_t4[bc].apply(lambda x: f"{x:.0f}%" if x > 5 else ""),
                            textposition='inside', insidetextanchor='middle',
                            textfont=dict(color='white' if c != "#fbbf24" else 'black', size=12, family="Arial Black"),
                            width=0.85, showlegend=False
                        ))
                    fig_t4.add_trace(go.Bar(y=summary_t4['Structure'], x=summary_t4['CHECK_FREQ'], orientation='h',
                        marker=dict(color="#14532d", line=dict(width=1, color='#171717')),
                        text=summary_t4['CHECK_FREQ'].apply(lambda x: f"{x:.0f}%" if x > 5 else ""),
                        textposition='inside', insidetextanchor='middle',
                        textfont=dict(color='white', size=12, family="Arial Black"),
                        width=0.85, showlegend=False))
                    
                    fig_t4.update_layout(barmode='stack', height=len(summary_t4)*T4_ROW_H + T4_OFFSET,
                        margin=dict(l=0, r=10, t=T4_OFFSET, b=0), paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)',
                        xaxis=dict(range=[0, 100], showgrid=False, side="top", ticksuffix="%"),
                        yaxis=dict(autorange="reversed", showticklabels=False), bargap=0.05)
                    st.plotly_chart(fig_t4, use_container_width=True, config={'displayModeBar': False})
# --- UNICO DRILL-DOWN: CARD + BARRE ORIZZONTALI ---
                st.markdown("---")
                st.subheader("🎯 Esplora i Flop Reali")
                
                # Menu per scegliere la struttura (es. A-B-M)
                strutture_disp = sorted(summary_t4['Structure'].unique())
                scelta_board = st.selectbox("Seleziona una categoria per vedere i singoli board:", ["Seleziona..."] + strutture_disp, key="drill_final_clean_v10")
                
                if scelta_board != "Seleziona...":
                    # Filtriamo i flop reali della categoria scelta
                    df_real = filtered_t4[filtered_t4['Structure'] == scelta_board].copy()
                    df_real['TOTAL_BET'] = df_real[bet_freq_cols_t4].sum(axis=1)
                    df_real['CHECK_FREQ'] = 100 - df_real['TOTAL_BET']
                    df_real = df_real.sort_values('TOTAL_BET', ascending=False)

                    st.info(f"Visualizzando {len(df_real)} flop reali per la struttura {scelta_board}")

                    # Ciclo per creare le Card + Grafico a barre
                    for idx, r_flop in enumerate(df_real.to_dict('records')):
                        col_card, col_chart = st.columns([1, 4])
                        
                        with col_card:
                            # Card scura con board e Bet totale
                            st.markdown(f"""
                                <div style="background-color: #171717; border: 1px solid #333; padding: 10px; border-radius: 8px; height: 85px; display: flex; flex-direction: column; justify-content: center;">
                                    <div style="color: white; font-family: 'Courier New', monospace; font-size: 18px; font-weight: bold; line-height: 1.2;">{r_flop['Flop']}</div>
                                    <div style="color: #fbbf24; font-size: 11px; margin-top: 8px; font-weight: bold;">TOT BET: {r_flop['TOTAL_BET']:.1f}%</div>
                                </div>
                            """, unsafe_allow_html=True)
                        
                        with col_chart:
                            fig_row = go.Figure()
                            # Aggiungiamo le fette della Bet (Giallo/Arancio/Rosso)
                            for bc in sorted_bet_cols_desc:
                                v_s = t4_size_map.get(bc, 0)
                                r = v_s / max_chip_global if max_chip_global > 0 else 0
                                c = "#fbbf24" if r < 0.4 else ("#f97316" if r < 0.75 else "#dc2626")
                                
                                if r_flop[bc] > 0.1:
                                    fig_row.add_trace(go.Bar(
                                        y=["1"], x=[r_flop[bc]], orientation='h',
                                        marker=dict(color=c, line=dict(width=0)),
                                        text=f"{r_flop[bc]:.0f}%" if r_flop[bc] > 8 else "",
                                        textposition='inside', 
                                        textfont=dict(size=11, color="black" if c=="#fbbf24" else "white", family="Arial Black"),
                                        showlegend=False
                                    ))
                            
                            # Aggiunta Check (Verde scuro)
                            if r_flop['CHECK_FREQ'] > 0.1:
                                fig_row.add_trace(go.Bar(
                                    y=["1"], x=[r_flop['CHECK_FREQ']], orientation='h',
                                    marker=dict(color="#14532d", line=dict(width=0)),
                                    text=f"{r_flop['CHECK_FREQ']:.0f}%" if r_flop['CHECK_FREQ'] > 8 else "",
                                    textposition='inside', 
                                    textfont=dict(size=11, color="white", family="Arial Black"),
                                    showlegend=False
                                ))

                            fig_row.update_layout(
                                barmode='stack', height=85, margin=dict(l=0, r=0, t=15, b=15),
                                paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)',
                                xaxis=dict(range=[0, 100], visible=False),
                                yaxis=dict(visible=False),
                                bargap=0
                            )
                            # Key univoca per evitare errori
                            st.plotly_chart(fig_row, use_container_width=True, config={'displayModeBar': False}, key=f"f_row_{idx}_{r_flop['Flop']}")
            else:
                st.info("No data for selected filters.")

        except Exception as e:
            st.error(f"Error: {e}")
with tab5:
    st.markdown("### ⚔️ Battle Mode: Analisi Comparativa (Inclusi Trips)")

    # --- 1. FUNZIONI DI SUPPORTO AGGIORNATE ---
    def get_struct_battle(flop_str):
        try:
            parts = str(flop_str).split()
            if len(parts) < 3: return "Other"
            ranks = [p[:-1] for p in parts]
            r_map = {'A':14,'K':13,'Q':12,'J':11,'T':10,'9':9,'8':8,'7':7,'6':6,'5':5,'4':4,'3':3,'2':2}
            v = sorted([r_map.get(r, 0) for r in ranks], reverse=True)
            def cat(n):
                if n >= 14: return 'A'
                if n >= 10: return 'B'
                if n >= 7: return 'M'
                return 'L'
            return f"{cat(v[0])}-{cat(v[1])}-{cat(v[2])}"
        except: return "Other"

    def get_texture_battle(flop_str):
        try:
            pts = str(flop_str).split()
            ranks = [p[:-1] for p in pts]
            unique_ranks = len(set(ranks))
            
            # Identificazione Trips (3 carte uguali)
            if unique_ranks == 1:
                return "Trips"
            # Identificazione Paired (2 carte uguali)
            if unique_ranks == 2:
                return "Paired"
            
            # Identificazione Monotone/2-Tone/Rainbow
            suits = [p[-1] for p in pts]
            u_suits = len(set(suits))
            return {1: "Monotone", 2: "2-Tone", 3: "Rainbow"}.get(u_suits, "Other")
        except: return "Other"

    def get_predominant_size(row, bet_cols):
        try:
            if row['TOTAL_BET'] < 0.5: return "Check"
            valid_cols = [c for c in bet_cols if c in row.index]
            best_size_col = row[valid_cols].idxmax()
            return str(best_size_col).upper().replace('BET', '').replace('FREQ', '').replace('_', '').strip()
        except: return "-"

    # --- 2. CARICAMENTO ---
    c_u1, c_u2 = st.columns(2)
    with c_u1:
        f1 = st.file_uploader("Strategia A (Aggressore)", type="csv", key="btl_f1_v15")
    with c_u2:
        f2 = st.file_uploader("Strategia B (Difensore)", type="csv", key="btl_f2_v15")

    if f1 and f2:
        try:
            def load_and_process(file):
                content = file.getvalue().decode("utf-8").splitlines()
                h_idx = next(i for i, line in enumerate(content) if 'Flop' in line)
                file.seek(0)
                df = pd.read_csv(file, skiprows=h_idx)
                df.columns = [c.strip() for c in df.columns]
                bc = [c for c in df.columns if 'BET' in c.upper() and ('freq' in c.lower() or '%' in c)]
                for c in bc:
                    df[c] = pd.to_numeric(df[c].astype(str).str.replace(',', '.').str.replace('%', '').str.strip(), errors='coerce').fillna(0)
                df['TOTAL_BET'] = df[bc].sum(axis=1)
                df['Main_Size'] = df.apply(lambda r: get_predominant_size(r, bc), axis=1)
                df['Structure'] = df['Flop'].apply(get_struct_battle)
                df['Texture'] = df['Flop'].apply(get_texture_battle)
                return df, bc

            df_a, bc_a = load_and_process(f1)
            df_b, bc_b = load_and_process(f2)

            # --- 3. FILTRI ---
            # Ordine aggiornato: Trips e Paired in fondo o in testa secondo preferenza studio
            texture_order = ["Rainbow", "2-Tone", "Monotone", "Paired", "Trips"]
            
            st.markdown("#### ⚙️ Configurazione")
            cf1, cf2, cf3 = st.columns([2, 1, 1])
            with cf1:
                sel_t = st.multiselect("Texture", texture_order, default=texture_order)
            with cf2:
                min_diff_drill = st.number_input("Min Diff Drill (%)", 0, 100, 5)
            with cf3:
                show_drill = st.checkbox("🔍 Attiva Drill-Down", value=False)

            # --- 4. ELABORAZIONE MACRO ---
            df_a_f = df_a[df_a['Texture'].isin(sel_t)]
            df_b_f = df_b[df_b['Texture'].isin(sel_t)]

            summary_a = df_a_f.groupby(['Structure', 'Texture'])['TOTAL_BET'].mean().reset_index()
            summary_b = df_b_f.groupby(['Structure', 'Texture'])['TOTAL_BET'].mean().reset_index()
            size_a = df_a_f.groupby(['Structure', 'Texture'])['Main_Size'].agg(lambda x: x.mode()[0] if not x.empty else "-").reset_index(name='S_A')
            size_b = df_b_f.groupby(['Structure', 'Texture'])['Main_Size'].agg(lambda x: x.mode()[0] if not x.empty else "-").reset_index(name='S_B')

            merged = pd.merge(summary_a, summary_b, on=['Structure', 'Texture'], how='outer', suffixes=('_A', '_B')).fillna(0)
            merged = pd.merge(merged, size_a, on=['Structure', 'Texture'], how='left')
            merged = pd.merge(merged, size_b, on=['Structure', 'Texture'], how='left').fillna("-")
            merged['Diff'] = merged['TOTAL_BET_A'] - merged['TOTAL_BET_B']
            
            merged['Tex_Rank'] = merged['Texture'].apply(lambda x: texture_order.index(x) if x in texture_order else 99)
            merged = merged.sort_values(by=['Structure', 'Tex_Rank'])

            # Visualizzazione Macro HTML
            html_btl = """
            <div style="overflow-y: auto; height: 500px; border: 1px solid #444; border-radius: 8px; background-color: #1e1e1e;">
            <table style='width:100%; border-collapse: collapse; color: white; font-size: 12px; table-layout: fixed; font-family: sans-serif;'>
                <thead style="position: sticky; top: 0; background-color: #333; z-index: 10;">
                    <tr style='color: #fbbf24;'>
                        <th style='width: 25%; padding:10px; text-align:left;'>Categoria / Texture</th>
                        <th style='width: 15%; padding:10px; text-align:center;'>A %</th>
                        <th style='width: 10%; padding:10px; text-align:center;'>A Size</th>
                        <th style='width: 15%; padding:10px; text-align:center; background-color: #262626;'>DIFF</th>
                        <th style='width: 15%; padding:10px; text-align:center;'>B %</th>
                        <th style='width: 10%; padding:10px; text-align:center;'>B Size</th>
                    </tr>
                </thead><tbody>"""

            last_s = ""
            for _, r in merged.iterrows():
                d_c = "#ff4b4b" if r['Diff'] > 10 else ("#3b82f6" if r['Diff'] < -10 else "#ffffff")
                s_l = f"<b style='color:#fbbf24;'>{r['Structure']}</b>" if r['Structure'] != last_s else ""
                
                # Highlight speciale per i Trips
                tex_style = "color:#ff4b4b; font-weight:bold;" if r['Texture'] == "Trips" else "color:#888;"
                
                html_btl += f"""
                <tr style='border-top: 1px solid #333;'>
                    <td style='padding: 8px;'>{s_l} <br> <small style='{tex_style}'>{r['Texture']}</small></td>
                    <td style='text-align: center;'>{r['TOTAL_BET_A']:.1f}%</td>
                    <td style='text-align: center; color:#fbbf24;'>{r['S_A']}</td>
                    <td style='text-align: center; font-weight: bold; color: {d_c}; background-color: #262626;'>{r['Diff']:+.1f}%</td>
                    <td style='text-align: center;'>{r['TOTAL_BET_B']:.1f}%</td>
                    <td style='text-align: center; color:#fbbf24;'>{r['S_B']}</td>
                </tr>"""
                last_s = r['Structure']

            st.components.v1.html(html_btl + "</tbody></table></div>", height=520)

            # --- 5. DRILL-DOWN BOARD SINGOLI ---
            if show_drill:
                st.markdown("---")
                st.subheader("🎯 Drill-Down: Singoli Board")
                sel_cat = st.selectbox("Filtra per Categoria", ["Tutte"] + sorted(merged['Structure'].unique().tolist()))
                
                common_flops = sorted(list(set(df_a_f['Flop']) & set(df_b_f['Flop'])))
                df_a_idx = df_a_f.set_index('Flop')
                df_b_idx = df_b_f.set_index('Flop')

                for f in common_flops:
                    ra, rb = df_a_idx.loc[f], df_b_idx.loc[f]
                    dv = ra['TOTAL_BET'] - rb['TOTAL_BET']
                    if (sel_cat != "Tutte" and ra['Structure'] != sel_cat): continue
                    if abs(dv) < min_diff_drill: continue

                    d_col = "#ff4b4b" if dv > 0 else "#3b82f6"
                    st.markdown(f"<div style='text-align:center; color:#fbbf24; font-weight:bold; margin-top:15px;'>{f} <span style='color:#888; font-size:10px;'>({ra['Structure']} | {ra['Texture']})</span></div>", unsafe_allow_html=True)
                    
                    c1, mid, c2 = st.columns([2, 1, 2])
                    with c1:
                        st.markdown(f"<div style='text-align:right; font-size:11px;'>Strat A: {ra['TOTAL_BET']:.1f}% <span style='color:#fbbf24'>({ra['Main_Size']})</span></div>", unsafe_allow_html=True)
                        st.progress(ra['TOTAL_BET']/100)
                    with mid:
                        st.markdown(f"<div style='text-align:center; background:#333; border:1px solid {d_col}; border-radius:5px; color:{d_col}; font-weight:bold;'>{dv:+.1f}%</div>", unsafe_allow_html=True)
                    with c2:
                        st.markdown(f"<div style='text-align:left; font-size:11px;'>Strat B: {rb['TOTAL_BET']:.1f}% <span style='color:#fbbf24'>({rb['Main_Size']})</span></div>", unsafe_allow_html=True)
                        st.progress(rb['TOTAL_BET']/100)

        except Exception as e:

            st.error(f"Errore: {e}")


