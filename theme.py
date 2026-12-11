"""Race-dashboard look for Shelby V8 Dyno Lab: global CSS and small HTML building blocks."""
import html as _html

ORANGE, BLUE, GREEN, RED = "#F28C28", "#5AA9FF", "#3CB371", "#E04848"

CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Orbitron:wght@500;700;900&family=Rajdhani:wght@400;500;600;700&display=swap');

:root { --orange:#F28C28; --orange2:#FFB347; --blue:#5AA9FF; --panel:#151515; --line:#2C2C2C; --text:#EDEDED; --muted:#9A9A9A; }

/* ---------- carbon-fibre background ---------- */
.stApp {
  background-color:#0D0D0D;
  background-image:
    radial-gradient(ellipse at 15% -10%, rgba(242,140,40,.13), transparent 45%),
    radial-gradient(ellipse at 100% 0%, rgba(90,169,255,.08), transparent 40%),
    repeating-linear-gradient(45deg, rgba(255,255,255,.022) 0 2px, transparent 2px 7px),
    repeating-linear-gradient(-45deg, rgba(0,0,0,.45) 0 2px, transparent 2px 7px);
  background-attachment: fixed;
}
[data-testid="stHeader"] { background: transparent; }
.block-container { padding-top: 1.2rem; max-width: 1600px; }
html, body, [class*="css"], .stMarkdown, p, li, label, input, textarea { font-family: 'Rajdhani', 'Segoe UI', sans-serif !important; }
p, li { font-size: 1.04rem; }
h1, h2, h3, h4 { font-family: 'Orbitron', 'Rajdhani', sans-serif !important; letter-spacing: .5px; }
h3 { color: var(--text); border-left: 4px solid var(--orange); padding-left: 10px; margin-top: .6rem; }

/* ---------- tabs = dashboard switches (react-aria tabs, Streamlit >= 1.5x) ---------- */
[role="tablist"] { gap: 6px !important; background: rgba(20,20,20,.88); padding: 6px !important; border-radius: 12px;
  border: 1px solid var(--line); box-shadow: inset 0 1px 0 rgba(255,255,255,.04), 0 8px 24px rgba(0,0,0,.35); flex-wrap: wrap; }
[data-testid="stTab"] { padding: 9px 16px !important; border-radius: 9px !important; background: transparent; transition: all .15s;
  border: 1px solid transparent; }
[data-testid="stTab"] p { font-family: 'Orbitron', sans-serif !important; font-size: .74rem !important; letter-spacing: .8px;
  text-transform: uppercase; color: #BDBDBD; white-space: nowrap; }
[data-testid="stTab"]:hover { background: #1F1F1F; border-color: #333; }
[data-testid="stTab"]:hover p { color: #fff; }
[data-testid="stTab"][aria-selected="true"] { background: linear-gradient(180deg, var(--orange2), var(--orange)) !important;
  box-shadow: 0 0 16px rgba(242,140,40,.45); }
[data-testid="stTab"][aria-selected="true"] p { color: #111 !important; font-weight: 700; }
.react-aria-SelectionIndicator { display: none !important; }
.stTabs [data-baseweb="tab-highlight"], .stTabs [data-baseweb="tab-border"] { display: none; }

/* ---------- metrics = instrument tiles ---------- */
[data-testid="stMetric"] { background: linear-gradient(180deg,#1B1B1B,#121212); border: 1px solid var(--line); border-radius: 12px;
  padding: 12px 14px; box-shadow: inset 0 1px 0 rgba(255,255,255,.05), 0 6px 18px rgba(0,0,0,.35); position: relative; overflow: hidden; }
[data-testid="stMetric"]::before { content:""; position:absolute; left:0; top:0; bottom:0; width:3px; background: var(--orange); }
[data-testid="stMetricLabel"] p { font-family: 'Rajdhani', sans-serif !important; text-transform: uppercase; letter-spacing: 1px; color: var(--muted) !important; font-size: .82rem !important; }
[data-testid="stMetricValue"] { font-family: 'Orbitron', sans-serif !important; font-size: 1.55rem !important; color: #fff; }

/* ---------- buttons ---------- */
.stButton > button, .stDownloadButton > button { font-family: 'Orbitron', sans-serif !important; letter-spacing: .8px; border-radius: 10px;
  border: 1px solid #3A3A3A; background: linear-gradient(180deg,#232323,#171717); color: #EEE; transition: all .15s; }
.stButton > button:hover { border-color: var(--orange); color: #fff; box-shadow: 0 0 12px rgba(242,140,40,.35); }
.stButton > button[kind="primary"], [data-testid="stBaseButton-primary"] {
  background: linear-gradient(180deg, #FFB347, #F28C28 55%, #D66F0E) !important; color: #111 !important; border: 0 !important;
  font-weight: 900 !important; font-size: 1.05rem !important; padding: .7rem 1rem !important;
  box-shadow: 0 0 0 1px rgba(255,255,255,.15) inset, 0 8px 22px rgba(242,140,40,.45) !important; text-transform: uppercase; }
.stButton > button[kind="primary"]:hover { filter: brightness(1.08); transform: translateY(-1px); }

/* ---------- sliders ---------- */
[data-baseweb="slider"] [role="slider"] { background: var(--orange) !important; box-shadow: 0 0 0 4px rgba(242,140,40,.25) !important; }
[data-testid="stSliderThumbValue"], [data-testid="stThumbValue"] { font-family: 'Orbitron', sans-serif !important; color: var(--orange) !important; }

/* ---------- panels, alerts, charts ---------- */
[data-testid="stVerticalBlockBorderWrapper"] { background: rgba(18,18,18,.82); border-color: var(--line) !important; border-radius: 14px !important;
  box-shadow: 0 10px 30px rgba(0,0,0,.35), inset 0 1px 0 rgba(255,255,255,.04); }
.stPlotlyChart { border-radius: 14px; overflow: hidden; border: 1px solid var(--line); box-shadow: 0 10px 30px rgba(0,0,0,.4); }
[data-testid="stAlert"] { border-radius: 12px; border: 1px solid var(--line); }
[data-testid="stExpander"] { border-radius: 12px; border-color: var(--line) !important; background: rgba(18,18,18,.7); }
[data-testid="stDataFrame"] { border-radius: 12px; overflow: hidden; border: 1px solid var(--line); }
hr { border-color: var(--line); }

/* ---------- custom blocks ---------- */
.hero { position: relative; border-radius: 18px; padding: 22px 28px 18px; overflow: hidden; margin-bottom: 10px;
  background: linear-gradient(120deg, #191919 0%, #101010 60%, #1A1209 100%); border: 1px solid var(--line);
  box-shadow: 0 14px 40px rgba(0,0,0,.5); }
.hero .stripes { position:absolute; top:-20px; bottom:-20px; right:120px; width:110px; transform: skewX(-18deg);
  background: linear-gradient(90deg, transparent 0 14%, #1F4FA8 14% 40%, transparent 40% 60%, #1F4FA8 60% 86%, transparent 86%);
  opacity:.9; }
.hero .stripes2 { position:absolute; top:-20px; bottom:-20px; right:40px; width:40px; transform: skewX(-18deg); background: var(--orange); opacity:.85; }
.hero h1 { margin: 0; font-family: 'Orbitron', sans-serif !important; font-weight: 900; font-size: 2.3rem; letter-spacing: 2px;
  background: linear-gradient(90deg, #FFFFFF, #FFD7A8 60%, #F28C28); -webkit-background-clip: text; background-clip: text; color: transparent; }
.hero .sub { color: #BDBDBD; font-size: 1.05rem; margin-top: 2px; max-width: 900px; }
.chips { margin-top: 10px; display: flex; gap: 8px; flex-wrap: wrap; }
.chip { font-family: 'Orbitron', sans-serif; font-size: .7rem; letter-spacing: 1px; text-transform: uppercase; padding: 5px 10px;
  border-radius: 999px; border: 1px solid #3A3A3A; background: #171717; color: #DDD; }
.chip.on { border-color: var(--orange); color: var(--orange); box-shadow: 0 0 10px rgba(242,140,40,.25); }
.chip.ok { border-color: #2E8B57; color: #7FE0A7; } .chip.bad { border-color: #8B2E2E; color: #F19B9B; }

.card { border-radius: 16px; padding: 18px 18px 14px; background: linear-gradient(180deg,#1C1C1C,#121212); border: 1px solid var(--line);
  box-shadow: 0 10px 28px rgba(0,0,0,.4); height: 100%; position: relative; overflow: hidden; }
.card.sel { border-color: var(--orange); box-shadow: 0 0 0 1px var(--orange), 0 0 24px rgba(242,140,40,.3); }
.card .icon { font-size: 2rem; line-height: 1; }
.card .t { font-family: 'Orbitron', sans-serif; font-weight: 700; font-size: 1.05rem; margin: 8px 0 4px; color: #fff; letter-spacing: .5px; }
.card .d { color: #B5B5B5; font-size: .98rem; min-height: 48px; }
.card .best { position: absolute; top: 14px; right: 14px; font-family: 'Orbitron', sans-serif; font-size: .72rem; color: var(--muted); }
.card .best b { color: #7FE0A7; }
.card .bar { position:absolute; left:0; right:0; top:0; height:3px; background: linear-gradient(90deg, var(--orange), transparent); }

.panel-title { font-family: 'Orbitron', sans-serif; font-size: .82rem; letter-spacing: 1.6px; text-transform: uppercase; color: var(--orange);
  margin: 0 0 8px; display:flex; align-items:center; gap:8px; }
.panel-title::after { content:""; flex:1; height:1px; background: linear-gradient(90deg, rgba(242,140,40,.6), transparent); }

.banner { border-radius: 14px; padding: 14px 18px; font-family: 'Orbitron', sans-serif; letter-spacing: 1px; font-weight: 700;
  display:flex; align-items:center; gap:14px; margin: 4px 0 10px; }
.banner.ok { background: linear-gradient(90deg, rgba(46,139,87,.35), rgba(46,139,87,.05)); border: 1px solid #2E8B57; color: #B8F5CF; }
.banner.bad { background: linear-gradient(90deg, rgba(139,46,46,.35), rgba(139,46,46,.05)); border: 1px solid #8B2E2E; color: #F7C1C1; }
.banner .big { font-size: 1.6rem; }

.hint { border-radius: 14px; padding: 14px 16px; background: linear-gradient(180deg, #1D1710, #141210); border: 1px solid #5A3E1C;
  box-shadow: 0 0 22px rgba(242,140,40,.12); }
.hint .h { font-family:'Orbitron',sans-serif; color: var(--orange); font-size:.8rem; letter-spacing:1.5px; margin-bottom:6px; }
.hint .m { color:#EEE; font-size:1.06rem; line-height:1.35; }
.hint .more { margin-top:10px; padding-top:8px; border-top:1px dashed #5A3E1C; color:#FFD7A8; }

.meter { margin: 8px 0 12px; }
.meter .row { display:flex; justify-content:space-between; font-size:.95rem; color:#CCC; }
.meter .row b { font-family:'Orbitron',sans-serif; color:#fff; font-size:.85rem; }
.meter .track { height:10px; border-radius:6px; background:#1E1E1E; border:1px solid #2C2C2C; overflow:hidden; margin-top:4px; }
.meter .fill { height:100%; border-radius:6px; box-shadow: 0 0 10px currentColor; }

.check { display:flex; align-items:center; gap:10px; padding:8px 10px; border-radius:10px; background:#161616; border:1px solid #262626; margin-bottom:6px; }
.check .s { font-size:1.1rem; } .check .l { flex:1; color:#DDD; } .check .v { font-family:'Orbitron',sans-serif; font-size:.8rem; color:#BBB; }
.warn { padding:8px 12px; border-radius:10px; background:#241414; border:1px solid #5A2222; color:#F3B3B3; margin-bottom:6px; font-size:.98rem; }
.okbox { padding:8px 12px; border-radius:10px; background:#132018; border:1px solid #234D33; color:#A9E8C1; }
.kcard { border-radius: 12px; padding: 12px; background:#151515; border:1px solid #262626; height:100%; }
.kcard .k { font-family:'Orbitron',sans-serif; font-size:.85rem; letter-spacing:1px; margin-bottom:4px; }
.kcard .v { color:#CFCFCF; font-size:.98rem; line-height:1.3; }
.footer { color:#666; font-size:.85rem; text-align:center; margin-top: 18px; }
</style>
"""


def e(s):
    return _html.escape(str(s))


def hero(mode, mission, build):
    chips = [f'<span class="chip on">{e(mode)}</span>']
    if mission:
        chips.append(f'<span class="chip on">🎯 {e(mission)}</span>')
    chips += [f'<span class="chip">{e(b)}</span>' for b in build]
    return f"""<div class="hero"><div class="stripes"></div><div class="stripes2"></div>
<h1>SHELBY V8 DYNO LAB</h1>
<div class="sub">AME 310 Engineering Thermodynamics · A Ford V8 modeled as a closed piston–cylinder system. Build it, run the dyno, chase the score.</div>
<div class="chips">{''.join(chips)}</div></div>"""


def panel_title(t):
    return f'<div class="panel-title">{e(t)}</div>'


def card(icon, title, desc, selected=False, best=None, chips=()):
    b = f'<div class="best">BEST <b>{best:.1f}</b></div>' if best is not None else ""
    ch = "".join(f'<span class="chip">{e(c)}</span>' for c in chips)
    return (f'<div class="card{" sel" if selected else ""}"><div class="bar"></div>{b}<div class="icon">{icon}</div>'
            f'<div class="t">{e(title)}</div><div class="d">{e(desc)}</div><div class="chips">{ch}</div></div>')


def banner(ok, text):
    return f'<div class="banner {"ok" if ok else "bad"}"><span class="big">{"🏁" if ok else "⛔"}</span>{e(text)}</div>'


def hint_box(text, more=None):
    m = f'<div class="more">🔧 <b>Still stuck?</b> {e(more)}</div>' if more else ""
    return f'<div class="hint"><div class="h">💡 CREW CHIEF · HINT FOR YOUR NEXT RUN</div><div class="m">{e(text)}</div>{m}</div>'


def meter(label, value, weight=None, color=ORANGE, maxv=100.0, fmt="{:.0f}"):
    pct = max(0.0, min(100.0, 100.0 * value / maxv))
    w = f" · weight {weight}" if weight else ""
    return (f'<div class="meter"><div class="row"><span>{e(label)}{e(w)}</span><b>{fmt.format(value)}</b></div>'
            f'<div class="track"><div class="fill" style="width:{pct:.1f}%;background:linear-gradient(90deg,{color}99,{color});color:{color}"></div></div></div>')


def check(ok, label, value):
    return f'<div class="check"><span class="s">{"✅" if ok else "❌"}</span><span class="l">{e(label)}</span><span class="v">{e(value)}</span></div>'


def warn(t):
    return f'<div class="warn">⚠️ {e(t)}</div>'


def okbox(t):
    return f'<div class="okbox">✅ {e(t)}</div>'


def kcard(title, color, text):
    return f'<div class="kcard"><div class="k" style="color:{color}">{e(title)}</div><div class="v">{text}</div></div>'
