"""Shelby V8 Dyno Lab - Streamlit app.  Run locally with:  streamlit run app.py"""
import os
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
import streamlit.components.v1 as components

import engine_model as E
import graphics as G
import theme as T

st.set_page_config(page_title="Shelby V8 Dyno Lab", page_icon="🏁", layout="wide")
st.markdown(T.CSS, unsafe_allow_html=True)
IN = 0.0254                                                    # [m/in]
HERE = os.path.dirname(os.path.abspath(__file__))
DND_DIR = os.path.join(HERE, "dnd_engine")                     # drag-and-drop picker: folder dnd_engine/ next to app.py
try:
    dnd_engine = components.declare_component("dnd_engine", path=DND_DIR) if os.path.isfile(os.path.join(DND_DIR, "index.html")) else None
except Exception:
    dnd_engine = None


def chart(fig, key, modebar=True):
    st.plotly_chart(fig, theme=None, width="stretch", key=key, config={"displaylogo": False, "displayModeBar": modebar})


# ======================================================================
# SESSION STATE AND NAVIGATION
# ======================================================================
DEFAULTS = dict(mode="Free Play", mission="Street Cruiser", disp=2, cam=2, rpm=6000, Di=2.00, De=1.60, rc=10.5,
                hl="", runs=[], result=None, last_nonce=None, best={})
for k, v in DEFAULTS.items():
    st.session_state.setdefault(k, v)
S = st.session_state

TABS = ["🏠 Main Menu", "📘 Tutorial", "🔧 Engine Builder", "🔥 Thermo Cycle", "📈 Dyno & Score", "⚖️ Compare Runs", "✅ Validation"]
if "goto" in S:                                                 # switch tab after "Run dyno" (must happen before st.tabs)
    S.nav = S.pop("goto")

DISP_TILES = [{"id": 1, "label": "289", "sub": "4.7 L · small-block · short stroke"},
              {"id": 2, "label": "351W", "sub": "5.8 L · tall-deck Windsor"},
              {"id": 3, "label": "427", "sub": "7.0 L · FE big-block"}]
CAM_TILES = [{"id": 1, "label": "STREET", "sub": "low-rpm torque · 6000 rpm limit"},
             {"id": 2, "label": "SPORT", "sub": "mid-range · 6800 rpm limit"},
             {"id": 3, "label": "RACE", "sub": "high-rpm power · 7800 rpm limit"}]
MISSION_UI = {
    "Street Cruiser": ("🛣️", ["≥ 350 hp", "reliability ≥ 85", "torque peak < 3500 rpm"]),
    "Track Day": ("🏁", ["≥ 500 hp", "reliability ≥ 80"]),
    "Rev King": ("⚡", ["≥ 85 hp/L", "reliability ≥ 80"]),
    "All-Rounder": ("🏆", ["≥ 400 hp", "≥ 70 hp/L", "torque peak < 4500 rpm", "reliability ≥ 90"]),
}
MISSION_TARGETS = {"Street Cruiser": dict(hp=350, rel=85), "Track Day": dict(hp=500, rel=80),
                   "Rev King": dict(rel=80), "All-Rounder": dict(hp=400, rel=90)}

PART_INFO = {
    "disp": ("Displacement", "Total volume all 8 pistons sweep, V_d = (π/4)·B²·S·8. A bigger engine traps more air and fuel each "
             "cycle, so it makes more torque, but a longer stroke raises mean piston speed (S_p = 2·S·N/60) and stress."),
    "cam": ("Camshaft", "Sets when and how far the valves open. A Street cam has short duration and makes torque low in the rev "
            "range; a Race cam holds the valves open longer so the engine breathes at high rpm but is weak down low."),
    "rpm": ("Max RPM", "The rev limit for the dyno pull. Power = torque × speed, so revving higher can add power, until "
            "breathing falls off, the valve springs float, or the pistons move too fast to survive."),
    "intake": ("Intake valve", "Larger intake valves lower the inlet Mach index Z = (B/D_i)²·S_p/(C_i·c) so the cylinder fills "
               "better at high rpm. Too large and the valve is shrouded by the cylinder wall."),
    "exhaust": ("Exhaust valve", "Larger exhaust valves cut exhaust back-pressure so less pumping work is lost. Together with the "
                "intake valve it must fit inside the bore."),
    "cr": ("Compression ratio", "r_c = (V_d + V_c)/V_c. Higher compression raises efficiency (Otto: η = 1 − r_c^(1−γ)) but also "
           "raises peak cylinder pressure, which hurts reliability."),
}


@st.cache_data(show_spinner=False)
def run_cached(disp, cam, rpm, Di, De, rc, mission):
    return E.run_engine(disp, cam, rpm, Di, De, rc, mission)


