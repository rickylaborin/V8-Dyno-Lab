"""Shelby V8 Dyno Lab - Streamlit app.  Run locally with:  streamlit run app.py"""
import os
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
import streamlit.components.v1 as components

import engine_model as E
import graphics as G

st.set_page_config(page_title="Shelby V8 Dyno Lab", page_icon="🏁", layout="wide")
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
                hl="", runs=[], result=None, last_nonce=None)
for k, v in DEFAULTS.items():
    st.session_state.setdefault(k, v)
S = st.session_state

TABS = ["🏠 Main Menu", "📘 Tutorial", "🔧 Engine Builder", "🔥 Thermo Cycle", "📈 Dyno & Score", "⚖️ Compare Runs", "✅ Validation"]
if "goto" in S:                                                 # switch tab after "Run dyno" (must happen before st.tabs)
    S.nav = S.pop("goto")

DISP_TILES = [{"id": 1, "label": "289 (4.7 L)"}, {"id": 2, "label": "351W (5.8 L)"}, {"id": 3, "label": "427 (7.0 L)"}]
CAM_TILES = [{"id": 1, "label": "Street cam"}, {"id": 2, "label": "Sport cam"}, {"id": 3, "label": "Race cam"}]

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
    return G.dyno_engine_figure(g, Di * IN, De * IN, rc, c, r["dyno"])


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
st.title("🏁 Shelby V8 Dyno Lab")
st.caption("AME 310 Engineering Thermodynamics — a Ford V8 treated as a closed piston–cylinder system from intake-valve close "
           "to exhaust-valve open. Build an engine, run the dyno, read the score.")
tabs = st.tabs(TABS, key="nav", on_change="rerun")

