# Shelby V8 Dyno Lab

**AME 310 Engineering Thermodynamics, USC Viterbi | Ricardo Laborin | Prof. Penkova**

An interactive virtual lab built in Streamlit. A Ford V8 (289 / 351W / 427) is treated as a closed piston–cylinder system from intake-valve close (IVC) to exhaust-valve open (EVO). You choose the engine, camshaft, rev limit, valve sizes and compression ratio, then run a dyno pull. The app integrates the first law crank-degree by crank-degree and returns power, torque, efficiency, reliability and a score out of 100.

## Files

| File | Purpose |
|---|---|
| `app.py` | Streamlit interface. Tabs: Main Menu, Tutorial, Engine Builder, Thermo Cycle, Dyno & Score, Compare Runs, Validation |
| `engine_model.py` | Thermodynamic model: geometry, Wiebe heat release, Woschni heat loss, friction, volumetric efficiency, RK4 solver, dyno sweep, reliability, score, missions, hints, validation |
| `graphics.py` | Plotly drawings: 2D V8, 3D V8 (static, moving and exploded), 3D piston, thermo-cycle, dyno and cam/valve animations |
| `dnd_engine/index.html` | Drag-onto-the-engine picker for displacement and camshaft (Streamlit custom component, plain HTML/JS) |
| `requirements.txt` | Python packages Streamlit Cloud installs |
| `.streamlit/config.toml` | Dark theme |

## Run locally

```bash
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
streamlit run app.py
```

On Windows without a virtual environment: `py -m pip install -r requirements.txt` then `py -m streamlit run app.py`.

After editing `engine_model.py` or `graphics.py`, clear the cache (press C in the app, or ⋮ → Clear cache) or restart the app, because dyno results and animations are cached.

The app opens at http://localhost:8501.

## Model summary

- First law, closed system: m c_v dT/dθ = dQ_comb/dθ − dQ_loss/dθ − P dV/dθ
- Pressure equation: dP/dθ = [(γ−1)(dQ_comb − dQ_loss) − γ P dV] / V, with γ = 1.32
- Slider-crank volume, Wiebe burn (a = 5, m = 2), Woschni wall heat transfer, Chen–Flynn friction
- RK4 at 0.5° crank angle, with P and T integrated separately so that m = PV/RT is an independent check
- Validation: energy balance, mass conservation, geometry, step-size convergence (2nd order) and the Otto-cycle limit