@st.cache_data(show_spinner=False)
def thermo_fig_cached(disp, cam, Di, De, rc, rpm):
    g, c = E.engine_specs(disp, cam)
    cyc = E.engine_model(g, c, Di * IN, De * IN, rc, rpm)
    return G.thermo_cycle_figure(g, Di * IN, De * IN, rc, c, cyc), cyc


@st.cache_data(show_spinner=False)
def dyno_fig_cached(disp, cam, rpm, Di, De, rc, mission):
    g, c = E.engine_specs(disp, cam)
    r = run_cached(disp, cam, rpm, Di, De, rc, mission)
    return G.dyno_engine_figure(g, Di * IN, De * IN, rc, c, r["dyno"], rpm)


@st.cache_data(show_spinner=False)
def exploded_anim_cached():
    g, c = E.engine_specs(3, 2)
    return G.exploded_anim_figure(g, 2.1 * IN, 1.6 * IN, 10.5, c)


@st.cache_data(show_spinner=False)
def four_stroke_cached():
    g, c = E.engine_specs(2, 2)
    cyc = E.engine_model(g, c, 2.0 * IN, 1.6 * IN, 10.5, 3000)
    return G.four_stroke_figure(g, 2.0 * IN, 1.6 * IN, 10.5, c, cyc)


@st.cache_data(show_spinner=False)
def slider_crank_cached():
    g, _ = E.engine_specs(2, 2)
    return G.slider_crank_figure(g)


@st.cache_data(show_spinner=False)
def cam_valve_cached(cam):
    g, c = E.engine_specs(2, cam)
    return G.cam_valve_figure(g, c)


@st.cache_data(show_spinner=False)
def validate_cached(disp, cam, Di, De, rc, rpm):
    g, c = E.engine_specs(disp, cam)
    v = E.validate_cycle(g, c, Di * IN, De * IN, rc, rpm)
    v.pop("cyc", None)
    return v


def mark(part):
    S.hl = part


# ======================================================================
# HEADER
# ======================================================================
_g, _c = E.engine_specs(S.disp, S.cam)
st.markdown(T.hero(S.mode, S.mission if S.mode == "Mission" else "",
                   [f"{_g['short']} V8", f"{_c['short']} cam", f"{S.rpm} rpm", f"CR {S.rc:.1f}", f"{len(S.runs)} runs"]),
            unsafe_allow_html=True)
tabs = st.tabs(TABS, key="nav", on_change="rerun")

# ======================================================================
# MAIN MENU
# ======================================================================
with tabs[0]:
    st.markdown(T.panel_title("Select game mode"), unsafe_allow_html=True)
    m1, m2 = st.columns(2)
    with m1:
        st.markdown(T.card("🔧", "FREE PLAY", "Build anything. The score rewards power (35 %), brake efficiency (25 %), "
                           "reliability (25 %) and a wide torque band (15 %).", S.mode == "Free Play", S.best.get("Free Play"),
                           ["no limits", "score out of 100"]), unsafe_allow_html=True)
        if st.button("Select Free Play", width="stretch", key="sel_free"):
            S.mode = "Free Play"; st.rerun()
    with m2:
        st.markdown(T.card("🎯", "MISSION MODE", "Four challenges with targets to hit. Each one is won by a different engine and cam "
                           "combination.", S.mode == "Mission", None, ["4 missions", "pass / fail"]), unsafe_allow_html=True)
        if st.button("Select Mission mode", width="stretch", key="sel_mis"):
            S.mode = "Mission"; st.rerun()

    if S.mode == "Mission":
        st.markdown(T.panel_title("Choose your mission"), unsafe_allow_html=True)
        cols = st.columns(4)
        for col, (name, desc) in zip(cols, E.MISSIONS.items()):
            icon, chips = MISSION_UI[name]
            with col:
                st.markdown(T.card(icon, name.upper(), desc.split(":")[0] + ".", S.mission == name, S.best.get(name), chips),
                            unsafe_allow_html=True)
                if st.button(("✓ Selected" if S.mission == name else "Select"), width="stretch", key=f"m_{name}",
                             type="primary" if S.mission == name else "secondary"):
                    S.mission = name; st.rerun()

    st.markdown("")
    c1, c2 = st.columns([1.5, 1])
    with c1:
        with st.container(border=True):
            st.markdown(T.panel_title("427 FE big-block · drag to rotate"), unsafe_allow_html=True)
            g3, c3 = E.engine_specs(3, 2)
            chart(G.engine_3d_figure(g3, 2.10 * IN, 1.60 * IN, 10.5, c3, "", height=520), "menu3d")
    with c2:
        with st.container(border=True):
            st.markdown(T.panel_title("How to play"), unsafe_allow_html=True)
            for n_, (t_, d_) in enumerate([
                    ("Learn", "New to engines? The 📘 Tutorial shows how every part moves."),
                    ("Build", "Drag an engine and a cam onto the engine bay, then set rev limit, valves and compression."),
                    ("Run", "Hit RUN DYNO. You jump straight to the dashboard: gauges, curves, score and a hint."),
                    ("Study", "🔥 Thermo Cycle animates one cylinder with its P–V diagram and first-law check."),
                    ("Compare", "⚖️ Compare Runs overlays every build you've tried.")], start=1):
                st.markdown(T.kcard(f"{n_:02d} · {t_.upper()}", T.ORANGE, T.e(d_)), unsafe_allow_html=True)
                st.markdown('<div style="height:6px"></div>', unsafe_allow_html=True)
            if st.button("START BUILDING →", type="primary", width="stretch", key="go_build"):
                S.goto = "🔧 Engine Builder"; st.rerun()

