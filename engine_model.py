"""Shelby V8 Dyno Lab - engine model (Python port of EngineModel.m).

Closed-system piston-cylinder model of one cylinder of a Ford V8, scaled to the
full engine. All physics, scoring, missions, hints and validation live here; the
Streamlit interface (app.py) and drawings (graphics.py) only call this module.
"""
import numpy as np

# ======================================================================
# CONSTANTS AND ENGINE DATA
# ======================================================================
IN = 0.0254                      # [m/in]
R = 287.0                        # [J/(kg K)]
GAMMA = 1.32
CV = R / (GAMMA - 1)             # [J/(kg K)]
P_AMB = 101325.0                 # [Pa]
T_AMB = 298.15                   # [K]
RHO_AMB = P_AMB / (R * T_AMB)    # [kg/m^3]
LHV = 44.0e6                     # [J/kg]
AFR_ST = 14.7
AFR = 12.8
ETA_COMB = 0.98
T_IVC = 335.0                    # [K]
X_RES = 0.05
T_WALL = 450.0                   # [K]
N_CYL = 8
W2HP = 1 / 745.7
NM2LBFT = 0.737562

ENGINES = {
    1: dict(name="289 Windsor (4.7 L)", short="289", bore=4.000 * IN, stroke=2.870 * IN, rod=5.155 * IN),
    2: dict(name="351 Windsor (5.8 L)", short="351W", bore=4.000 * IN, stroke=3.500 * IN, rod=5.956 * IN),
    3: dict(name="427 FE (7.0 L)", short="427", bore=4.235 * IN, stroke=3.781 * IN, rod=6.490 * IN),
}
CAMS = {
    1: dict(name="Balanced (Street)", short="Street", ivo=14, ivc=46, evo=52, evc=12, lift=0.45,
            VEpk=0.88, Npk=3500, Nw=3500, Ci=0.30, Nfloat=6000),
    2: dict(name="Sport (Airflow)", short="Sport", ivo=26, ivc=62, evo=68, evc=24, lift=0.52,
            VEpk=0.93, Npk=5000, Nw=3200, Ci=0.34, Nfloat=6800),
    3: dict(name="Race (High RPM)", short="Race", ivo=40, ivc=76, evo=80, evc=36, lift=0.60,
            VEpk=0.99, Npk=6300, Nw=2800, Ci=0.38, Nfloat=7800),
}


def engine_specs(disp_idx, cam_idx):
    g = dict(ENGINES[disp_idx])
    g["Ap"] = np.pi * g["bore"] ** 2 / 4                 # [m^2]
    g["VdCyl"] = g["Ap"] * g["stroke"]                  # [m^3]
    g["VdTot"] = N_CYL * g["VdCyl"]                     # [m^3]
    g["cid"] = g["VdTot"] / IN ** 3                     # [in^3]
    c = dict(CAMS[cam_idx])
    c["durIn"] = 180 + c["ivo"] + c["ivc"]              # [deg]
    c["durEx"] = 180 + c["evo"] + c["evc"]              # [deg]
    c["overlap"] = c["ivo"] + c["evc"]                  # [deg]
    return g, c


# ======================================================================
# KINEMATICS AND VALVE EVENTS
# ======================================================================
def piston_kinematics(g, rc, theta):
    """V [m^3], dV/dtheta [m^3/deg], x [m] at crank angle theta [deg] (0 = firing TDC).
    s = a cos(th) + sqrt(L^2 - a^2 sin^2(th)),  V = Vc + Ap (L + a - s)"""
    a = g["stroke"] / 2
    L = g["rod"]
    Vc = g["VdCyl"] / (rc - 1)
    th = np.radians(theta)
    root = np.sqrt(L ** 2 - (a * np.sin(th)) ** 2)
    s = a * np.cos(th) + root
    x = L + a - s
    V = Vc + g["Ap"] * x
    dV = g["Ap"] * a * np.sin(th) * (1 + a * np.cos(th) / root) * np.pi / 180
    return V, dV, x


def _lift_profile(th, th_open, th_close, lmax):
    th = np.asarray(th, dtype=float)
    out = np.zeros_like(th)
    m = (th >= th_open) & (th <= th_close)
    out[m] = lmax * np.sin(np.pi * (th[m] - th_open) / (th_close - th_open)) ** 2
    return out


def valve_lift(theta, cam):
    """Intake and exhaust lift [in] over one 4-stroke cycle, theta in [-360, 360)."""
    th = np.mod(np.asarray(theta, dtype=float) + 360, 720) - 360
    tIO, tIC = -360 - cam["ivo"], -180 + cam["ivc"]
    tEO, tEC = 180 - cam["evo"], 360 + cam["evc"]
    li = _lift_profile(th, tIO, tIC, cam["lift"]) + _lift_profile(th - 720, tIO, tIC, cam["lift"])
    le = _lift_profile(th, tEO, tEC, cam["lift"]) + _lift_profile(th + 720, tEO, tEC, cam["lift"])
    return li, le