# ======================================================================
# MAIN MENU
# ======================================================================
with tabs[0]:
    c1, c2 = st.columns([1, 1.3])
    with c1:
        st.subheader("Choose a game mode")
        S.mode = st.radio("Mode", ["Free Play", "Mission"], index=0 if S.mode == "Free Play" else 1, horizontal=True)
        if S.mode == "Mission":
            names = list(E.MISSIONS)
            S.mission = st.selectbox("Mission", names, index=names.index(S.mission))
            st.info(E.MISSIONS[S.mission])
        else:
            st.info("Build anything you like. The score rewards power (35 %), brake thermal efficiency (25 %), "
                    "reliability (25 %) and a wide torque band (15 %).")
        st.markdown("""
**How to play**
1. New to engines? Start with the **📘 Tutorial** tab.
2. **Engine Builder** – drag an engine and a cam onto the engine, set the rev limit, valve sizes and compression ratio.
3. Press **Run dyno**. The app jumps to **Dyno & Score**: power and torque, a score out of 100, and one hint.
4. **Thermo Cycle** – watch one cylinder go through a full cycle with its P–V diagram.
5. **Compare Runs** – every run is saved so you can compare builds.
""")
    with c2:
        g3, c3 = E.engine_specs(3, 2)
        chart(G.engine_3d_figure(g3, 2.10 * IN, 1.60 * IN, 10.5, c3, "", height=500), "menu3d")
        st.caption("427 FE V8 — drag to rotate, scroll to zoom.")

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
    st.subheader("Engine Builder" + (f"  —  Mission: {S.mission}" if S.mode == "Mission" else "  —  Free Play"))
    g, c = E.engine_specs(S.disp, S.cam)
    Di, De = S.Di * IN, S.De * IN
    left, mid, right = st.columns([0.95, 1.2, 1.15])

    with mid:
        st.markdown("**1–2. Drag an engine and a camshaft onto the engine** (orange = part being edited)")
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
        st.markdown(f"**Engine:** {g['name']}  \n**Camshaft:** {c['name']}")
        S.rpm = st.select_slider("3. Max RPM", options=list(range(4500, 8001, 250)), value=S.rpm, on_change=mark, args=("rpm",))
        S.Di = st.slider("4. Intake valve diameter (in)", 1.60, 2.50, float(S.Di), 0.01, on_change=mark, args=("intake",))
        S.De = st.slider("5. Exhaust valve diameter (in)", 1.30, 1.75, float(S.De), 0.01, on_change=mark, args=("exhaust",))
        S.rc = st.slider("6. Compression ratio", 8.5, 12.5, float(S.rc), 0.1, on_change=mark, args=("cr",))
        st.caption(f"Bore {g['bore'] / IN:.3f} in, stroke {g['stroke'] / IN:.3f} in, {g['cid']:.0f} cu in. "
                   f"Cam: intake duration {c['durIn']:.0f}°, overlap {c['overlap']:.0f}°, lift {c['lift']:.2f} in.")
        if S.hl in PART_INFO:
            t, txt = PART_INFO[S.hl]
            st.info(f"**Editing: {t}**\n\n{txt}")
        else:
            st.info("Move a control: the part you are editing is highlighted in orange on the drawings.")
        if st.button("🏁 RUN DYNO", type="primary", width="stretch"):
            with st.spinner("Running the dyno pull..."):
                r = run_cached(S.disp, S.cam, S.rpm, S.Di, S.De, S.rc, S.mission if S.mode == "Mission" else "")
            S.result = r
            S.hint_repeat = (S.get("last_hint_key") == r["hint_key"])      # same hint twice in a row -> show the follow-up
            S.last_hint_key = r["hint_key"]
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
        st.caption(f"Mode: {S.mode}" + (f" — {S.mission}" if S.mode == "Mission" else ""))

    with right:
        st.markdown("**3D V8** (drag to rotate)")
        chart(G.engine_3d_figure(g, Di, De, S.rc, c, S.hl, height=330), "v8_3d")
        st.markdown("**3D piston and cylinder** (drag to rotate)")
        chart(G.piston_3d_figure(g, Di, De, S.rc, c, 30, S.hl, height=620), "pist_3d")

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
        st.caption("Press ▶ Start: the cycle repeats until you press ❚❚ Pause. The animation speed slider only changes how fast it plays, not the engine rpm. Gas colour shows temperature (blue = cool, yellow = hottest). Shading marks the closed "
                   "system (IVC → EVO), where the first law is integrated; the dashed loop is the approximate gas exchange.")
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
        st.subheader("Dyno & Score")
        st.info("Run the dyno in the Engine Builder first.")
    else:
        d, rel, sc, ms, inp = r["dyno"], r["rel"], r["score"], r["mission"], r["inp"]
        st.subheader(f"Dyno & Score — {r['geom']['name']}, {r['cam']['name']} cam, {inp['maxRPM']} rpm limit")
        if ms["passed"] is True:
            st.success("✅ " + ms["summary"])
        elif ms["passed"] is False:
            st.error("❌ " + ms["summary"])
        k = st.columns(6)
        k[0].metric(f"Score (grade {sc['grade']})", f"{sc['total']:.1f} / 100")
        k[1].metric(f"Peak power @ {d['rpmPeakHp']:.0f} rpm", f"{d['peakHp']:.0f} hp")
        k[2].metric(f"Peak torque @ {d['rpmPeakTq']:.0f} rpm", f"{d['peakTq']:.0f} lb-ft")
        k[3].metric("Reliability", f"{rel['total']:.0f} / 100")
        k[4].metric("Peak brake efficiency", f"{100 * d['peakBTE']:.1f} %")
        k[5].metric("Specific output", f"{d['hpPerL']:.1f} hp/L")

        mission = S.mission if S.mode == "Mission" and ms["passed"] is not None else ""
        with st.spinner("Loading the dyno..."):
            chart(dyno_fig_cached(inp["disp"], inp["cam"], inp["maxRPM"], inp["Di"], inp["De"], inp["rc"], mission), "dyno", modebar=False)
        st.caption("Press **▶ Run dyno pull** to spin the engine up through the rev range. The pistons, rods and crankshaft "
                   "move inside the see-through block while the power and torque curves are traced out at the same rpm.")

        c1, c2 = st.columns([1, 1])
        with c1:
            st.markdown("**💡 Hint for your next run**")
            if S.get("hint_repeat") and r.get("hint_more"):
                st.info(r["hint"] + "\n\n**Still stuck?** " + r["hint_more"])
            else:
                st.info(r["hint"])
            if ms["criteria"]:
                st.markdown("**Mission checklist**")
                for lab, ok, val in ms["criteria"]:
                    st.markdown(f"{'✅' if ok else '❌'} {lab} — *{val}*")
        with c2:
            if rel["warnings"]:
                st.markdown("**⚠️ Warnings**")
                for w in rel["warnings"]:
                    st.warning(w)
            else:
                st.markdown("**⚠️ Warnings**")
                st.success("No limits exceeded.")

        c3, c4 = st.columns(2)
        with c3:
            f2 = go.Figure()
            f2.add_trace(go.Scatter(x=d["rpm"], y=100 * d["etaBrake"], name="Brake thermal efficiency (%)", line=dict(color=G.BLUE, width=3)))
            f2.add_trace(go.Scatter(x=d["rpm"], y=100 * d["VE"], name="Volumetric efficiency (%)", line=dict(color=G.ORANGE, width=3)))
            f2.update_layout(height=340, title="Efficiency and breathing", margin=dict(l=10, r=10, t=40, b=10),
                             legend=dict(orientation="h", y=-0.25), xaxis_title="Engine speed (rpm)", yaxis_title="%")
            chart(f2, "eff")
        with c4:
            labs = ["Power (35 %)", "Efficiency (25 %)", "Reliability (25 %)", "Torque band (15 %)"]
            f3 = go.Figure(go.Bar(x=sc["values"], y=labs, orientation="h", marker_color=[G.BLUE, "#7FB3E0", G.GREEN, G.ORANGE],
                                  text=[f"{v:.0f}" for v in sc["values"]], textposition="outside"))
            f3.update_layout(height=340, title="Score breakdown (each out of 100)", margin=dict(l=10, r=30, t=40, b=10),
                             xaxis=dict(range=[0, 110]))
            chart(f3, "scorebar")
        with st.expander("Reliability details"):
            f = rel["factors"]
            st.markdown(f"""
| Factor | Value | Sub-score |
|---|---|---|
| Max mean piston speed | {rel['SpMax']:.1f} m/s (100 at ≤ 20, 0 at 27) | {f['pistonSpeed']:.0f} |
| Max peak cylinder pressure | {rel['PmaxBar']:.0f} bar (100 at ≤ 85, 0 at 115) | {f['peakPressure']:.0f} |
| Rev limit vs valve float | {inp['maxRPM']} vs {rel['Nfloat']:.0f} rpm | {f['valveFloat']:.0f} |

Reliability = 0.5 × mean + 0.5 × lowest sub-score = **{rel['total']:.0f}**
""")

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