# ======================================================================
# TUTORIAL
# ======================================================================
with tabs[1]:
    st.subheader("How a V8 engine works")
    st.markdown("""
An engine is a **heat engine**: it burns fuel to release chemical energy as heat, and turns part of that heat into
mechanical work on a spinning shaft. Everything inside the engine exists to do three jobs over and over, thousands of
times a minute: **let air and fuel in, squeeze and burn them, and push the burned gas out**. The work comes from the hot,
high-pressure gas pushing a piston down a cylinder. The crankshaft turns that straight-line push into rotation, which
goes through the transmission to the wheels (or, in this game, into the dyno).

A V8 has eight cylinders arranged in two banks of four that form a "V" (90° apart on these Ford engines). All eight
pistons share one crankshaft. Having eight smaller cylinders instead of one huge one means a power pulse arrives every
90° of crank rotation, so the engine runs smoothly and can rev higher.
""")

    st.markdown("### 1. The parts")
    cA, cB = st.columns([1.35, 1])
    with cA:
        chart(exploded_anim_cached(), "exploded")
        st.caption("Click **💥 Explode** to pull the 427 V8 apart, **🔧 Assemble** to put it back. Drag to rotate, scroll to zoom, hover for part names.")
    with cB:
        st.markdown("""
**Engine block** – the main casting. It holds the eight cylinders, the bores the pistons slide in, and supports the
crankshaft and camshaft.

**Pistons** – metal plugs that slide up and down in the cylinders. Rings around the top seal the gas in. The gas
pressure pushes on the piston crown; this is where heat becomes work (W = ∫P dV).

**Connecting rods** – link each piston to the crankshaft. The top end pivots on a wrist pin in the piston, the
bottom end wraps around a crank pin.

**Crankshaft** – the main output shaft. Offset crank pins ("throws") turn the rods' back-and-forth motion into
rotation. Two rods (one from each bank) share each of the four pins.

**Camshaft** – a shaft with one egg-shaped lobe per valve. It opens each valve at the right moment. It is driven by
the crankshaft through a timing chain at **half crank speed**.

**Cylinder heads** – close off the top of the cylinders. They hold the intake and exhaust valves and form the
combustion chamber, whose small volume sets the compression ratio.

**Valves** – poppet valves in the head. The intake valve lets the air–fuel mixture in; the exhaust valve lets the burned
gas out. Springs close them; the cam opens them.

**Intake manifold, carburetor, air cleaner** – filter the air, mix in fuel, and spread the mixture to the eight intake ports.

**Exhaust headers** – collect the hot gas leaving each exhaust valve.

**Oil pan and damper** – the pan holds the oil that lubricates everything; the damper on the crank nose absorbs twisting vibration.
""")

    st.markdown("### 2. The four-stroke cycle")
    st.markdown("Every cylinder repeats the same 4 strokes. One stroke = piston travels TDC ↔ BDC = ½ crank turn (180°). "
                "**4 strokes = 2 crank turns = 720°.** Press ▶ Start and watch the gas colour, the valves and the pressure.")
    with st.spinner("Building the animation..."):
        chart(four_stroke_cached(), "fourstroke")
    k1, k2, k3, k4 = st.columns(4)
    k1.markdown("**1 · INTAKE** 🔵  \nIntake valve open, piston ↓  \nFresh air + fuel drawn in")
    k2.markdown("**2 · COMPRESSION** 🟣  \nValves closed, piston ↑  \nGas squeezed: P, T rise")
    k3.markdown("**3 · POWER** 🟠  \nSpark → pressure spike, piston ↓  \n**Only stroke that makes work**")
    k4.markdown("**4 · EXHAUST** ⚪  \nExhaust valve open, piston ↑  \nBurned gas pushed out")
    st.caption("A V8 staggers its 8 cylinders so one of them is on its power stroke every 90° of crank rotation.")

    st.markdown("### 3. How the piston, rod and crankshaft move together")
    cA, cB = st.columns([1.7, 1])
    with cA:
        chart(slider_crank_cached(), "slidercrank")
    with cB:
        st.markdown("""
- **Crank pin** goes round in a circle (radius = ½ stroke).
- **Piston** can only slide up and down.
- **Connecting rod** links them: straight-line motion ⇄ rotation.
- Piston **stops** at TDC and BDC and is fastest ~75° after TDC.
- All 8 pistons share one crankshaft: crank angle tells you where every piston is.

**s = a·cos θ + √(L² − a²·sin² θ)**  
(the exact equation the game uses for cylinder volume)
""")

    st.markdown("### 4. How the camshaft runs the valves")
    cam_pick = st.radio("Cam profile", [1, 2, 3], format_func={1: "Street", 2: "Sport", 3: "Race"}.get,
                        index=1, horizontal=True, key="tut_cam")
    cA, cB = st.columns([1.7, 1])
    with cA:
        chart(cam_valve_cached(cam_pick), "camvalve")
    with cB:
        st.markdown("""
- Each valve has a **cam lobe**: round part = valve shut, nose = valve pushed open.
- **Timing chain**: cam sprocket is 2× the crank sprocket → **cam turns once per 2 crank turns** (one valve opening per 720° cycle).
- **Duration** = how long the valve is open. **Lift** = how far.
- **Overlap** (yellow) = both valves open near TDC. Good at high rpm, costs torque at low rpm.
- Switch to **Race**: longer duration, more overlap.

*Valve lift drawn 3× for visibility. Real 289/351W/427 engines use one block-mounted cam with pushrods; the timing is the same.*
""")

    st.markdown("### 5. From engine to thermodynamics (what the game calculates)")
    st.markdown("""
From the moment the intake valve closes (IVC) to the moment the exhaust valve opens (EVO), no mass enters or leaves the
cylinder. That part of the cycle is a **closed piston–cylinder system**, the core system of AME 310. The game applies
the first law to it every half degree of crank rotation:

  **m·c_v·dT = dQ_combustion − dQ_wall loss − P·dV**

* **dQ_combustion** – heat released by burning fuel, following a Wiebe burn curve.
* **dQ_wall loss** – heat lost to the cylinder walls (Woschni correlation).
* **P·dV** – boundary work done by the gas on the piston.

Adding up P·dV over the cycle gives the net work per cycle; multiply by the number of cycles per second and the 8 cylinders, subtract friction, and you get the brake power on the dyno.

**What each builder setting changes**

| Setting | Physical effect | Trade-off |
|---|---|---|
| Displacement | More mass of air per cycle → more work per cycle | Longer stroke → higher piston speed |
| Camshaft | When and how long the valves are open → how well the engine breathes at each rpm | Low-rpm torque vs high-rpm power |
| Max RPM | More cycles per second → more power, if the engine can still fill | Valve float, piston speed |
| Intake valve | Bigger opening → lower flow Mach number → better filling | Shrouding by the cylinder wall |
| Exhaust valve | Less back-pressure → less pumping work | Must share the bore with the intake valve |
| Compression ratio | Higher efficiency, η_Otto = 1 − r_c^(1−γ) | Higher peak pressure → reliability |
""")

    st.markdown("### 6. Quick glossary")
    st.markdown("""
**TDC / BDC** – top / bottom dead center, the piston's highest and lowest points. **Bore (B)** – cylinder diameter.
**Stroke (S)** – distance the piston travels, 2× the crank radius. **Displacement** – swept volume of all cylinders.
**Clearance volume (V_c)** – volume left above the piston at TDC. **Compression ratio** – (V_d + V_c)/V_c.
**IVC / EVO** – intake valve closing / exhaust valve opening. **Torque** – twisting force on the crankshaft (lb-ft).
**Power** – rate of work, torque × speed (hp). **Volumetric efficiency** – how much air the cylinder actually traps
compared with its swept volume. **Valve float** – at very high rpm the springs can't close the valves fast enough.
""")