# ======================================================================
# BREATHING (VOLUMETRIC EFFICIENCY)
# ======================================================================
def vol_efficiency(g, cam, Di, De, rpm):
    """Di, De valve diameters [m]. Returns trapped-mass breathing data."""
    B = g["bore"]
    Sp = 2 * g["stroke"] * rpm / 60                                   # [m/s]
    excess = Di + De - 0.90 * B                                       # [m]
    shroud = max(0.3, 1 - 6 * max(0.0, excess) / B)
    c_in = np.sqrt(1.4 * R * T_AMB)                                   # [m/s]
    Zi = (B / Di) ** 2 * Sp / (cam["Ci"] * shroud * c_in)             # Z = (B/Di)^2 Sp/(Ci c)
    fZ = 1 / (1 + max(0.0, Zi - 0.55) ** 2 / 0.20)
    fLow = 1 - 0.12 * max(0.0, 0.25 - Zi) / 0.25
    c_ex = np.sqrt(GAMMA * R * 900)                                   # [m/s]
    Ze = (B / De) ** 2 * Sp / (0.9 * cam["Ci"] * shroud * c_ex)
    Pexh = P_AMB * (1 + 0.40 * Ze ** 2)                               # [Pa]
    fEx = max(0.5, 1 - 0.6 * (Pexh / P_AMB - 1))
    fCam = 0.70 + 0.30 * np.exp(-((rpm - cam["Npk"]) / cam["Nw"]) ** 2)
    fFloat = 1 / (1 + ((rpm - cam["Nfloat"]) / 700) ** 2) if rpm > cam["Nfloat"] else 1.0
    VE = cam["VEpk"] * fCam * fZ * fLow * fEx * fFloat
    Pint = max(P_AMB * (1 - 0.12 * Zi ** 2), 0.5 * P_AMB)             # [Pa]
    return dict(VE=VE, Pint=Pint, Pexh=Pexh, Zi=Zi, Ze=Ze, Sp=Sp, shroud=shroud,
                fits=excess <= 0, float=rpm > cam["Nfloat"])


# ======================================================================
# COMBUSTION, HEAT TRANSFER, FRICTION
# ======================================================================
def wiebe(theta, th_s, dur, a=5.0, m=2.0):
    """xb = 1 - exp(-a ((th - th_s)/dur)^(m+1)); dxb [1/deg]"""
    x = np.maximum(0.0, (theta - th_s) / dur)
    xb = 1 - np.exp(-a * x ** (m + 1))
    dxb = a * (m + 1) / dur * x ** m * np.exp(-a * x ** (m + 1))
    return xb, dxb


def woschni(B, P, T, Sp, Pmot, VdCyl, Pr, Tr, Vr, combusting):
    """h = 3.26 B^-0.2 P^0.8 T^-0.55 w^0.8 [W/(m^2 K)], P in kPa
    w = 2.28 Sp + C2 (Vd Tr/(Pr Vr)) (P - Pmot)"""
    C2 = 3.24e-3 if combusting else 0.0
    w = 2.28 * Sp + C2 * VdCyl * Tr / ((Pr / 1000) * Vr) * max(0.0, (P - Pmot) / 1000)
    return 3.26 * B ** -0.2 * (P / 1000) ** 0.8 * T ** -0.55 * w ** 0.8


def friction_fmep(Pmax, Sp):
    """FMEP = 0.40 bar + 0.005 Pmax + 0.06 bar/(m/s) Sp + 0.0009 bar/(m/s)^2 Sp^2  [Pa]"""
    return 0.40e5 + 0.005 * Pmax + 0.06e5 * Sp + 0.0009e5 * Sp ** 2