# ======================================================================
# ENGINE BUILDER
# ======================================================================
with tabs[2]:
    g, c = E.engine_specs(S.disp, S.cam)
    Di, De = S.Di * IN, S.De * IN
    left, mid, right = st.columns([0.9, 1.2, 1.15])

    with mid:
        with st.container(border=True):
            st.markdown(T.panel_title("Engine bay · drag parts onto the engine"), unsafe_allow_html=True)
            svg = G.figure_to_svg(G.v8_front_figure(g, Di, De, S.rc, c, S.hl, height=520))
            if dnd_engine is None:                                  # fallback if the component folder is missing
                st.warning("Drag-and-drop is unavailable (the dnd_engine folder is missing), so use the buttons below.")
                st.markdown(svg, unsafe_allow_html=True)
                d_new = st.radio("Engine", [1, 2, 3], index=S.disp - 1, format_func=lambda i: DISP_TILES[i - 1]["label"], horizontal=True)
                c_new = st.radio("Camshaft", [1, 2, 3], index=S.cam - 1, format_func=lambda i: CAM_TILES[i - 1]["label"], horizontal=True)
                ev = None
                if d_new != S.disp:
                    ev = {"kind": "disp", "id": d_new, "nonce": f"r{d_new}{c_new}"}
                elif c_new != S.cam:
                    ev = {"kind": "cam", "id": c_new, "nonce": f"r{d_new}{c_new}"}
            else:
                ev = dnd_engine(svg=svg, engines=DISP_TILES, cams=CAM_TILES, disp=S.disp, cam=S.cam, key="dnd", default=None)
            if ev and ev.get("nonce") != S.last_nonce:
                S.last_nonce = ev["nonce"]
                if ev["kind"] == "disp":
                    S.disp, S.hl = int(ev["id"]), "disp"
                else:
                    S.cam, S.hl = int(ev["id"]), "cam"
                st.rerun()

    with left:
        with st.container(border=True):
            st.markdown(T.panel_title("Control panel"), unsafe_allow_html=True)
            st.markdown(f'<div class="chips" style="margin:0 0 10px"><span class="chip on">{T.e(g["name"])}</span>'
                        f'<span class="chip on">{T.e(c["name"])} cam</span></div>', unsafe_allow_html=True)
            S.rpm = st.select_slider("Max RPM", options=list(range(4500, 8001, 250)), value=S.rpm, on_change=mark, args=("rpm",))
            S.Di = st.slider("Intake valve diameter (in)", 1.60, 2.50, float(S.Di), 0.01, on_change=mark, args=("intake",))
            S.De = st.slider("Exhaust valve diameter (in)", 1.30, 1.75, float(S.De), 0.01, on_change=mark, args=("exhaust",))
            S.rc = st.slider("Compression ratio", 8.5, 12.5, float(S.rc), 0.1, on_change=mark, args=("cr",))
            st.markdown(f'<div class="chips" style="margin:2px 0 12px"><span class="chip">Bore {g["bore"] / IN:.3f} in</span>'
                        f'<span class="chip">Stroke {g["stroke"] / IN:.3f} in</span><span class="chip">{g["cid"]:.0f} cu in</span>'
                        f'<span class="chip">Cam lift {c["lift"]:.2f} in</span><span class="chip">Overlap {c["overlap"]:.0f}°</span></div>',
                        unsafe_allow_html=True)
            if S.hl in PART_INFO:
                t, txt = PART_INFO[S.hl]
                st.markdown(T.kcard(f"EDITING · {t.upper()}", T.ORANGE, T.e(txt)), unsafe_allow_html=True)
            else:
                st.markdown(T.kcard("TIP", T.ORANGE, "Move a control: the part you are editing glows orange on the drawings."),
                            unsafe_allow_html=True)
            st.markdown('<div style="height:10px"></div>', unsafe_allow_html=True)
            if st.button("🏁 RUN DYNO", type="primary", width="stretch"):
                with st.spinner("Strapping it to the dyno..."):
                    r = run_cached(S.disp, S.cam, S.rpm, S.Di, S.De, S.rc, S.mission if S.mode == "Mission" else "")
                S.result = r
                S.hint_repeat = (S.get("last_hint_key") == r["hint_key"])      # same hint twice in a row -> show the follow-up
                S.last_hint_key = r["hint_key"]
                key_best = S.mission if S.mode == "Mission" else "Free Play"
                if (S.mode == "Free Play" or r["mission"]["passed"]) and r["score"]["total"] > S.best.get(key_best, -1):
                    S.best[key_best] = r["score"]["total"]
                n = len(S.runs) + 1
                S.runs.append(dict(
                    label=f"Run {n}: {g['short']} {c['short']} {S.rpm} rpm",
                    inp=dict(Engine=g["short"], Cam=c["short"], **{"Max RPM": S.rpm, "Intake (in)": S.Di, "Exhaust (in)": S.De, "CR": S.rc}),
                    out={"Peak power (hp)": r["dyno"]["peakHp"], "@ rpm": r["dyno"]["rpmPeakHp"],
                         "Peak torque (lb-ft)": r["dyno"]["peakTq"], "@ rpm ": r["dyno"]["rpmPeakTq"],
                         "hp/L": r["dyno"]["hpPerL"], "Peak BTE (%)": 100 * r["dyno"]["peakBTE"],
                         "Reliability": r["rel"]["total"], "Score": r["score"]["total"], "Grade": r["score"]["grade"],
                         "Mission": "—" if r["mission"]["passed"] is None else ("PASS" if r["mission"]["passed"] else "FAIL")},
                    rpm=r["dyno"]["rpm"], hp=r["dyno"]["hp"], tq=r["dyno"]["lbft"]))
                S.goto = "📈 Dyno & Score"
                st.rerun()

    with right:
        with st.container(border=True):
            st.markdown(T.panel_title("3D V8 · drag to rotate"), unsafe_allow_html=True)
            chart(G.engine_3d_figure(g, Di, De, S.rc, c, S.hl, height=330), "v8_3d")
            st.markdown(T.panel_title("Piston & cylinder cutaway"), unsafe_allow_html=True)
            chart(G.piston_3d_figure(g, Di, De, S.rc, c, 30, S.hl, height=600), "pist_3d", modebar=False)

# ======================================================================
# THERMO CYCLE
# ======================================================================
with tabs[3]:
    st.subheader("Thermo Cycle — one cylinder, one full cycle (720°)")
    r = S.result
    if r is None:
        st.info("Run the dyno in the Engine Builder first.")
    else:
        inp = r["inp"]
        rpms = [int(x) for x in r["dyno"]["rpm"]]
        cs1, cs2 = st.columns([2, 1])
        rsel = cs1.select_slider("Engine speed for this cycle (rpm)", options=rpms, value=int(r["dyno"]["rpmPeakHp"]))
        vspeed = cs2.select_slider("Animation speed (visual only)", options=[0.25, 0.5, 1.0, 1.5, 2.0, 3.0, 4.0], value=1.0,
                                   format_func=lambda v: f"{v:g}×")
        with st.spinner("Building the animation..."):
            fig, cyc = thermo_fig_cached(inp["disp"], inp["cam"], inp["Di"], inp["De"], inp["rc"], rsel)
        chart(G.set_speed(fig, vspeed), "thermo")
        st.caption("Press ▶ Start: the cycle repeats until you press ❚❚ Pause. The animation speed slider only changes how fast it plays, not the engine rpm. "
                   "Colours match the four strokes: green = intake, cyan = compression, red = ignition/combustion, orange = expansion (power), "
                   "blue = exhaust; arrows show the direction around the loop. In the cutaway, watch the spark, the flame front spreading from the plug, "
                   "fresh charge flowing in through the intake port and burned gas leaving through the exhaust port. Gas colour shows temperature.")
        cl = cyc["closed"]
        iS = int(np.argmin(np.abs(cl["theta"] - cyc["thS"])))
        iP = int(np.argmax(cl["P"]))
        rows = []
        for name, i in (("1  IVC (start of closed system)", 0), ("2  Spark", iS), ("3  Peak pressure", iP), ("4  EVO (end of closed system)", -1)):
            rows.append({"State": name, "Crank angle (deg)": f"{cl['theta'][i]:.1f}", "P (bar)": f"{cl['P'][i] / 1e5:.2f}",
                         "T (K)": f"{cl['T'][i]:.0f}", "V (cc)": f"{cl['V'][i] * 1e6:.1f}"})
        c1, c2 = st.columns([1.3, 1])
        with c1:
            st.markdown("**State table**")
            st.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch")
        with c2:
            en = cyc["energy"]
            st.markdown("**First-law check, IVC → EVO**  (Q_in − Q_loss − W = ΔU)")
            st.markdown(f"""
| Term | Value |
|---|---|
| Heat released Q_in | {en['Qin']:.1f} J |
| Wall heat loss Q_loss | {en['Qloss']:.1f} J |
| Work W = ∫P dV | {en['W']:.1f} J |
| ΔU = m c_v ΔT | {en['dU']:.1f} J |
| Residual | {en['residual']:.4f} J ({100 * en['relErr']:.1e} %) |
""")
        m1, m2, m3, m4 = st.columns(4)
        m1.metric("IMEP", f"{cyc['imep'] / 1e5:.1f} bar")
        m2.metric("Indicated efficiency", f"{100 * cyc['etaInd']:.1f} %")
        m3.metric("Brake efficiency", f"{100 * cyc['etaBrake']:.1f} %")
        m4.metric("Volumetric efficiency", f"{100 * cyc['VE']:.0f} %")