# ======================================================================
# CLOSED-SYSTEM CYCLE SOLVER
# ======================================================================
def engine_model(g, cam, Di, De, rc, rpm, dtheta=0.5, ideal=False):
    """One cylinder, one cycle at engine speed rpm. Closed system from IVC to EVO:
    m cv dT/dth = dQcomb/dth - dQloss/dth - P dV/dth
    dP/dth = [(g-1)(dQcomb - dQloss) - g P dV/dth] / V
    P and T are integrated independently with RK4, so m = PV/(RT) is a real check."""
    B = g["bore"]
    br = vol_efficiency(g, cam, Di, De, rpm)
    Sp = br["Sp"]
    m_air = br["VE"] * RHO_AMB * g["VdCyl"]                      # [kg]
    m_fuel = m_air / AFR
    m = (m_air + m_fuel) / (1 - X_RES)
    Qtot = m_fuel * LHV * ETA_COMB * min(1.0, AFR / AFR_ST)      # [J]
    Qfuel = m_fuel * LHV                                         # [J]

    if ideal:
        th_ivc, th_evo, th_s, dur, heat_loss = -180.0, 180.0, -0.5, 1.0, False
    else:
        th_ivc, th_evo = -180.0 + cam["ivc"], 180.0 - cam["evo"]
        th_s = -(10 + 3 * rpm / 1000)                            # [deg]
        dur = 40 + 3 * rpm / 1000                                # [deg]
        heat_loss = True

    V_ivc, _, _ = piston_kinematics(g, rc, th_ivc)
    T0 = T_IVC
    P0 = m * R * T0 / V_ivc

    def rhs(t, P, T):
        V, dV, _ = piston_kinematics(g, rc, t)
        _, dxb = wiebe(t, th_s, dur)
        dQc = Qtot * dxb                                         # [J/deg]
        if heat_loss:
            Pmot = P0 * (V_ivc / V) ** GAMMA
            h = woschni(B, P, T, Sp, Pmot, g["VdCyl"], P0, T0, V_ivc, t >= th_s)
            Aw = 2 * g["Ap"] + 4 * V / B                         # [m^2]
            dQl = h * Aw * (T - T_WALL) / (6 * rpm)              # [J/deg]
        else:
            dQl = 0.0
        dT = (dQc - dQl - P * dV) / (m * CV)
        dP = ((GAMMA - 1) * (dQc - dQl) - GAMMA * P * dV) / V
        return np.array([dP, dT, P * dV, dQl])

    n = int(np.ceil((th_evo - th_ivc) / dtheta))
    th = np.linspace(th_ivc, th_evo, n + 1)
    h = th[1] - th[0]
    Y = np.zeros((4, n + 1))
    Y[:, 0] = [P0, T0, 0.0, 0.0]
    for k in range(n):
        y, t = Y[:, k], th[k]
        k1 = rhs(t, y[0], y[1])
        y2 = y + h / 2 * k1
        k2 = rhs(t + h / 2, y2[0], y2[1])
        y3 = y + h / 2 * k2
        k3 = rhs(t + h / 2, y3[0], y3[1])
        y4 = y + h * k3
        k4 = rhs(t + h, y4[0], y4[1])
        Y[:, k + 1] = y + h / 6 * (k1 + 2 * k2 + 2 * k3 + k4)

    P, T, W, Ql = Y
    V, _, xp = piston_kinematics(g, rc, th)
    xb, _ = wiebe(th, th_s, dur)
    Qc = Qtot * (xb - xb[0])
    U = m * CV * T                                               # [J], 0 K reference
    closed = dict(theta=th, P=P, T=T, V=V, x=xp, W=W, Qloss=Ql, Qcomb=Qc, U=U, xb=xb,
                  mCheck=P * V / (R * T))

    # ---------------- full 720 deg loop (gas exchange approximated) -------
    thF = np.arange(-360.0, 361.0)
    VF, _, xF = piston_kinematics(g, rc, thF)
    PF = np.zeros_like(thF)
    TF = np.zeros_like(thF)
    inC = (thF >= th_ivc) & (thF <= th_evo)
    PF[inC] = np.interp(thF[inC], th, P)
    TF[inC] = np.interp(thF[inC], th, T)
    Pevo, Tevo = P[-1], T[-1]
    iB = (thF > th_evo) & (thF <= 180)
    PF[iB] = br["Pexh"] + (Pevo - br["Pexh"]) * np.exp(-4 * (thF[iB] - th_evo) / max(180 - th_evo, 1))
    TF[iB] = Tevo * (PF[iB] / Pevo) ** ((GAMMA - 1) / GAMMA)
    Tex = Tevo * (br["Pexh"] / Pevo) ** ((GAMMA - 1) / GAMMA)
    PF[thF > 180] = br["Pexh"]
    TF[thF > 180] = Tex
    PF[thF <= -180] = br["Pint"]
    TF[thF <= -180] = T_IVC
    iL = (thF > -180) & (thF < th_ivc)
    if iL.any():
        s = (thF[iL] + 180) / (th_ivc + 180)
        PF[iL] = br["Pint"] + s * (P0 - br["Pint"])
        TF[iL] = T_IVC
    Li, Le = valve_lift(thF, cam)
    full = dict(theta=thF, P=PF, T=TF, V=VF, x=xF, time=(thF + 360) / (6 * rpm) * 1000,
                Li=Li, Le=Le, closedMask=inC)

    # ---------------- work, MEPs, output ----------------------------------
    Wnet = np.trapezoid(PF, VF)
    iG = (thF >= -180) & (thF <= 180)
    Wgross = np.trapezoid(PF[iG], VF[iG])
    Wpump = Wnet - Wgross
    Pmax = P.max()
    fmep = friction_fmep(Pmax, Sp)
    imep = Wnet / g["VdCyl"]
    bmep = imep - fmep
    torque = bmep * g["VdTot"] / (4 * np.pi)                     # [N m]
    power = torque * 2 * np.pi * rpm / 60                        # [W]

    dU = U[-1] - U[0]
    Wpv = np.trapezoid(P, V)
    residual = Qc[-1] - Ql[-1] - Wpv - dU                        # Qcomb - Qloss - W = dU
    return dict(
        rpm=rpm, rc=rc, m=m, mAir=m_air, mFuel=m_fuel, Qtot=Qtot, Qfuel=Qfuel, VE=br["VE"], br=br,
        thIVC=th_ivc, thEVO=th_evo, thS=th_s, dur=dur, closed=closed, full=full,
        Wclosed=W[-1], Wnet=Wnet, Wgross=Wgross, Wpump=Wpump, Pmax=Pmax, thPmax=th[np.argmax(P)],
        Tmax=T.max(), imep=imep, pmep=-Wpump / g["VdCyl"], fmep=fmep, bmep=bmep,
        etaInd=Wnet / Qfuel, etaBrake=bmep * g["VdCyl"] / Qfuel, torque=torque, power=power, Sp=Sp,
        energy=dict(Qin=Qc[-1], Qloss=Ql[-1], W=Wpv, dU=dU, residual=residual, relErr=abs(residual) / Qc[-1]),
        massErr=float(np.max(np.abs(closed["mCheck"] / m - 1))), xbEnd=xb[-1],
    )