# ======================================================================
# DYNO & SCORE
# ======================================================================
with tabs[4]:
    r = S.result
    if r is None:
        st.markdown(T.panel_title("Dyno & Score"), unsafe_allow_html=True)
        st.info("Run the dyno in the Engine Builder first.")
    else:
        d, rel, sc, ms, inp = r["dyno"], r["rel"], r["score"], r["mission"], r["inp"]
        st.markdown(T.panel_title(f"Dyno cell · {r['geom']['name']} · {r['cam']['name']} cam · {inp['maxRPM']} rpm limit · CR {inp['rc']:.1f}"),
                    unsafe_allow_html=True)
        if ms["passed"] is not None:
            st.markdown(T.banner(ms["passed"], ("MISSION COMPLETE · " if ms["passed"] else "MISSION NOT MET · ") + ms["name"].upper()),
                        unsafe_allow_html=True)
        chart(G.score_gauges(sc, d, rel, MISSION_TARGETS.get(ms["name"], {})), "gauges", modebar=False)
        k = st.columns(4)
        k[0].metric("Power peak", f"{d['rpmPeakHp']:.0f} rpm")
        k[1].metric("Torque peak", f"{d['rpmPeakTq']:.0f} rpm")
        k[2].metric("Specific output", f"{d['hpPerL']:.1f} hp/L")
        k[3].metric("Torque band", f"{d['band']:.0f} rpm")

        mission = S.mission if S.mode == "Mission" and ms["passed"] is not None else ""
        with st.spinner("Warming up the dyno..."):
            chart(dyno_fig_cached(inp["disp"], inp["cam"], inp["maxRPM"], inp["Di"], inp["De"], inp["rc"], mission), "dyno", modebar=False)
        st.caption("Press **▶ RUN DYNO PULL**: the crank, rods, pistons and fan turn inside the see-through engine while the curves, "
                   "tachometer and gauges follow the same rpm. The red tach zone is valve float; the white tick is your rev limit.")

        c1, c2, c3 = st.columns([1.15, 1, 1])
        with c1:
            more = r.get("hint_more") if S.get("hint_repeat") else None
            st.markdown(T.hint_box(r["hint"], more), unsafe_allow_html=True)
            if ms["criteria"]:
                st.markdown('<div style="height:10px"></div>' + T.panel_title("Mission checklist"), unsafe_allow_html=True)
                st.markdown("".join(T.check(ok, lab, val) for lab, ok, val in ms["criteria"]), unsafe_allow_html=True)
        with c2:
            with st.container(border=True):
                st.markdown(T.panel_title("Score breakdown"), unsafe_allow_html=True)
                cols_ = [T.BLUE, "#C39BD3", T.GREEN, T.ORANGE]
                for nm, w, v, cc in zip(E.SCORE_NAMES, ["35 %", "25 %", "25 %", "15 %"], sc["values"], cols_):
                    st.markdown(T.meter(nm, v, w, cc), unsafe_allow_html=True)
                st.markdown(T.meter("TOTAL", sc["total"], None, T.ORANGE, fmt="{:.1f}"), unsafe_allow_html=True)
        with c3:
            with st.container(border=True):
                st.markdown(T.panel_title("Reliability"), unsafe_allow_html=True)
                f = rel["factors"]
                st.markdown(T.meter(f"Piston speed · {rel['SpMax']:.1f} m/s", f["pistonSpeed"], None, T.GREEN)
                            + T.meter(f"Peak pressure · {rel['PmaxBar']:.0f} bar", f["peakPressure"], None, T.GREEN)
                            + T.meter(f"Valve float · limit {rel['Nfloat']:.0f} rpm", f["valveFloat"], None, T.GREEN),
                            unsafe_allow_html=True)
                st.markdown("".join(T.warn(w) for w in rel["warnings"]) if rel["warnings"] else T.okbox("No limits exceeded."),
                            unsafe_allow_html=True)

        with st.container(border=True):
            st.markdown(T.panel_title("Efficiency and breathing"), unsafe_allow_html=True)
            f2 = go.Figure()
            f2.add_trace(go.Scatter(x=d["rpm"], y=100 * d["etaBrake"], name="Brake thermal efficiency (%)", line=dict(color=G.BLUE, width=3, shape="spline"),
                                    fill="tozeroy", fillcolor="rgba(90,169,255,0.08)"))
            f2.add_trace(go.Scatter(x=d["rpm"], y=100 * d["VE"], name="Volumetric efficiency (%)", line=dict(color=G.ORANGE, width=3, shape="spline")))
            f2.update_layout(height=320, margin=dict(l=10, r=10, t=10, b=10), legend=dict(orientation="h", y=1.1),
                             xaxis_title="Engine speed (rpm)", yaxis_title="%")
            chart(f2, "eff")

# ======================================================================
# COMPARE RUNS
# ======================================================================
with tabs[5]:
    st.subheader("Compare Runs")
    if not S.runs:
        st.info("No runs yet. Every dyno run is saved here automatically.")
    else:
        labels = [x["label"] for x in S.runs]
        pick = st.multiselect("Runs to overlay", labels, default=labels[-min(4, len(labels)):])
        sel = [x for x in S.runs if x["label"] in pick]
        if sel:
            fo = go.Figure()
            pal = [G.BLUE, G.ORANGE, G.GREEN, "#C39BD3", "#F1948A", "#48C9B0", "#BFC9CA", "#F7DC6F"]
            for i, x in enumerate(sel):
                cc = pal[i % len(pal)]
                fo.add_trace(go.Scatter(x=x["rpm"], y=x["hp"], name=x["label"] + " — hp", line=dict(color=cc, width=3)))
                fo.add_trace(go.Scatter(x=x["rpm"], y=x["tq"], name=x["label"] + " — lb-ft", line=dict(color=cc, width=2, dash="dash")))
            fo.update_layout(height=420, title="Power (solid) and torque (dashed)", xaxis_title="Engine speed (rpm)",
                             yaxis_title="hp  /  lb-ft", margin=dict(l=10, r=10, t=40, b=10))
            chart(fo, "overlay")
        tbl = pd.DataFrame([{"Run": x["label"], **x["inp"], **x["out"]} for x in S.runs])
        st.dataframe(tbl.style.format(precision=1), hide_index=True, width="stretch")
        st.download_button("Download runs as CSV", tbl.to_csv(index=False).encode(), "dyno_runs.csv", "text/csv")

        if len(S.runs) >= 2:
            st.markdown("### A vs B")
            ca, cb = st.columns(2)
            a = ca.selectbox("Run A", labels, index=len(labels) - 2)
            b = cb.selectbox("Run B", labels, index=len(labels) - 1)
            A = next(x for x in S.runs if x["label"] == a)
            Bx = next(x for x in S.runs if x["label"] == b)
            rows = []
            for kk in list(A["inp"]) + list(A["out"]):
                va = A["inp"].get(kk, A["out"].get(kk))
                vb = Bx["inp"].get(kk, Bx["out"].get(kk))
                if isinstance(va, (int, float, np.floating)) and isinstance(vb, (int, float, np.floating)):
                    diff = f"{vb - va:+.1f}"
                    va, vb = f"{va:.1f}", f"{vb:.1f}"
                else:
                    diff = "" if va == vb else "changed"
                rows.append({"Quantity": kk.strip(), "A": va, "B": vb, "B − A": diff})
            st.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch")
        if st.button("Clear all runs"):
            S.runs = []
            st.rerun()