# ======================================================================
# DYNO SWEEP
# ======================================================================
def dyno_sweep(g, cam, Di, De, rc, max_rpm, dtheta=0.5):
    rpms = np.arange(1500, max_rpm + 1, 250)
    cycles = [engine_model(g, cam, Di, De, rc, r, dtheta) for r in rpms]
    d = dict(rpm=rpms, cycles=cycles)
    for key, f in [("torqueNm", lambda c: c["torque"]), ("powerW", lambda c: c["power"]),
                   ("hp", lambda c: c["power"] * W2HP), ("lbft", lambda c: c["torque"] * NM2LBFT),
                   ("etaBrake", lambda c: c["etaBrake"]), ("etaInd", lambda c: c["etaInd"]),
                   ("VE", lambda c: c["VE"]), ("imep", lambda c: c["imep"]), ("bmep", lambda c: c["bmep"]),
                   ("fmep", lambda c: c["fmep"]), ("pmep", lambda c: c["pmep"]), ("Pmax", lambda c: c["Pmax"]),
                   ("Tmax", lambda c: c["Tmax"]), ("Sp", lambda c: c["Sp"]), ("Zi", lambda c: c["br"]["Zi"])]:
        d[key] = np.array([f(c) for c in cycles])
    iP = int(np.argmax(d["hp"]))
    iT = int(np.argmax(d["lbft"]))
    d.update(peakHp=d["hp"][iP], rpmPeakHp=int(rpms[iP]), iPeakHp=iP,
             peakTq=d["lbft"][iT], rpmPeakTq=int(rpms[iT]), peakBTE=d["etaBrake"].max())
    band = np.where(d["lbft"] >= 0.90 * d["peakTq"])[0]
    d["bandLo"], d["bandHi"] = int(rpms[band[0]]), int(rpms[band[-1]])
    d["band"] = d["bandHi"] - d["bandLo"]
    d["fits"] = cycles[0]["br"]["fits"]
    d["liters"] = g["VdTot"] * 1000                              # [L]
    d["hpPerL"] = d["peakHp"] / d["liters"]                      # [hp/L]
    return d


# ======================================================================
# RELIABILITY, SCORE, MISSIONS, HINTS
# ======================================================================
def _clamp01(x):
    return min(1.0, max(0.0, x))


def reliability_score(d, cam, max_rpm):
    """Total = 0.5 mean(factors) + 0.5 min(factors)"""
    SpMax = float(d["Sp"].max())
    PmaxB = float(d["Pmax"].max() / 1e5)
    f = dict(pistonSpeed=100 * _clamp01((27 - SpMax) / 7),
             peakPressure=100 * _clamp01((115 - PmaxB) / 30),
             valveFloat=100 * _clamp01((cam["Nfloat"] + 1000 - max_rpm) / 1000))
    v = list(f.values())
    total = 0.5 * np.mean(v) + 0.5 * min(v)
    w = []
    if f["pistonSpeed"] < 90:
        w.append(f"Mean piston speed {SpMax:.1f} m/s is above the 20 m/s comfort limit (rod/bearing stress).")
    if f["peakPressure"] < 90:
        w.append(f"Peak cylinder pressure {PmaxB:.0f} bar is above the 85 bar comfort limit (head gasket/rod risk).")
    if max_rpm > cam["Nfloat"]:
        w.append(f"Max RPM {max_rpm} is above valve-float RPM {cam['Nfloat']} for the {cam['short']} cam.")
    shroud = d["cycles"][0]["br"]["shroud"]
    if shroud < 0.8:
        w.append(f"Valves are crowding the bore: {100 * (1 - shroud):.0f}% of valve flow lost to shrouding.")
    if d["Zi"].max() > 0.8:
        w.append(f"Intake Mach index {d['Zi'].max():.2f} > 0.8: intake valve is choking at high RPM.")
    if (d["bmep"] <= 0).any():
        w.append("Negative brake output at some RPM: friction exceeds indicated work.")
    failed = min(v) < 30
    if failed:
        w.append("RELIABILITY FAILURE: at least one factor is below 30/100.")
    return dict(factors=f, SpMax=SpMax, PmaxBar=PmaxB, Nfloat=cam["Nfloat"], total=total,
                warnings=w, failed=failed)


SCORE_NAMES = ["Power", "Efficiency", "Reliability", "Torque band"]
SCORE_WEIGHTS = [0.35, 0.25, 0.25, 0.15]


def engine_score(d, rel):
    vals = [100 * _clamp01(d["peakHp"] / 550),
            100 * _clamp01((d["peakBTE"] - 0.20) / (0.36 - 0.20)),
            rel["total"],
            100 * _clamp01(d["band"] / 3500)]
    total = float(np.dot(SCORE_WEIGHTS, vals))
    grade = "A" if total >= 85 else "B" if total >= 70 else "C" if total >= 55 else "D" if total >= 40 else "F"
    return dict(values=vals, total=total, grade=grade)


MISSIONS = {
    "Street Cruiser": "Build a relaxed street Cobra that pulls hard from low speed: at least 350 hp, "
                      "reliability of 85 or better, and peak torque below 3500 rpm.",
    "Track Day": "Build a track weapon: at least 500 hp while keeping reliability at 80 or better "
                 "so it survives a full session.",
    "Rev King": "Get the most out of every liter: at least 85 hp per liter of displacement with "
                "reliability of 80 or better.",
    "All-Rounder": "One engine for the street and the track: at least 400 hp, at least 70 hp per liter, "
                   "peak torque below 4500 rpm, and reliability of 90 or better.",
}


def mission_check(name, d, rel):
    hpL = d["hpPerL"]
    if name == "Street Cruiser":
        crit = [("Peak power >= 350 hp", d["peakHp"] >= 350, f"{d['peakHp']:.0f} hp"),
                ("Reliability >= 85", rel["total"] >= 85, f"{rel['total']:.0f}"),
                ("Peak torque below 3500 rpm", d["rpmPeakTq"] < 3500, f"{d['rpmPeakTq']} rpm")]
    elif name == "Track Day":
        crit = [("Peak power >= 500 hp", d["peakHp"] >= 500, f"{d['peakHp']:.0f} hp"),
                ("Reliability >= 80", rel["total"] >= 80, f"{rel['total']:.0f}")]
    elif name == "Rev King":
        crit = [("Specific output >= 85 hp/L", hpL >= 85, f"{hpL:.1f} hp/L"),
                ("Reliability >= 80", rel["total"] >= 80, f"{rel['total']:.0f}")]
    elif name == "All-Rounder":
        crit = [("Peak power >= 400 hp", d["peakHp"] >= 400, f"{d['peakHp']:.0f} hp"),
                ("Specific output >= 70 hp/L", hpL >= 70, f"{hpL:.1f} hp/L"),
                ("Peak torque below 4500 rpm", d["rpmPeakTq"] < 4500, f"{d['rpmPeakTq']} rpm"),
                ("Reliability >= 90", rel["total"] >= 90, f"{rel['total']:.0f}")]
    else:
        return dict(name="Free Play", passed=None, criteria=[], summary="Free Play (no mission)")
    passed = all(c[1] for c in crit)
    return dict(name=name, passed=passed, criteria=crit,
                summary=f"MISSION COMPLETE: {name}" if passed else f"Mission not met: {name}")


CAM_FLOAT = "Street 6000, Sport 6800, Race 7800 rpm"
FIX_FACTOR = {"pistonSpeed": "lower Max RPM, or use an engine with a shorter stroke (the 289 is shortest)",
              "peakPressure": "lower the compression ratio (each 0.5 lower takes off roughly 3–5 bar)",
              "valveFloat": "lower Max RPM below the cam's valve-float limit, or use a cam with a higher limit"}
FACTOR_NAME = {"pistonSpeed": "piston speed", "peakPressure": "peak pressure", "valveFloat": "valve float"}
SCORE_TIP = {
    "Power": "more air per second: a bigger engine, a cam that breathes higher up, a higher rev limit (if power is still climbing) "
             "or a larger intake valve",
    "Efficiency": "raise the compression ratio while peak pressure stays under 85 bar, and don't rev far past the power peak "
                  "(friction grows fast with rpm)",
    "Reliability": "check the reliability breakdown and fix the weakest factor",
    "Torque band": "a milder cam or a bigger engine spreads the pull over more of the rev range (full marks at 3500 rpm wide)",
}


def _H(key, text, more):
    return dict(key=key, text=text, more=more)