# ======================================================================
# VALIDATION
# ======================================================================
with tabs[6]:
    st.subheader("Model validation")
    st.markdown("Checks that the closed-system solver obeys the first law, conserves mass, has the right geometry, converges "
                "with step size, and reduces to the Otto-cycle limit when losses are switched off.")
    vr = st.select_slider("Engine speed for the check (rpm)", options=list(range(2000, 8001, 500)), value=5000)
    if st.button("Run validation on the current build"):
        with st.spinner("Running checks..."):
            v = validate_cached(S.disp, S.cam, S.Di, S.De, S.rc, vr)
        df = pd.DataFrame([{"Check": a, "Result": b, "Target": c, "Pass": "✅" if bool(p) else "❌"} for a, b, c, p in v["table"]])
        st.dataframe(df, hide_index=True, width="stretch")
        npass = sum(bool(x[3]) for x in v["table"])
        st.markdown(f"**{npass} / {len(v['table'])} checks passed.**  Observed RK4 energy-error convergence order: "
                    f"**{v['order']:.2f}** (step halved each time).")
        fc = go.Figure(go.Scatter(x=v["steps"], y=np.abs(v["energyErr"]), mode="lines+markers", line=dict(color=G.BLUE, width=3)))
        fc.update_layout(height=320, title="Energy-balance error vs crank-angle step",
                         xaxis=dict(type="log", title="Step (deg)"), yaxis=dict(type="log", title="|relative error|"),
                         margin=dict(l=10, r=10, t=40, b=10))
        chart(fc, "conv")
        o = v["otto"]
        st.markdown(f"Otto efficiency at r_c = {S.rc:.1f}: theory **{100 * o['theory']:.1f} %**, model with losses off "
                    f"**{100 * o['model']:.1f} %**, full model **{100 * o['real']:.1f} %**.")

st.markdown('<div class="footer">Shelby V8 Dyno Lab · Ricardo Laborin · AME 310 Engineering Thermodynamics · USC Viterbi</div>',
            unsafe_allow_html=True)