def engine_hint(d, rel, g, cam, max_rpm, Di_in, De_in, rc, mission, score):
    """One hint per run: the main problem, with your numbers, the setting to change and roughly how much.
    'more' is a more specific follow-up shown if the same hint comes up on two runs in a row."""
    pexh_max = max(c["br"]["Pexh"] for c in d["cycles"]) / P_AMB
    mn = mission.get("name", "")
    f = rel["factors"]
    B_in = g["bore"] / IN
    S_m = g["stroke"]
    rpm_safe = int(20.7 * 60 / (2 * S_m) // 250 * 250)                   # highest rpm (250 steps) with no piston-speed hint
    eng, cs = g["short"], cam["short"]

    # ---------------- A. reliability limits ----------------
    if max_rpm > cam["Nfloat"]:
        return _H("float",
                  f"Valve float: your rev limit ({max_rpm} rpm) is above what the {cs} cam's springs can follow "
                  f"({cam['Nfloat']} rpm). Lower Max RPM to {cam['Nfloat']} or less, or switch to a cam with stiffer "
                  f"springs ({CAM_FLOAT}).",
                  f"Set Max RPM to {cam['Nfloat']} rpm and run again.")
    if f["pistonSpeed"] < 90:
        return _H("piston",
                  f"Peak piston speed is {rel['SpMax']:.1f} m/s; the safe limit is 20 m/s. Piston speed = 2 × stroke × rpm / 60, "
                  f"so either lower Max RPM (the {eng} stays under the limit up to about {rpm_safe} rpm) or pick an engine with a shorter "
                  f"stroke. The 289 has the shortest.",
                  f"Set Max RPM to {rpm_safe} rpm.")
    if f["peakPressure"] < 90:
        return _H("pressure",
                  f"Peak cylinder pressure reaches {rel['PmaxBar']:.0f} bar; the safe limit is 85 bar. Lower the compression "
                  f"ratio: each 0.5 lower takes off roughly 3–5 bar.",
                  f"Try a compression ratio of {max(8.5, rc - 1.0):.1f}.")
    tot, lim, lim_ok = Di_in + De_in, 0.90 * B_in, 0.93 * B_in
    if d["cycles"][0]["br"]["shroud"] < 0.8:
        return _H("shroud",
                  f"Your valves add up to {tot:.2f} in, but this bore is only {B_in:.2f} in. Above about {lim:.2f} in combined, "
                  f"they block each other's airflow. Shrink the intake or exhaust valve until the total is under {lim_ok:.2f} in.",
                  f"For example, intake {min(Di_in, lim - De_in):.2f} in with your {De_in:.2f} in exhaust.")
    if d["Zi"].max() > 0.8:
        return _H("choke",
                  f"Intake air is close to choking at high rpm (flow index {d['Zi'].max():.2f}; best is under about 0.6). "
                  f"Make the intake valve bigger. Try +0.10 in, as long as the two valves still add up to less than {lim:.2f} in.",
                  f"Try an intake valve of {min(2.50, Di_in + 0.15, lim - De_in):.2f} in.")
    if pexh_max > 1.38:
        return _H("exhaust",
                  f"Exhaust back-pressure reaches {pexh_max:.2f} atm, so the engine wastes work pushing burned gas out. "
                  f"Make the exhaust valve bigger. Try +0.05 in.",
                  f"Try an exhaust valve of {min(1.75, De_in + 0.10):.2f} in.")

    # ---------------- B. mission targets ----------------
    if mn == "Street Cruiser" and d["rpmPeakTq"] >= 3500:
        return _H("sc_tq",
                  f"Peak torque is at {d['rpmPeakTq']} rpm; Street Cruiser needs it below 3500. The camshaft sets where torque "
                  f"peaks: the Street cam peaks lowest, the Race cam highest.",
                  "Install the Street cam.")
    if mn == "Street Cruiser" and d["peakHp"] < 350 and eng == "427":
        return _H("sc_hp",
                  f"{d['peakHp']:.0f} of 350 hp. Right engine; now help it breathe and burn better: raise compression toward 12–12.5, "
                  f"use an intake valve of about 2.1 in, and let it rev to about 4750 rpm.",
                  "Try 427, Street cam, 4750 rpm, valves 2.10 / 1.70 in, compression 12.5.")
    if mn == "Street Cruiser" and d["peakHp"] < 350:
        return _H("sc_hp",
                  f"{d['peakHp']:.0f} of 350 hp. With a low-rpm Street cam, power has to come from size: use a bigger engine "
                  f"(the 427 has the most), then raise compression for extra efficiency.",
                  "Try the 427 with the Street cam, Max RPM about 4750, and compression around 12.")
    if mn == "Track Day" and d["peakHp"] < 500:
        return _H("td_hp",
                  f"{d['peakHp']:.0f} of 500 hp. More air per second means a big engine, a cam that breathes at high rpm "
                  f"(Race), a rev limit near the cam's limit, and a large intake valve (about 2.3 in).",
                  "Try the 427 with the Race cam, Max RPM about 6250, valves about 2.30 / 1.55 in.")
    if mn == "Rev King" and d["hpPerL"] < 85:
        if eng != "289":
            return _H("rk_eng",
                      f"{d['hpPerL']:.1f} of 85 hp/L. Small, short-stroke engines can rev highest without breaking. Try the 289.",
                      "Install the 289 and the Race cam.")
        return _H("rk_rev",
                  f"{d['hpPerL']:.1f} of 85 hp/L. To make more power per liter, the 289 has to rev: use the Race cam and raise "
                  f"Max RPM toward 7000–7500, staying below 7800 to avoid valve float.",
                  "Try Race cam, Max RPM 7250, valves about 2.00 / 1.60 in, compression about 10.5.")
    if mn == "All-Rounder" and d["rpmPeakTq"] >= 4500:
        return _H("ar_tq",
                  f"Peak torque is at {d['rpmPeakTq']} rpm; All-Rounder needs it below 4500. The Race cam pushes torque too high. "
                  f"The Sport cam is the middle ground.",
                  "Install the Sport cam.")
    if mn == "All-Rounder" and d["hpPerL"] < 70 and eng == "351W":
        return _H("ar_hp",
                  f"{d['hpPerL']:.1f} of 70 hp/L ({d['peakHp']:.0f} hp). You have the right engine; now make each liter work harder: "
                  f"rev close to where power peaks (around 5750 rpm with the Sport cam), use an intake valve of about 2.0 in, "
                  f"and raise compression to about 11–11.5.",
                  "Try 351W, Sport cam, 5750 rpm, valves 2.00 / 1.60 in, compression 11.5.")
    if mn == "All-Rounder" and d["hpPerL"] < 70:
        return _H("ar_hpl",
                  f"{d['hpPerL']:.1f} of 70 hp/L. The 427 would need about 490 hp to reach 70 hp/L, which it can't do with torque "
                  f"below 4500 rpm. The 289 can't reach 400 hp and stay reliable. The middle-size engine fits both.",
                  "Install the 351W with the Sport cam.")
    if mn == "All-Rounder" and d["peakHp"] < 400:
        if eng == "289":
            return _H("ar_hpl",
                      f"{d['peakHp']:.0f} of 400 hp. The 289 can't reach 400 hp and still meet the reliability and torque targets. "
                      f"The middle-size engine fits all four.",
                      "Install the 351W with the Sport cam.")
        return _H("ar_hp",
                  f"{d['peakHp']:.0f} of 400 hp. Let the engine rev close to where its power peaks (around 5750 rpm with the Sport "
                  f"cam), use an intake valve of about 2.0 in, and raise compression to about 11–11.5.",
                  "Try 351W, Sport cam, 5750 rpm, valves 2.00 / 1.60 in, compression 11.5.")
    if mission.get("criteria") and not mission["passed"] and rel["total"] < {"Street Cruiser": 85, "Track Day": 80,
                                                                              "Rev King": 80, "All-Rounder": 90}.get(mn, 0):
        need = {"Street Cruiser": 85, "Track Day": 80, "Rev King": 80, "All-Rounder": 90}[mn]
        k = min(f, key=f.get)
        return _H("m_rel",
                  f"Reliability is {rel['total']:.0f}; this mission needs {need}. Your weakest factor is {FACTOR_NAME[k]} "
                  f"({f[k]:.0f}/100): {FIX_FACTOR[k]}.",
                  {"pistonSpeed": f"Set Max RPM to {rpm_safe} rpm.", "peakPressure": f"Try a compression ratio of {max(8.5, rc - 1.0):.1f}.",
                   "valveFloat": f"Set Max RPM to {cam['Nfloat']} rpm."}[k])

    # ---------------- C. score tuning ----------------
    vals = score["values"]
    i_low = int(np.argmin(vals))
    low_name = SCORE_NAMES[i_low]
    if mission.get("passed"):
        return _H("passed",
                  f"✅ Mission complete! Your lowest score is {low_name.lower()} ({vals[i_low]:.0f}/100). Tip to raise it: "
                  f"{SCORE_TIP[low_name]}. Keep every item on the mission checklist green while you experiment.",
                  "Change one setting at a time and use Compare Runs to see which change helped.")
    if d["rpmPeakHp"] <= max_rpm - 1000:
        tgt = int(d["rpmPeakHp"] + 250)
        return _H("past_peak",
                  f"Power peaks at {d['rpmPeakHp']:.0f} rpm but you rev to {max_rpm}. The extra rpm adds no power and costs "
                  f"reliability. Set Max RPM to about {tgt}.",
                  f"Set Max RPM to {tgt} rpm.")
    if (d["rpmPeakHp"] == d["rpm"][-1] and d["hp"][-1] > 1.03 * d["hp"][-2]
            and max_rpm + 250 <= cam["Nfloat"] and rel["SpMax"] < 19):
        gain = 100 * (d["hp"][-1] / d["hp"][-2] - 1)
        return _H("climbing",
                  f"Power is still rising at {max_rpm} rpm (+{gain:.0f}% in the last 250 rpm). Raise Max RPM. This cam is safe up "
                  f"to {cam['Nfloat']} rpm.",
                  f"Try Max RPM {min(cam['Nfloat'], rpm_safe, max_rpm + 500)} rpm.")
    if d["band"] < 2000:
        return _H("band",
                  f"Strong pull only from {d['bandLo']:.0f} to {d['bandHi']:.0f} rpm ({d['band']:.0f} rpm wide; full marks at 3500). "
                  f"A milder cam widens the band; a bigger engine also helps.",
                  "Try the next milder cam (Race → Sport → Street).")
    if rc < 11 and rel["PmaxBar"] < 75:
        return _H("cr_room",
                  f"Peak pressure is only {rel['PmaxBar']:.0f} bar (limit 85), so you have room. Raise the compression ratio by "
                  f"about 1 for better efficiency and more power.",
                  f"Try a compression ratio of {min(12.5, rc + 1.0):.1f}.")
    return _H("default",
              f"Everything is within limits. Your lowest score is {low_name.lower()} ({vals[i_low]:.0f}/100). To raise it: "
              f"{SCORE_TIP[low_name]}.",
              "Change one setting at a time and use Compare Runs to see which change helped.")


def run_engine(disp_idx, cam_idx, max_rpm, Di_in, De_in, rc, mission_name=""):
    """Convenience wrapper used by the app: full dyno run plus scoring."""
    g, c = engine_specs(disp_idx, cam_idx)
    d = dyno_sweep(g, c, Di_in * IN, De_in * IN, rc, max_rpm)
    rel = reliability_score(d, c, max_rpm)
    sc = engine_score(d, rel)
    mis = mission_check(mission_name, d, rel)
    h = engine_hint(d, rel, g, c, max_rpm, Di_in, De_in, rc, mis, sc)
    return dict(geom=g, cam=c, dyno=d, rel=rel, score=sc, mission=mis, hint=h["text"], hint_key=h["key"], hint_more=h["more"],
                inp=dict(disp=disp_idx, cam=cam_idx, maxRPM=max_rpm, Di=Di_in, De=De_in, rc=rc))


# ======================================================================
# VALIDATION
# ======================================================================
def validate_cycle(g, cam, Di, De, rc, rpm):
    """Energy and mass conservation, kinematics, step convergence and the Otto limit."""
    cyc = engine_model(g, cam, Di, De, rc, rpm)
    Vc = g["VdCyl"] / (rc - 1)
    Vt, _, _ = piston_kinematics(g, rc, 0.0)
    Vb, _, _ = piston_kinematics(g, rc, 180.0)
    kin_tdc = abs(Vt - Vc) / Vc
    kin_bdc = abs(Vb - (Vc + g["VdCyl"])) / (Vc + g["VdCyl"])
    steps = [2.0, 1.0, 0.5, 0.25, 0.125]
    conv = [engine_model(g, cam, Di, De, rc, rpm, dtheta=s) for s in steps]
    imep = np.array([c["imep"] for c in conv])
    eerr = np.array([c["energy"]["relErr"] for c in conv])
    imep_change = np.abs(imep - imep[-1]) / abs(imep[-1])
    ide = engine_model(g, cam, Di, De, rc, rpm, dtheta=0.1, ideal=True)
    eta_theory = 1 - rc ** (1 - GAMMA)                                  # eta_Otto = 1 - rc^(1-gamma)
    eta_model = ide["Wclosed"] / ide["Qtot"]
    eta_real = cyc["Wclosed"] / cyc["Qtot"]
    otto_err = abs(eta_model - eta_theory) / eta_theory
    table = [
        ("Energy balance error (closed system)", f"{100 * cyc['energy']['relErr']:.2e} %", "< 0.1 %", cyc["energy"]["relErr"] < 1e-3),
        ("Mass conservation error max|PV/RT/m - 1|", f"{100 * cyc['massErr']:.2e} %", "< 0.1 %", cyc["massErr"] < 1e-3),
        ("Fuel burned at EVO (Wiebe x_b)", f"{cyc['xbEnd']:.4f}", "> 0.99", cyc["xbEnd"] > 0.99),
        ("V(TDC) = Vc error", f"{100 * kin_tdc:.1e} %", "< 1e-6 %", kin_tdc < 1e-8),
        ("V(BDC) = Vc + Vd error", f"{100 * kin_bdc:.1e} %", "< 1e-6 %", kin_bdc < 1e-8),
        ("IMEP change, step 0.5 deg vs 0.125 deg", f"{100 * imep_change[2]:.3f} %", "< 0.5 %", imep_change[2] < 5e-3),
        ("Otto limit: model vs 1 - rc^(1-g)", f"{eta_model:.4f} vs {eta_theory:.4f}", "< 1 % diff", otto_err < 0.01),
    ]
    order = np.polyfit(np.log(steps), np.log(eerr), 1)[0]
    return dict(cyc=cyc, table=table, steps=steps, energyErr=eerr, imep=imep, order=order,
                otto=dict(theory=eta_theory, model=eta_model, real=eta_real))
