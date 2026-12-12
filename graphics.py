"""Shelby V8 Dyno Lab - Plotly drawings. All geometry is built from the real engine dimensions [mm]."""
import numpy as np
import plotly.graph_objects as go
import plotly.io as pio
from plotly.subplots import make_subplots
import engine_model as E

# ======================================================================
# THEME AND COLOURS
# ======================================================================
BG, PANEL, FG, GRID = "#141414", "#0E0E0E", "#EDEDED", "#2E2E2E"
NUMFONT = "Orbitron, Rajdhani, Arial"
TXTFONT = "Rajdhani, Arial"
BLUE, ORANGE, GREEN = "#5AA9FF", "#F28C28", "#3CB371"
NAVY = BLUE
pio.templates["dynolab"] = go.layout.Template(layout=dict(
    paper_bgcolor=BG, plot_bgcolor=PANEL, font=dict(color=FG, family=TXTFONT, size=13),
    xaxis=dict(gridcolor=GRID, zerolinecolor=GRID, linecolor="#555"),
    yaxis=dict(gridcolor=GRID, zerolinecolor=GRID, linecolor="#555"),
    legend=dict(bgcolor="rgba(0,0,0,0)")))
pio.templates.default = "plotly_dark+dynolab"

COL = dict(block="#848C99", head="#6B7380", dark="#383B42", piston="#C7C9D1", rod="#5A5E66",
           gas="#C7E0FF", intake="#4D85D9", exhaust="#D96B2E", valve="#B3B3B8", cam="#4D4D57",
           hl="#FF9900", hl_edge="#D91A1A", paint="#1A3D8C", edge="#0D0D10", spring="#268C4D",
           steel="#9EA3AD", chain="#C9CCD3")


def _pick(cond, a, b):
    return a if cond else b


def temp_color(T):
    """300 K light blue -> 1500 K orange -> 3000 K bright yellow."""
    Tk = [300, 800, 1500, 2200, 3000]
    cm = np.array([[199, 224, 255], [242, 191, 140], [242, 102, 26], [255, 166, 13], [255, 242, 102]])
    T = min(max(T, Tk[0]), Tk[-1])
    rgb = [np.interp(T, Tk, cm[:, i]) for i in range(3)]
    return "rgb(%d,%d,%d)" % tuple(int(v) for v in rgb)


def _axes_dark(fig):
    fig.update_xaxes(gridcolor=GRID, zerolinecolor=GRID)
    fig.update_yaxes(gridcolor=GRID, zerolinecolor=GRID)
    return fig


# ======================================================================
# 2D V8 FRONT VIEW
# ======================================================================
def _rot(P, ph):
    ex = np.array([np.cos(np.radians(ph)), -np.sin(np.radians(ph))])
    ey = np.array([np.sin(np.radians(ph)), np.cos(np.radians(ph))])
    P = np.asarray(P, dtype=float)
    return P[:, :1] * ex + P[:, 1:2] * ey


def _circ(x, y, r, n=48):
    t = np.linspace(0, 2 * np.pi, n)
    return np.column_stack([x + r * np.cos(t), y + r * np.sin(t)])


def _thick(p, w):
    p = np.asarray(p, dtype=float)
    d = p[1] - p[0]
    n = np.array([-d[1], d[0]]) / max(np.linalg.norm(d), 1e-9) * w / 2
    return np.array([p[0] + n, p[1] + n, p[1] - n, p[0] - n])


def v8_front_figure(g, Di, De, rc, cam, hl="", height=560):
    """2D front view of the 90-degree V8. hl in {'disp','cam','rpm','intake','exhaust','cr',''}."""
    B, a, L = g["bore"] * 1000, g["stroke"] * 500, g["rod"] * 1000
    Di_mm, De_mm = Di * 1000, De * 1000
    fig = go.Figure()
    hit = lambda keys: hl in keys

    def poly(P, fill, keys=(), name="", lw=1):
        P = np.vstack([P, P[:1]])
        h = hit(keys)
        fig.add_trace(go.Scatter(x=P[:, 0], y=P[:, 1], fill="toself", mode="lines",
                                 fillcolor=_pick(h, COL["hl"], fill),
                                 line=dict(color=_pick(h, COL["hl_edge"], COL["edge"]), width=_pick(h, 3, lw)),
                                 hoverinfo="text" if name else "skip", text=name, showlegend=False))

    R = a + 0.42 * B
    poly(np.array([[-R, -0.2 * R], [R, -0.2 * R], [0.8 * R, -1.45 * R], [-0.8 * R, -1.45 * R]]), COL["paint"], name="Oil pan")
    poly(_circ(0, 0, R), COL["paint"], name="Crankcase")
    poly(_circ(0, 0, 0.16 * B), COL["dark"], ("disp", "rpm"), "Crankshaft")
    yCam = 0.95 * (L + a)
    poly(_circ(0, yCam, 0.15 * B + cam["lift"] * 8), COL["cam"], ("cam",), "Camshaft")
    ch, pl, tw = 0.38 * B, 0.38 * B + 0.28 * B, 0.09 * B
    hc = (g["VdCyl"] / (rc - 1)) / g["Ap"] * 1000
    yDeck, yHead = L + a + ch, L + a + ch + hc
    yHT = yHead + 0.55 * B
    for side, th in ((-1, 30), (1, 120)):
        ph = side * 45
        s = a * np.cos(np.radians(th)) + np.sqrt(L ** 2 - (a * np.sin(np.radians(th))) ** 2)
        cp = [a * np.sin(np.radians(th)), a * np.cos(np.radians(th))]
        poly(_rot([[-B / 2 - tw, (L - a) * 0.8], [B / 2 + tw, (L - a) * 0.8], [B / 2 + tw, yHead], [-B / 2 - tw, yHead]], ph),
             COL["paint"], ("disp",), "Cylinder bank")
        poly(_rot([[-B / 2, s + ch], [B / 2, s + ch], [B / 2, yHead], [-B / 2, yHead]], ph), COL["gas"], name="Cylinder")
        if hit(("cr",)):
            poly(_rot([[-B / 2, yDeck], [B / 2, yDeck], [B / 2, yHead], [-B / 2, yHead]], ph), COL["hl"], ("cr",), "Combustion chamber")
        poly(_rot([[-B / 2 + 1, s + ch - pl], [B / 2 - 1, s + ch - pl], [B / 2 - 1, s + ch], [-B / 2 + 1, s + ch]], ph),
             COL["piston"], ("disp", "cr"), "Piston")
        poly(_rot(_thick([cp, [0, s]], 0.11 * B), ph), COL["rod"], ("disp", "rpm"), "Connecting rod")
        poly(_rot([[-B / 2 - tw, yHead], [B / 2 + tw, yHead], [B / 2 + tw, yHT], [-B / 2 - tw, yHT]], ph), COL["head"], name="Cylinder head")
        poly(_rot([[-B / 2 - tw, yHT], [B / 2 + tw, yHT], [B / 2, yHT + 0.3 * B], [-B / 2, yHT + 0.3 * B]], ph),
             COL["paint"], ("rpm", "cam"), "Valve cover")
        xi, xe = -side * (B / 2 - Di_mm / 2 - 2), side * (B / 2 - De_mm / 2 - 2)
        poly(_rot([[xi - Di_mm / 2, yHead], [xi + Di_mm / 2, yHead], [xi + Di_mm / 2, yHead + 4], [xi - Di_mm / 2, yHead + 4]], ph),
             COL["valve"], ("intake", "cam"), "Intake valve")
        poly(_rot([[xe - De_mm / 2, yHead], [xe + De_mm / 2, yHead], [xe + De_mm / 2, yHead + 4], [xe - De_mm / 2, yHead + 4]], ph),
             COL["valve"], ("exhaust", "cam"), "Exhaust valve")
        pr = np.vstack([[0, yCam], _rot([[-side * (B / 2 + tw * 0.5), yHT + 0.1 * B]], ph)])
        fig.add_trace(go.Scatter(x=pr[:, 0], y=pr[:, 1], mode="lines", showlegend=False, hoverinfo="skip",
                                 line=dict(color=_pick(hit(("cam",)), COL["hl_edge"], COL["rod"]), width=_pick(hit(("cam",)), 4, 2))))
        p0 = _rot([[side * (B / 2 + tw), yHead + 0.25 * B]], ph)[0]
        hdr = np.array([p0, p0 + [side * 0.45 * B, -0.05 * B], p0 + [side * 0.65 * B, -0.9 * B], p0 + [side * 0.65 * B, -1.9 * B]])
        fig.add_trace(go.Scatter(x=hdr[:, 0], y=hdr[:, 1], mode="lines", showlegend=False, hoverinfo="text", text="Exhaust header",
                                 line=dict(color=_pick(hit(("exhaust",)), COL["hl"], COL["exhaust"]), width=max(6, De_mm / 4))))
    pL = _rot([[B / 2 + tw, L + a + ch + 0.2 * B]], -45)[0]
    pR = _rot([[-(B / 2 + tw), L + a + ch + 0.2 * B]], 45)[0]
    yTop = max(pL[1], pR[1]) + 0.45 * B
    wR = Di_mm * 0.55
    poly(np.array([[pL[0] - wR * 0.3, pL[1] - wR * 0.5], [pL[0] + wR * 0.4, pL[1] + wR * 0.5], [-0.35 * B, yTop], [0.35 * B, yTop],
                   [pR[0] - wR * 0.4, pR[1] + wR * 0.5], [pR[0] + wR * 0.3, pR[1] - wR * 0.5], [0, yCam + 0.3 * B]]),
         COL["intake"], ("intake",), "Intake manifold")
    poly(np.array([[-0.3 * B, yTop], [0.3 * B, yTop], [0.3 * B, yTop + 0.35 * B], [-0.3 * B, yTop + 0.35 * B]]), COL["dark"], name="Carburetor")
    t = np.linspace(0, 2 * np.pi, 48)
    poly(np.column_stack([0.75 * B * np.cos(t), yTop + 0.5 * B + 0.15 * B * np.sin(t)]), "#BFBFC7", name="Air cleaner")
    fig.add_annotation(x=0, y=yTop + 0.85 * B, text=f"<b>{g['name']}  |  {cam['short']} cam</b>", showarrow=False, font=dict(size=13, color=FG))
    xl = 0.85 * (L + a + 1.2 * B) + 0.9 * B
    fig.update_xaxes(range=[-xl, xl], visible=False)
    fig.update_yaxes(range=[-1.75 * R, yTop + 1.0 * B], visible=False, scaleanchor="x", scaleratio=1)
    fig.update_layout(height=height, margin=dict(l=0, r=0, t=10, b=0), plot_bgcolor=PANEL, paper_bgcolor=PANEL)
    return fig



def figure_to_svg(fig):
    """Convert the 2D V8 Plotly figure into a stand-alone SVG string (used by the drag-and-drop component)."""
    xr, yr = fig.layout.xaxis.range, fig.layout.yaxis.range
    W, H = xr[1] - xr[0], yr[1] - yr[0]
    tx = lambda x: x - xr[0]
    ty = lambda y: yr[1] - y
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W:.1f} {H:.1f}" width="100%" '
           f'preserveAspectRatio="xMidYMid meet" style="display:block">']
    for t in fig.data:
        if t.x is None:
            continue
        pts = " ".join(f"{tx(x):.1f},{ty(y):.1f}" for x, y in zip(t.x, t.y) if x is not None)
        lw = t.line.width or 1
        lc = t.line.color or "#000"
        title = f"<title>{t.text}</title>" if isinstance(t.text, str) and t.text else ""
        if t.fill == "toself":
            out.append(f'<polygon points="{pts}" fill="{t.fillcolor}" stroke="{lc}" stroke-width="{lw}" '
                       f'vector-effect="non-scaling-stroke" stroke-linejoin="round">{title}</polygon>')
        else:
            out.append(f'<polyline points="{pts}" fill="none" stroke="{lc}" stroke-width="{lw}" '
                       f'vector-effect="non-scaling-stroke" stroke-linejoin="round" stroke-linecap="round">{title}</polyline>')
    for an in fig.layout.annotations:
        txt = str(an.text).replace("<b>", "").replace("</b>", "")
        out.append(f'<text x="{tx(an.x):.1f}" y="{max(ty(an.y), 0.01 * H) + 0.024 * W:.1f}" fill="{FG}" font-size="{0.028 * W:.1f}" '
                   f'font-family="Arial" font-weight="bold" text-anchor="middle">{txt}</text>')
    out.append("</svg>")
    return "".join(out)


# ======================================================================
# 3D PRIMITIVES
# ======================================================================
_BOX_I = [0, 0, 4, 4, 0, 0, 2, 2, 0, 0, 1, 1]
_BOX_J = [1, 3, 5, 7, 1, 5, 3, 7, 2, 6, 3, 7]
_BOX_K = [3, 2, 7, 6, 5, 4, 7, 6, 6, 4, 7, 5]
_LIGHT = dict(ambient=0.55, diffuse=0.8, specular=0.25)


def _box_verts(T, xr, ur, wr):
    """8 box vertices, index = ix + 2*iu + 4*iw, in local (x, u, w) coordinates mapped by T."""
    return np.array([T(x, u, w) for w in wr for u in ur for x in xr])


def _box_mesh(V, color, opacity=1.0, name=""):
    return go.Mesh3d(x=V[:, 0], y=V[:, 1], z=V[:, 2], i=_BOX_I, j=_BOX_J, k=_BOX_K, color=color, opacity=opacity,
                     flatshading=True, name=name, hoverinfo="name", showscale=False, lighting=_LIGHT)


def _cyl_verts(p0, d, r, length, n=28):
    d = np.asarray(d, float) / np.linalg.norm(d)
    n1 = np.cross(d, [0, 0, 1]) if abs(d[2]) < 0.9 else np.cross(d, [1, 0, 0])
    n1 = n1 / np.linalg.norm(n1)
    n2 = np.cross(d, n1)
    t = np.linspace(0, 2 * np.pi, n, endpoint=False)
    ring = r * (np.outer(np.cos(t), n1) + np.outer(np.sin(t), n2))
    p0 = np.asarray(p0, float)
    return np.vstack([p0 + ring, p0 + length * d + ring, p0, p0 + length * d])


_FACE_CACHE = {}


def _ring_faces(n):
    """Faces for [ring0 (n), ring1 (n), centre0, centre1] vertex layout."""
    if n not in _FACE_CACHE:
        I, J, K = [], [], []
        for a in range(n):
            b = (a + 1) % n
            I += [a, b, 2 * n, n + a]
            J += [b, n + b, b, n + b]
            K += [n + a, n + a, a, 2 * n + 1]
        _FACE_CACHE[n] = (I, J, K)
    return _FACE_CACHE[n]


def _ring_mesh(V, color, opacity=1.0, name="", flat=False):
    n = (len(V) - 2) // 2
    I, J, K = _ring_faces(n)
    return go.Mesh3d(x=V[:, 0], y=V[:, 1], z=V[:, 2], i=I, j=J, k=K, color=color, opacity=opacity,
                     flatshading=flat, name=name, hoverinfo="name", showscale=False, lighting=_LIGHT)


_cyl_mesh = _ring_mesh


def _merge(Vs, faces):
    """Concatenate several meshes that share one face pattern into one vertex array and face list."""
    V = np.vstack(Vs)
    I, J, K = [], [], []
    off = 0
    for Vk in Vs:
        I += [i + off for i in faces[0]]
        J += [j + off for j in faces[1]]
        K += [k + off for k in faces[2]]
        off += len(Vk)
    return V, (I, J, K)


def _lines(segs):
    """List of polylines -> x, y, z with None separators."""
    x, y, z = [], [], []
    for s in segs:
        for p in s:
            x.append(p[0]); y.append(p[1]); z.append(p[2])
        x.append(None); y.append(None); z.append(None)
    return x, y, z


def _shift(tr, v):
    """Translate a Mesh3d or Scatter3d trace by vector v (used for the exploded view)."""
    if v is None or not np.any(v):
        return tr
    f = lambda arr, d: [None if a is None else a + d for a in arr]
    tr.update(x=f(tr.x, v[0]), y=f(tr.y, v[1]), z=f(tr.z, v[2]))
    return tr


def _scene(eye=(1.6, -1.3, 0.7), bg=PANEL):
    ax = dict(visible=False, showbackground=False)
    return dict(aspectmode="data", xaxis=ax, yaxis=ax, zaxis=ax, bgcolor=bg,
                camera=dict(eye=dict(x=eye[0], y=eye[1], z=eye[2])))


# ======================================================================
# 3D V8 ENGINE (static, moving or exploded)
# ======================================================================
FIRE_PIN = [0, 90, 270, 180]           # [deg] crank-pin phase of the four throws (cross-plane crank)


class V8Geom:
    def __init__(self, g, Di, De, rc, cam):
        self.g, self.cam = g, cam
        self.B, self.a, self.L = g["bore"] * 1000, g["stroke"] * 500, g["rod"] * 1000
        self.Di, self.De = Di * 1000, De * 1000
        self.bs = (4.63 if g["bore"] > 0.105 else 4.38) * 25.4               # [mm] bore spacing
        self.tw, self.ch = 0.09 * self.B, 0.38 * self.B
        self.pl = self.ch + 0.28 * self.B
        self.hc = (g["VdCyl"] / (rc - 1)) / g["Ap"] * 1000
        self.H, self.Hh = self.L + self.a + self.ch, 0.55 * self.B
        self.xs = (np.arange(1, 5) - 2.5) * self.bs
        self.xL = 2 * self.bs + 0.6 * self.B
        self.R = self.a + 0.42 * self.B
        self.zWP = 0.62 * (self.L + self.a)

    def bank(self, side):
        ph = np.radians(side * 45)
        ew = np.array([0, np.sin(ph), np.cos(ph)])
        eu = np.array([0, np.cos(ph), -np.sin(ph)])
        return ew, eu, (lambda x, u, w: x * np.array([1, 0, 0]) + u * eu + w * ew)

    def moving(self, theta):
        """Moving parts at crank angle theta [deg]: pistons per bank, rods per bank, crank throws."""
        B, a, L = self.B, self.a, self.L
        out = {}
        throws = []
        for k in range(4):
            al = np.radians(theta + FIRE_PIN[k])
            throws.append([[self.xs[k], 0, 0], [self.xs[k], a * np.sin(al), a * np.cos(al)]])
        out["throws"] = throws
        for side in (-1, 1):
            ew, eu, T = self.bank(side)
            Vs, rods = [], []
            for k in range(4):
                al = np.radians(theta + FIRE_PIN[k])
                be = al - np.radians(side * 45)
                s = a * np.cos(be) + np.sqrt(L ** 2 - (a * np.sin(be)) ** 2)
                Vs.append(_cyl_verts(T(self.xs[k], 0, s + self.ch - self.pl), ew, B / 2 - 1, self.pl, n=20))
                cp = np.array([self.xs[k] + side * 0.12 * B, a * np.sin(al), a * np.cos(al)])
                rods.append([cp, T(self.xs[k] + side * 0.12 * B, 0, s)])
            out[f"pistons{side}"] = _merge(Vs, _ring_faces(20))
            out[f"rods{side}"] = rods
        return out


MAT = {"paint": dict(ambient=0.42, diffuse=0.75, specular=0.75, roughness=0.32, fresnel=0.35),
       "chrome": dict(ambient=0.32, diffuse=0.45, specular=1.9, roughness=0.05, fresnel=1.6),
       "alu": dict(ambient=0.48, diffuse=0.7, specular=1.0, roughness=0.22, fresnel=0.5),
       "metal": dict(ambient=0.42, diffuse=0.75, specular=1.1, roughness=0.2, fresnel=0.6),
       "rubber": dict(ambient=0.4, diffuse=0.6, specular=0.1, roughness=0.9, fresnel=0.1)}
LIGHTPOS = dict(x=-30000, y=-50000, z=80000)


def _mat(tr, m):
    tr.update(lighting=MAT[m], lightposition=LIGHTPOS)
    return tr


def _hull2(P):
    """Convex hull of 2D points (monotone chain), closed."""
    P = sorted(map(tuple, P))
    cross = lambda o, a, b: (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    lo, up = [], []
    for p in P:
        while len(lo) >= 2 and cross(lo[-2], lo[-1], p) <= 0:
            lo.pop()
        lo.append(p)
    for p in reversed(P):
        while len(up) >= 2 and cross(up[-2], up[-1], p) <= 0:
            up.pop()
        up.append(p)
    h = lo[:-1] + up[:-1]
    return h + [h[0]]


def _fan_mesh(G, theta):
    """Four fan blades turning about the x axis at the front of the engine."""
    B, xF, zF = G.B, -G.xL - 0.62 * G.B, G.zWP
    Vs = []
    for k in range(4):
        ang = np.radians(theta + 90 * k)
        er, et = np.array([0, np.sin(ang), np.cos(ang)]), np.array([0, np.cos(ang), -np.sin(ang)])
        T = lambda x, u, w, er=er, et=et: np.array([xF + x, 0, zF]) + u * et + w * er
        Vs.append(_box_verts(T, [-0.03 * B, 0.03 * B], [-0.15 * B, 0.15 * B], [0.15 * B, 0.95 * B]))
    return _merge(Vs, (_BOX_I, _BOX_J, _BOX_K))


def _damper_mark(G, theta):
    B, x = G.B, -G.xL - 0.26 * G.B
    tr = np.radians(theta)
    return [[[x, 0, 0], [x, 0.62 * B * np.sin(tr), 0.62 * B * np.cos(tr)]]]


def _engine_parts(G, hl="", theta=0.0, xray=False):
    """List of parts: dict(name, trace, ex = explode direction [mm], moving key or None)."""
    B, a, L, xL, R = G.B, G.a, G.L, G.xL, G.R
    H, hc, Hh, tw = G.H, G.hc, G.Hh, G.tw
    cam = G.cam
    hit = lambda keys: hl in keys
    col = lambda base, keys: COL["hl"] if hit(keys) else base
    op_block = 0.08 if xray else 0.3
    I3 = lambda x, y, z: np.array([x, y, z])
    P = []

    def add(name, tr, ex=(0, 0, 0), mv=None, m=None):
        if m and isinstance(tr, go.Mesh3d):
            _mat(tr, m)
        P.append(dict(name=name, trace=tr, ex=np.array(ex, float), mv=mv))

    def line3(name, segs, color, width, ex, mv=None, mode="lines", **kw):
        x, y, z = _lines(segs)
        add(name, go.Scatter3d(x=x, y=y, z=z, mode=mode, name=name, hoverinfo="name", showlegend=False,
                               line=dict(color=color, width=width), **kw), ex, mv)

    zV = 0.95 * (L + a)
    zTop = (H + hc + Hh) * np.cos(np.radians(45)) + (B / 2 + tw) * np.sin(np.radians(45))
    wI = (H + hc + 0.5 * Hh) * np.sin(np.radians(45)) - (B / 2 + tw) * np.cos(np.radians(45))
    zWP = G.zWP
    xBelt = -xL - 0.16 * B

    # ---------------- bottom end ----------------
    add("Crankshaft", _cyl_mesh(_cyl_verts([-xL, 0, 0], [1, 0, 0], 0.16 * B, 2 * xL), col(COL["dark"], ("rpm", "disp")), name="Crankshaft"),
        (0, 0, -1.3 * B), m="metal")
    add("Damper pulley", _cyl_mesh(_cyl_verts([-xL - 0.25 * B, 0, 0], [1, 0, 0], 0.65 * B, 0.18 * B), col("#BFC3CB", ("rpm",)), name="Damper pulley"),
        (-1.4 * B, 0, -1.3 * B), m="chrome")
    add("Oil pan", _box_mesh(_box_verts(I3, [-xL + 0.2 * B, xL - 0.2 * B], [-0.9 * R, 0.9 * R], [-1.45 * R, -0.15 * R]), COL["paint"], name="Oil pan"),
        (0, 0, -3.0 * B), m="paint")
    add("Engine block", _box_mesh(_box_verts(I3, [-xL + 0.3 * B, xL - 0.3 * B], [-1.05 * R, 1.05 * R], [-0.15 * R, 0.55 * (L + a)]),
                                  col(COL["paint"], ("disp",)), op_block + 0.12, "Engine block"), m="paint")
    add("Camshaft", _cyl_mesh(_cyl_verts([-xL, 0, zV], [1, 0, 0], 0.12 * B + cam["lift"] * 6, 2 * xL), col(COL["cam"], ("cam",)), name="Camshaft"),
        (-4.8 * B, 0, 1.0 * B), m="metal")
    add("Bell housing", _cyl_mesh(_cyl_verts([xL - 0.3 * B, 0, 0.1 * R], [1, 0, 0], 1.05 * R, 0.55 * B, n=36), "#8E959F", name="Bell housing"),
        (3.8 * B, 0, 0), m="alu")
    add("Oil filter", _cyl_mesh(_cyl_verts([-0.25 * xL, -0.95 * R, 0.05 * R], [0, -1, 0], 0.3 * B, 0.6 * B), "#2457A6", name="Oil filter"),
        (0, -2.4 * B, -0.8 * B), m="paint")
    add("Starter", _cyl_mesh(_cyl_verts([0.45 * xL, 0.98 * R, -0.25 * R], [1, 0, 0], 0.28 * B, 0.9 * B), "#3A3D44", name="Starter"),
        (0, 2.6 * B, -1.2 * B), m="metal")

    # ---------------- front accessories ----------------
    add("Water pump", _cyl_mesh(_cyl_verts([-xL + 0.05 * B, 0, zWP], [-1, 0, 0], 0.34 * B, 0.16 * B), "#9AA1AA", name="Water pump"),
        (-3.0 * B, 0, 0.9 * B), m="alu")
    add("Water pump", _cyl_mesh(_cyl_verts([xBelt + 0.05 * B, 0, zWP], [-1, 0, 0], 0.42 * B, 0.1 * B), "#BFC3CB", name="Water pump pulley"),
        (-3.0 * B, 0, 0.9 * B), m="chrome")
    add("Fan", _cyl_mesh(_cyl_verts([xBelt - 0.05 * B, 0, zWP], [-1, 0, 0], 0.18 * B, 0.45 * B), "#2E3035", name="Fan clutch"),
        (-4.6 * B, 0, 1.5 * B), m="metal")
    V, F = _fan_mesh(G, theta)
    add("Fan", go.Mesh3d(x=V[:, 0], y=V[:, 1], z=V[:, 2], i=F[0], j=F[1], k=F[2], color=col("#3A3D44", ("rpm",)), name="Fan",
                         hoverinfo="name", showscale=False, flatshading=True), (-4.6 * B, 0, 1.5 * B), "fan", m="metal")
    ya, za = -0.78 * R, 0.78 * (L + a)
    add("Alternator", _cyl_mesh(_cyl_verts([-xL + 0.55 * B, ya, za], [-1, 0, 0], 0.4 * B, 0.65 * B, n=32), "#C9CDD4", name="Alternator"),
        (-2.6 * B, -2.4 * B, 0.4 * B), m="alu")
    add("Alternator", _cyl_mesh(_cyl_verts([xBelt + 0.05 * B, ya, za], [-1, 0, 0], 0.18 * B, 0.1 * B), "#7D828A", name="Alternator pulley"),
        (-2.6 * B, -2.4 * B, 0.4 * B), m="metal")
    t = np.linspace(0, 2 * np.pi, 40, endpoint=False)
    pts = [(yc + r_ * np.cos(q), zc + r_ * np.sin(q)) for (yc, zc, r_) in ((0, 0, 0.66 * B), (0, zWP, 0.43 * B), (ya, za, 0.19 * B)) for q in t]
    hull = _hull2(pts)
    line3("Drive belt", [[[xBelt, y_, z_] for y_, z_ in hull]], "#141414", 7, (-2.2 * B, 0, 0.3 * B))
    line3("Damper pulley", _damper_mark(G, theta), "#FFD166", 4, (-1.4 * B, 0, -1.3 * B), mv="mark")

    # ---------------- heads, covers, plugs, headers ----------------
    plugs_tip = []
    for side in (-1, 1):
        ew, eu, T = G.bank(side)
        add("Engine block", _box_mesh(_box_verts(T, [-xL + 0.3 * B, xL - 0.3 * B], [-B / 2 - tw, B / 2 + tw], [(L - a) * 0.8, H + hc]),
                                      col(COL["paint"], ("disp",)), op_block, "Cylinder bank"), m="paint")
        add("Cylinder head", _box_mesh(_box_verts(T, [-xL + 0.3 * B, xL - 0.3 * B], [-B / 2 - tw, B / 2 + tw], [H + hc, H + hc + Hh]),
                                       col("#8C939E", ("cr", "intake", "exhaust")), 0.3 if xray else 1.0, "Cylinder head"), 3.2 * B * ew, m="alu")
        wC0, wC1 = H + hc + Hh, H + hc + Hh + 0.3 * B
        add("Valve cover", _box_mesh(_box_verts(T, [-xL + 0.4 * B, xL - 0.4 * B], [-B / 2, B / 2], [wC0, wC1]),
                                     col("#B9BFC8", ("cam", "rpm")), 0.25 if xray else 1.0, "Valve cover"), 5.0 * B * ew, m="chrome")
        ribs = [[T(-xL + 0.7 * B, u, wC1 + 1), T(xL - 0.7 * B, u, wC1 + 1)] for u in np.linspace(-0.32 * B, 0.32 * B, 6)]
        line3("Valve cover", ribs, "#E6E9EE", 3, 5.0 * B * ew)
        bolts = [[T(x_, u, wC1 + 1)] for x_ in np.linspace(-xL + 0.55 * B, xL - 0.55 * B, 5) for u in (-0.44 * B, 0.44 * B)]
        x_, y_, z_ = _lines(bolts)
        add("Valve cover", go.Scatter3d(x=x_, y=y_, z=z_, mode="markers", marker=dict(size=3, color="#F2F2F2"), name="Valve cover bolts",
                                        hoverinfo="name", showlegend=False), 5.0 * B * ew)
        Vs = []
        for k in range(4):
            p0 = T(G.xs[k] + 0.25 * B, side * (B / 2 + tw), H + hc + 0.55 * Hh)
            Vs.append(_cyl_verts(p0, side * eu, 0.07 * B, 0.32 * B, n=12))
            plugs_tip.append((side, p0 + side * eu * 0.32 * B))
        V, F = _merge(Vs, _ring_faces(12))
        add("Spark plugs", go.Mesh3d(x=V[:, 0], y=V[:, 1], z=V[:, 2], i=F[0], j=F[1], k=F[2], color="#EDEDED", name="Spark plugs",
                                     hoverinfo="name", showscale=False), 3.2 * B * ew + side * eu * 0.8 * B, m="alu")
        # exhaust headers: 4 primaries into one collector per bank
        Pc = np.array([0.1 * xL, side * (R + 0.75 * B), -0.55 * R])
        segs = []
        for k in range(4):
            q0 = T(G.xs[k], side * (B / 2 + tw), H + hc + 0.3 * Hh)
            out = np.array([0, side, 0])
            segs.append([q0, q0 + 0.35 * B * out, q0 + 0.65 * B * out + [0, 0, -0.7 * B],
                         0.5 * (q0 + 0.65 * B * out + [0, 0, -0.7 * B]) + 0.5 * Pc, Pc])
        hex_ = 3.2 * B * ew + side * np.array([0, 2.2 * B, 0])
        line3("Exhaust header", segs, col("#D9772E", ("exhaust",)), max(8, G.De / 4), hex_)
        add("Exhaust header", _cyl_mesh(_cyl_verts(Pc, [1, 0, 0], 0.24 * B, 0.85 * xL + 0.6 * B), col("#B5652A", ("exhaust",)),
                                        name="Header collector"), hex_, m="metal")
        # intake runners (blue) from the manifold to the inner ports
        run = [[np.array([G.xs[k], -side * 0.55 * wI, zTop - 0.05 * B]), T(G.xs[k], -side * (B / 2 + tw), H + hc + 0.55 * Hh)] for k in range(4)]
        line3("Intake manifold", run, col("#3F78C8", ("intake",)), 14, (0, 0, 4.5 * B))

    # ---------------- top of engine ----------------
    add("Intake manifold", _box_mesh(_box_verts(I3, [-xL + 0.5 * B, xL - 0.5 * B], [-wI, wI], [zV + 0.2 * B, zTop + 0.25 * B]),
                                     col(COL["intake"], ("intake",)), 0.3 if xray else 1.0, "Intake manifold"), (0, 0, 4.5 * B), m="alu")
    add("Carburetor", _box_mesh(_box_verts(I3, [-0.38 * B, 0.38 * B], [-0.38 * B, 0.38 * B], [zTop + 0.25 * B, zTop + 0.62 * B]),
                                col("#4A4E57", ("intake",)), name="Carburetor"), (0, 0, 6.0 * B), m="metal")
    add("Air cleaner", _cyl_mesh(_cyl_verts([0, 0, zTop + 0.62 * B], [0, 0, 1], 0.95 * B, 0.28 * B, n=48), "#D6DAE0", name="Air cleaner"),
        (0, 0, 7.4 * B), m="chrome")
    add("Air cleaner", _cyl_mesh(_cyl_verts([0, 0, zTop + 0.9 * B], [0, 0, 1], 0.12 * B, 0.08 * B, n=6), "#F2F2F2", name="Wing nut"),
        (0, 0, 7.4 * B), m="chrome")
    xD = xL - 0.45 * B
    add("Distributor", _cyl_mesh(_cyl_verts([xD, 0, zV], [0, 0, 1], 0.17 * B, zTop + 0.2 * B - zV), "#7D828A", name="Distributor"),
        (2.2 * B, 0, 4.2 * B), m="metal")
    zC = zTop + 0.2 * B
    add("Distributor", _cyl_mesh(_cyl_verts([xD, 0, zC], [0, 0, 1], 0.3 * B, 0.28 * B), "#1B1B1E", name="Distributor cap"),
        (2.2 * B, 0, 4.2 * B), m="rubber")
    wires = []
    for i, (side, tip) in enumerate(plugs_tip):
        q = np.radians(45 * i)
        c0 = np.array([xD + 0.22 * B * np.cos(q), 0.22 * B * np.sin(q), zC + 0.28 * B])
        mid = 0.5 * (c0 + tip) + [0, 0, 0.9 * B]
        wires.append([c0, mid, tip])
    line3("Spark plug wires", wires, "#C62828", 4, (2.2 * B, 0, 4.2 * B))

    # ---------------- moving internals ----------------
    mv = G.moving(theta)
    for side in (-1, 1):
        ew, _, _ = G.bank(side)
        V, F = mv[f"pistons{side}"]
        add("Pistons", go.Mesh3d(x=V[:, 0], y=V[:, 1], z=V[:, 2], i=F[0], j=F[1], k=F[2], color=col(COL["piston"], ("disp", "cr")),
                                 name="Pistons", hoverinfo="name", showscale=False), 1.7 * B * ew, f"pistons{side}", m="alu")
        x, y, z = _lines(mv[f"rods{side}"])
        add("Connecting rods", go.Scatter3d(x=x, y=y, z=z, mode="lines", name="Connecting rods", hoverinfo="name", showlegend=False,
                                            line=dict(color=col(COL["steel"], ("disp", "rpm")), width=7)), 1.7 * B * ew, f"rods{side}")
    x, y, z = _lines(mv["throws"])
    add("Crankshaft", go.Scatter3d(x=x, y=y, z=z, mode="lines", name="Crank throws", hoverinfo="name", showlegend=False,
                                   line=dict(color=col("#2B2D33", ("rpm", "disp")), width=12)), (0, 0, -1.3 * B), "throws")
    return P


def _moving_update(G, theta):
    """Frame data for every moving engine trace, keyed like the parts' 'mv' field."""
    mv = G.moving(theta)
    out = {}
    for side in (-1, 1):
        V, _ = mv[f"pistons{side}"]
        out[f"pistons{side}"] = dict(type="mesh3d", x=V[:, 0], y=V[:, 1], z=V[:, 2])
        x, y, z = _lines(mv[f"rods{side}"])
        out[f"rods{side}"] = dict(type="scatter3d", x=x, y=y, z=z)
    x, y, z = _lines(mv["throws"])
    out["throws"] = dict(type="scatter3d", x=x, y=y, z=z)
    V, _ = _fan_mesh(G, theta)
    out["fan"] = dict(type="mesh3d", x=V[:, 0], y=V[:, 1], z=V[:, 2])
    x, y, z = _lines(_damper_mark(G, theta))
    out["mark"] = dict(type="scatter3d", x=x, y=y, z=z)
    return out


def engine_3d_figure(g, Di, De, rc, cam, hl="", height=520, theta=30.0):
    G = V8Geom(g, Di, De, rc, cam)
    fig = go.Figure([p["trace"] for p in _engine_parts(G, hl, theta)])
    fig.update_layout(height=height, margin=dict(l=0, r=0, t=0, b=0), scene=_scene(eye=(-1.25, -1.3, 0.6)),
                      paper_bgcolor=PANEL, showlegend=False)
    return fig


def exploded_figure(g, Di, De, rc, cam, explode=1.0, height=680):
    """Exploded view: every part pushed out along its own direction, with labels."""
    G = V8Geom(g, Di, De, rc, cam)
    parts = _engine_parts(G, "", 30.0)
    fig = go.Figure()
    labels = {}
    for p in parts:
        tr = _shift(p["trace"], explode * p["ex"])
        fig.add_trace(tr)
        if p["name"] not in labels:
            xs = np.array([v for v in tr.x if v is not None], float)
            ys = np.array([v for v in tr.y if v is not None], float)
            zs = np.array([v for v in tr.z if v is not None], float)
            zl = zs.mean() if isinstance(tr, go.Scatter3d) else zs.max() + 0.25 * G.B
            labels[p["name"]] = (xs.mean(), ys.mean() + (0.6 * G.B if p["name"] == "Connecting rods" else 0), zl)
    if explode > 0.05:
        L = list(labels.items())
        fig.add_trace(go.Scatter3d(x=[v[0] for _, v in L], y=[v[1] for _, v in L], z=[v[2] for _, v in L], mode="text",
                                   text=[f"<b>{k}</b>" for k, _ in L], textfont=dict(color="#FFD166", size=12),
                                   hoverinfo="skip", showlegend=False))
    fig.update_layout(height=height, margin=dict(l=0, r=0, t=0, b=0), scene=_scene(eye=(1.15, -1.15, 0.4)),
                      paper_bgcolor=PANEL, showlegend=False)
    return fig


# ======================================================================
# DYNO & SCORE: MOVING ENGINE + DYNO CURVES
# ======================================================================
def _gauge(value, lo, hi, title, color, suffix="", steps=None, threshold=None, tick=None, ticktext=None, fmt=",.0f"):
    g = dict(axis=dict(range=[lo, hi], tickcolor="#777", tickfont=dict(size=10, color="#AAA"), tickwidth=1),
             bar=dict(color=color, thickness=0.32), bgcolor="#101010", borderwidth=1, bordercolor="#3A3A3A",
             steps=steps or [])
    if tick is not None:
        g["axis"].update(tickvals=tick, ticktext=ticktext)
    if threshold is not None:
        g["threshold"] = dict(line=dict(color="#FFFFFF", width=3), thickness=0.85, value=threshold)
    return go.Indicator(mode="gauge+number", value=value, gauge=g,
                        number=dict(suffix=suffix, valueformat=fmt, font=dict(family=NUMFONT, size=26, color=FG)),
                        title=dict(text=title, font=dict(family=NUMFONT, size=12, color="#BBBBBB")))


def dyno_engine_figure(g, Di, De, rc, cam, d, max_rpm, sub=5, height=720):
    """Race-dashboard dyno: x-ray V8 turning over (left), power/torque traced out (top right),
    live tachometer, power and torque gauges (bottom right), all driven by the same animation frames."""
    G = V8Geom(g, Di, De, rc, cam)
    rpm, hp, tq = np.asarray(d["rpm"], float), np.asarray(d["hp"]), np.asarray(d["lbft"])
    fig = make_subplots(rows=2, cols=4, column_widths=[0.42, 0.195, 0.195, 0.19], row_heights=[0.6, 0.4],
                        horizontal_spacing=0.03, vertical_spacing=0.12,
                        specs=[[{"type": "scene", "rowspan": 2}, {"secondary_y": True, "colspan": 3}, None, None],
                               [None, {"type": "indicator"}, {"type": "indicator"}, {"type": "indicator"}]])
    parts = _engine_parts(G, "", 0.0, xray=True)
    mv_keys, mv_idx = [], []
    for p in parts:
        fig.add_trace(p["trace"], row=1, col=1)
        if p["mv"]:
            mv_keys.append(p["mv"]); mv_idx.append(len(fig.data) - 1)
    fig.add_trace(go.Scatter(x=rpm, y=hp, mode="lines", line=dict(color=BLUE, width=1, dash="dot"), opacity=0.35,
                             hoverinfo="skip", showlegend=False), row=1, col=2, secondary_y=False)
    fig.add_trace(go.Scatter(x=rpm, y=tq, mode="lines", line=dict(color=ORANGE, width=1, dash="dot"), opacity=0.35,
                             hoverinfo="skip", showlegend=False), row=1, col=2, secondary_y=True)
    full = lambda arr: list(arr) + [None]
    fig.add_trace(go.Scatter(x=full(rpm), y=full(hp), mode="lines+markers", name="Power (hp)", line=dict(color=BLUE, width=3, shape="spline"),
                             marker=dict(size=5), fill="tozeroy", fillcolor="rgba(90,169,255,0.10)"), row=1, col=2, secondary_y=False)
    fig.add_trace(go.Scatter(x=full(rpm), y=full(tq), mode="lines+markers", name="Torque (lb-ft)", line=dict(color=ORANGE, width=3, shape="spline"),
                             marker=dict(size=5)), row=1, col=2, secondary_y=True)
    i_hp, i_tq = len(fig.data) - 2, len(fig.data) - 1
    fig.add_trace(go.Scatter(x=[rpm[-1]], y=[hp[-1]], mode="markers", marker=dict(color="white", size=12, line=dict(color=BLUE, width=3)),
                             showlegend=False, hoverinfo="skip"), row=1, col=2, secondary_y=False)
    fig.add_trace(go.Scatter(x=[rpm[-1]], y=[tq[-1]], mode="markers", marker=dict(color="white", size=12, line=dict(color=ORANGE, width=3)),
                             showlegend=False, hoverinfo="skip"), row=1, col=2, secondary_y=True)
    i_m1, i_m2 = len(fig.data) - 2, len(fig.data) - 1

    top = 8000
    Nf = cam["Nfloat"]
    fig.add_trace(_gauge(rpm[-1], 0, top, "TACHOMETER  rpm", ORANGE, tick=list(range(0, top + 1, 1000)),
                         ticktext=[str(k) for k in range(0, 9)],
                         steps=[dict(range=[0, Nf], color="#1A1A1A"), dict(range=[Nf, top], color="#5A1414")], threshold=max_rpm),
                  row=2, col=2)
    hmax = max(600.0, float(np.ceil(hp.max() * 1.15 / 50) * 50))
    tmax = max(600.0, float(np.ceil(tq.max() * 1.15 / 50) * 50))
    fig.add_trace(_gauge(hp[-1], 0, hmax, "POWER  hp", BLUE, threshold=float(hp.max())), row=2, col=3)
    fig.add_trace(_gauge(tq[-1], 0, tmax, "TORQUE  lb-ft", ORANGE, threshold=float(tq.max())), row=2, col=4)
    i_g = [len(fig.data) - 3, len(fig.data) - 2, len(fig.data) - 1]

    frames = []
    theta = 0.0
    n = len(rpm)
    trace_ids = mv_idx + [i_hp, i_tq, i_m1, i_m2] + i_g
    for i in range(n - 1):
        for s_ in range(sub):
            f = s_ / sub
            r = rpm[i] + f * (rpm[i + 1] - rpm[i])
            h = hp[i] + f * (hp[i + 1] - hp[i])
            t = tq[i] + f * (tq[i + 1] - tq[i])
            theta = (theta + 20 + 50 * r / rpm[-1]) % 720
            upd = _moving_update(G, theta)
            data = [upd[k] for k in mv_keys]
            pad = [None] * (n - i - 1)
            xs, hs, ts = list(rpm[:i + 1]) + [r] + pad, list(hp[:i + 1]) + [h] + pad, list(tq[:i + 1]) + [t] + pad
            data += [dict(type="scatter", x=xs, y=hs), dict(type="scatter", x=xs, y=ts),
                     dict(type="scatter", x=[r], y=[h]), dict(type="scatter", x=[r], y=[t]),
                     dict(type="indicator", value=r), dict(type="indicator", value=h), dict(type="indicator", value=t)]
            frames.append(go.Frame(data=data, traces=trace_ids, name=f"f{len(frames)}",
                                   layout=dict(title_text=f"<b>DYNO PULL</b>   {r:5.0f} rpm   ·   {h:4.0f} hp   ·   {t:4.0f} lb-ft")))
    upd = _moving_update(G, theta + 40)
    data = [upd[k] for k in mv_keys]
    data += [dict(type="scatter", x=full(rpm), y=full(hp)), dict(type="scatter", x=full(rpm), y=full(tq)),
             dict(type="scatter", x=[rpm[-1]], y=[hp[-1]]), dict(type="scatter", x=[rpm[-1]], y=[tq[-1]]),
             dict(type="indicator", value=rpm[-1]), dict(type="indicator", value=float(hp.max())), dict(type="indicator", value=float(tq.max()))]
    done = (f"<b>PULL COMPLETE</b>   peak {d['peakHp']:.0f} hp @ {d['rpmPeakHp']:.0f} rpm   ·   "
            f"peak {d['peakTq']:.0f} lb-ft @ {d['rpmPeakTq']:.0f} rpm")
    frames.append(go.Frame(data=data, traces=trace_ids, name="end", layout=dict(title_text=done)))
    fig.frames = frames
    run = dict(label="▶  RUN DYNO PULL", method="animate",
               args=[[f.name for f in frames], dict(frame=dict(duration=70, redraw=True), transition=dict(duration=0), mode="immediate")])
    stop = dict(label="❚❚", method="animate", args=[[None], dict(frame=dict(duration=0, redraw=False), mode="immediate")])
    fig.update_layout(
        height=height, margin=dict(l=10, r=10, t=70, b=10), paper_bgcolor=BG, plot_bgcolor=PANEL,
        title=dict(text=done, x=0.01, y=0.975, font=dict(size=16, family=NUMFONT)),
        scene=_scene(eye=(-1.2, -1.25, 0.55)),
        legend=dict(orientation="h", x=0.44, y=1.04, font=dict(size=12)),
        updatemenus=[dict(type="buttons", direction="left", x=1.0, y=1.11, xanchor="right", yanchor="top", showactive=False,
                          buttons=[run, stop], bgcolor="#F28C28", font=dict(color="#111", size=13, family=NUMFONT),
                          bordercolor="#F28C28", pad=dict(l=10, r=10, t=6, b=6))])
    fig.update_xaxes(title_text="Engine speed (rpm)", range=[rpm[0] - 150, rpm[-1] + 150], row=1, col=2)
    fig.update_yaxes(title_text="Power (hp)", range=[0, hp.max() * 1.15], secondary_y=False, row=1, col=2)
    fig.update_yaxes(title_text="Torque (lb-ft)", range=[0, tq.max() * 1.15], dtick=100, secondary_y=True, showgrid=False, row=1, col=2)
    return _axes_dark(fig)


def score_gauges(sc, d, rel, targets=None, height=250):
    """Row of dashboard gauges: overall score plus the four things it is built from."""
    targets = targets or {}
    grade_col = {"A": "#3CB371", "B": "#7FC97F", "C": "#F2C14E", "D": "#F28C28", "F": "#E04848"}[sc["grade"]]
    fig = make_subplots(rows=1, cols=5, specs=[[{"type": "indicator"}] * 5], horizontal_spacing=0.05)
    band = [dict(range=[0, 40], color="#3A1515"), dict(range=[40, 55], color="#3A2A15"), dict(range=[55, 70], color="#3A3515"),
            dict(range=[70, 85], color="#1E3320"), dict(range=[85, 100], color="#173A22")]
    fig.add_trace(_gauge(sc["total"], 0, 100, f"SCORE  ·  GRADE {sc['grade']}", grade_col, steps=band, fmt=".1f"), row=1, col=1)
    fig.add_trace(_gauge(d["peakHp"], 0, max(600, d["peakHp"] * 1.1), "PEAK POWER  hp", BLUE, threshold=targets.get("hp")), row=1, col=2)
    fig.add_trace(_gauge(d["peakTq"], 0, max(600, d["peakTq"] * 1.1), "PEAK TORQUE  lb-ft", ORANGE), row=1, col=3)
    fig.add_trace(_gauge(rel["total"], 0, 100, "RELIABILITY", GREEN, threshold=targets.get("rel"),
                         steps=[dict(range=[0, 30], color="#3A1515"), dict(range=[30, 80], color="#2A2A2A")]), row=1, col=4)
    fig.add_trace(_gauge(100 * d["peakBTE"], 20, 40, "BRAKE EFFICIENCY  %", "#C39BD3", fmt=".1f"), row=1, col=5)
    fig.update_layout(height=height, margin=dict(l=20, r=20, t=40, b=0), paper_bgcolor=BG)
    return fig


# ======================================================================
# SINGLE CYLINDER: PISTON, VALVES, CAMS, TIMING CHAIN
# ======================================================================
def _slab(p1, p2, w, t):
    """Box of width w (in the y-z plane) and thickness t (along x) from p1 to p2."""
    d = p2 - p1
    d = d / max(np.linalg.norm(d), 1e-9)
    n1 = np.cross(d, [1, 0, 0])
    n1 = n1 / np.linalg.norm(n1) * w / 2 if np.linalg.norm(n1) > 1e-9 else np.array([0, w / 2, 0])
    n2 = np.array([t / 2, 0, 0])
    return np.array([pw + su * n1 + sx * n2 for pw in (p1, p2) for su in (-1, 1) for sx in (-1, 1)])


def _ring_xyz(B, zs):
    t = np.linspace(0, 2 * np.pi, 49)
    xs, ys, zz = [], [], []
    for z in zs:
        xs += list((B / 2 - 0.3) * np.cos(t)) + [None]
        ys += list((B / 2 - 0.3) * np.sin(t)) + [None]
        zz += [z] * 49 + [None]
    return xs, ys, zz


def _circle_yz(x, yc, zc, r, n=40):
    t = np.linspace(0, 2 * np.pi, n)
    return [[x, yc + r * np.cos(a), zc + r * np.sin(a)] for a in t]


class _PistonGeom:
    def __init__(self, g, Di, De, rc, cam):
        self.B, self.a, self.L = g["bore"] * 1000, g["stroke"] * 500, g["rod"] * 1000
        self.Di, self.De = Di * 1000, De * 1000
        self.hc = (g["VdCyl"] / (rc - 1)) / g["Ap"] * 1000             # [mm]
        self.ch = 0.38 * self.B
        self.pl = self.ch + 0.28 * self.B
        self.yDeck = self.L + self.a + self.ch
        self.yHead = self.yDeck + self.hc
        self.Hh = 0.45 * self.B
        self.cam = cam
        self.yI = -(self.B / 2 - self.Di / 2 - 2)
        self.yE = self.B / 2 - self.De / 2 - 2
        self.zLin = (self.L - self.a) + self.ch - 0.6 * self.pl
        self.top = self.yHead + self.Hh + 0.3 * self.B                  # valve-stem tip with the valve closed
        self.r0 = 0.16 * self.B                                         # cam base-circle radius
        th = np.arange(-360, 360, 1.0)
        li, le = E.valve_lift(th, cam)
        self.lift_th, self.li_mm, self.le_mm = th, li * 25.4, le * 25.4
        self.thpI, self.thpE = th[np.argmax(li)], th[np.argmax(le)]
        self.xS = 0.85 * self.B                                         # plane of the timing chain
        self.rS = 0.13 * self.B                                         # crank sprocket radius (cam sprocket = 2x)

    def lift_at(self, theta, which):
        y = self.li_mm if which == "I" else self.le_mm
        return np.interp(((theta + 360) % 720) - 360, self.lift_th, y, period=720)

    def cam_profile(self, which, theta, n=72):
        """Cam lobe outline in the y-z plane. The lobe is cut from the real lift curve, so it pushes the valve exactly."""
        thp = self.thpI if which == "I" else self.thpE
        psi = np.radians((thp - theta) / 2)                              # cam turns at half crank speed
        phi = np.linspace(-np.pi, np.pi, n, endpoint=False)
        r = self.r0 + self.lift_at(thp + 2 * np.degrees(phi), which)
        yc = self.yI if which == "I" else self.yE
        zc = self.top + self.r0
        return np.column_stack([yc + r * np.sin(phi + psi), zc - r * np.cos(phi + psi)]), (yc, zc), psi

    def moving(self, theta, mech=False):
        B, a, L, ch, pl = self.B, self.a, self.L, self.ch, self.pl
        th = np.radians(theta)
        s = a * np.cos(th) + np.sqrt(L ** 2 - (a * np.sin(th)) ** 2)
        cp = np.array([0, a * np.sin(th), a * np.cos(th)])
        li, le = self.lift_at(theta, "I"), self.lift_at(theta, "E")
        out = {}
        out["piston"] = _cyl_verts([0, 0, s + ch - pl], [0, 0, 1], B / 2 - 0.6, pl)
        out["pin"] = _cyl_verts([-0.3 * B, 0, s], [1, 0, 0], 0.09 * B, 0.6 * B)
        out["crankpin"] = _cyl_verts([-0.25 * B, cp[1], cp[2]], [1, 0, 0], 0.11 * B, 0.5 * B)
        out["web1"] = _slab(np.array([-0.35 * B, 0, 0]), np.array([-0.35 * B, cp[1], cp[2]]), 0.30 * B, 0.10 * B)
        out["web2"] = _slab(np.array([0.25 * B, 0, 0]), np.array([0.25 * B, cp[1], cp[2]]), 0.30 * B, 0.10 * B)
        out["rod"] = _slab(cp, np.array([0, 0, s]), 0.16 * B, 0.10 * B)
        for w, y0, D, l in (("I", self.yI, self.Di, li), ("E", self.yE, self.De, le)):
            out[f"valve{w}_head"] = _cyl_verts([0, y0, self.yHead - l], [0, 0, 1], D / 2, 0.06 * D)
            out[f"valve{w}_stem"] = _cyl_verts([0, y0, self.yHead - l], [0, 0, 1], max(2.5, 0.05 * D), self.top - self.yHead)
        zc = s + ch
        out["gas"] = _cyl_verts([0, 0, zc], [0, 0, 1], B / 2 - 0.8, max(self.yHead - zc, 0.1))
        out["rings"] = s + ch - np.array([4, 8, 12])
        if mech:
            for w in ("I", "E"):
                prof, (yc, zc_), psi = self.cam_profile(w, theta)
                x0, x1 = -0.11 * B, 0.11 * B
                n = len(prof)
                V = np.vstack([np.column_stack([np.full(n, x0), prof]), np.column_stack([np.full(n, x1), prof]),
                               [[x0, yc, zc_]], [[x1, yc, zc_]]])
                out[f"cam{w}"] = V
            # spokes on the sprockets show the 2:1 speed ratio
            _, (ycI, zcI), psiI = self.cam_profile("I", theta)
            _, (ycE, zcE), psiE = self.cam_profile("E", theta)
            rC = 2 * self.rS
            spokes = [[[self.xS, 0, 0], [self.xS, self.rS * np.sin(th), self.rS * np.cos(th)]],
                      [[self.xS, ycI, zcI], [self.xS, ycI - rC * np.sin(psiI), zcI - rC * np.cos(psiI)]],
                      [[self.xS, ycE, zcE], [self.xS, ycE - rC * np.sin(psiE), zcE - rC * np.cos(psiE)]]]
            out["spokes"] = spokes
        return out


def _piston_traces(pg, theta, hl="", Tgas=None, show_gas=False, mech=False):
    """(fixed traces, [(key, moving trace)]) for the single-cylinder cutaway."""
    B = pg.B
    hit = lambda keys: hl in keys
    col = lambda base, keys: COL["hl"] if hit(keys) else base
    mv = pg.moving(theta, mech)
    fixed, moving = [], []
    xJ = pg.xS if mech else 0.6 * B
    fixed.append(_cyl_mesh(_cyl_verts([-0.6 * B, 0, 0], [1, 0, 0], 0.14 * B, 0.6 * B + xJ), col(COL["dark"], ("rpm", "disp")), name="Main journal"))
    if show_gas or mech:
        t = np.linspace(0, 2 * np.pi, 49)
        r = B / 2 + 0.5
        lx, ly, lz = [], [], []
        for z in (pg.zLin, pg.yHead):
            lx += list(r * np.cos(t)) + [None]; ly += list(r * np.sin(t)) + [None]; lz += [z] * 49 + [None]
        for q in np.arange(0, 2 * np.pi - 0.1, np.pi / 4):
            lx += [r * np.cos(q)] * 2 + [None]; ly += [r * np.sin(q)] * 2 + [None]; lz += [pg.zLin, pg.yHead, None]
        fixed.append(go.Scatter3d(x=lx, y=ly, z=lz, mode="lines", line=dict(color="#8A93A3", width=2),
                                  name="Cylinder wall", hoverinfo="name", showlegend=False))
    else:
        fixed.append(_cyl_mesh(_cyl_verts([0, 0, pg.zLin], [0, 0, 1], B / 2 + 0.5, pg.yHead - pg.zLin),
                               col(COL["block"], ("disp",)), 0.18, "Cylinder liner"))
    if hit(("cr",)):
        fixed.append(_cyl_mesh(_cyl_verts([0, 0, pg.yDeck], [0, 0, 1], B / 2, pg.hc), COL["hl"], 0.7, "Clearance volume"))
    fixed.append(_box_mesh(_box_verts(lambda x, y, z: np.array([x, y, z]), [-0.65 * B, 0.65 * B], [-0.65 * B, 0.65 * B],
                                      [pg.yHead, pg.yHead + pg.Hh]), COL["head"], 0.2, "Cylinder head"))
    if mech:
        for w in ("I", "E"):
            yc = pg.yI if w == "I" else pg.yE
            fixed.append(_cyl_mesh(_cyl_verts([-0.3 * B, yc, pg.top + pg.r0], [1, 0, 0], 0.05 * B, 0.3 * B + pg.xS),
                                   COL["cam"], name="Camshaft"))
        _, (ycI, zcI), _ = pg.cam_profile("I", 0)
        _, (ycE, zcE), _ = pg.cam_profile("E", 0)
        rC, rS, x = 2 * pg.rS, pg.rS, pg.xS
        gears = [_circle_yz(x, 0, 0, rS), _circle_yz(x, ycI, zcI, rC), _circle_yz(x, ycE, zcE, rC)]
        chain = [[[x, -rS, 0], [x, ycI - rC, zcI]], [[x, ycI, zcI + rC], [x, ycE, zcE + rC]], [[x, ycE + rC, zcE], [x, rS, 0]]]
        gx, gy, gz = _lines(gears)
        fixed.append(go.Scatter3d(x=gx, y=gy, z=gz, mode="lines", line=dict(color="#B08D57", width=6), name="Sprockets",
                                  hoverinfo="name", showlegend=False))
        cx, cy, cz = _lines(chain)
        fixed.append(go.Scatter3d(x=cx, y=cy, z=cz, mode="lines", line=dict(color=COL["chain"], width=4, dash="dash"),
                                  name="Timing chain", hoverinfo="name", showlegend=False))
    moving.append(("crankpin", _cyl_mesh(mv["crankpin"], col(COL["piston"], ("rpm", "disp")), name="Crank pin")))
    moving.append(("web1", _box_mesh(mv["web1"], col(COL["dark"], ("rpm", "disp")), name="Crank web")))
    moving.append(("web2", _box_mesh(mv["web2"], col(COL["dark"], ("rpm", "disp")), name="Crank web")))
    moving.append(("rod", _box_mesh(mv["rod"], col(COL["rod"], ("rpm", "disp")), name="Connecting rod")))
    moving.append(("pin", _cyl_mesh(mv["pin"], "#999A9E", name="Wrist pin")))
    moving.append(("piston", _cyl_mesh(mv["piston"], col(COL["piston"], ("disp", "cr")), name="Piston")))
    rx, ry, rz = _ring_xyz(B, mv["rings"])
    moving.append(("rings", go.Scatter3d(x=rx, y=ry, z=rz, mode="lines", line=dict(color=COL["dark"], width=2),
                                         hoverinfo="skip", showlegend=False)))
    moving.append(("valveI_head", _cyl_mesh(mv["valveI_head"], col(COL["intake"] if mech else COL["valve"], ("intake", "cam")), name="Intake valve")))
    moving.append(("valveI_stem", _cyl_mesh(mv["valveI_stem"], col(COL["valve"], ("intake", "cam")), name="Intake valve")))
    moving.append(("valveE_head", _cyl_mesh(mv["valveE_head"], col(COL["exhaust"] if mech else COL["valve"], ("exhaust", "cam")), name="Exhaust valve")))
    moving.append(("valveE_stem", _cyl_mesh(mv["valveE_stem"], col(COL["valve"], ("exhaust", "cam")), name="Exhaust valve")))
    if show_gas:
        gm = _cyl_mesh(mv["gas"], temp_color(Tgas if Tgas is not None else 300), 0.9, "Gas")
        gm.update(lighting=dict(ambient=1.0, diffuse=0.0, specular=0.0))
        moving.append(("gas", gm))
    if mech:
        moving.append(("camI", _ring_mesh(mv["camI"], "#6F7685", name="Intake cam lobe", flat=True)))
        moving.append(("camE", _ring_mesh(mv["camE"], "#6F7685", name="Exhaust cam lobe", flat=True)))
        sx, sy, sz = _lines(mv["spokes"])
        moving.append(("spokes", go.Scatter3d(x=sx, y=sy, z=sz, mode="lines", line=dict(color="#FFD166", width=6),
                                              name="Sprocket marks", hoverinfo="name", showlegend=False)))
    return fixed, moving


def _piston_scene(pg, mech=False, eye=(1.5, 0.7, 0.2), zs=1.25):
    B = pg.B
    zlo = -(pg.a + 0.32 * B)
    zhi = (pg.top + 2 * pg.r0 + pg.li_mm.max() + 0.2 * B) if mech else pg.yHead + pg.Hh + 0.5 * B
    xhi = pg.xS + 0.1 * B if mech else 0.7 * B
    sc = _scene(eye=eye)
    span = zhi - zlo
    sc.update(xaxis=dict(visible=False, range=[-0.7 * B, xhi]), yaxis=dict(visible=False, range=[-0.75 * B, 0.75 * B]),
              zaxis=dict(visible=False, range=[zlo, zhi]), aspectmode="manual",
              aspectratio=dict(x=(xhi + 0.7 * B) / span * zs, y=1.5 * B / span * zs, z=zs))
    return sc


def piston_3d_figure(g, Di, De, rc, cam, theta, hl="", height=640):
    """Static rotatable 3D piston/cylinder (Engine Builder)."""
    pg = _PistonGeom(g, Di, De, rc, cam)
    fixed, moving = _piston_traces(pg, theta, hl)
    fig = go.Figure(fixed + [t for _, t in moving])
    fig.add_trace(go.Scatter3d(x=[0, 0], y=[pg.yI - 0.15 * pg.B, pg.yE + 0.15 * pg.B], z=[pg.top - 0.02 * pg.B] * 2,
                               mode="text", text=["<b>Intake</b>", "<b>Exhaust</b>"], textfont=dict(color=[BLUE, ORANGE], size=14),
                               hoverinfo="skip", showlegend=False))
    fig.update_layout(height=height, margin=dict(l=0, r=0, t=0, b=0), scene=_piston_scene(pg), paper_bgcolor=PANEL, showlegend=False)
    return fig


def _frame_data(moving):
    data = []
    for key, t in moving:
        if isinstance(t, go.Mesh3d):
            upd = dict(type="mesh3d", x=t.x, y=t.y, z=t.z)
            if key == "gas":
                upd["color"] = t.color
            data.append(upd)
        else:
            data.append(dict(type="scatter3d", x=t.x, y=t.y, z=t.z))
    return data


LOOPS = 150                                       # "Start" queues the cycle this many times: it keeps running until Pause


def _play_args(names, duration, stride=1):
    seq = names[::stride] * LOOPS
    return [seq, dict(frame=dict(duration=duration, redraw=True), transition=dict(duration=0), mode="immediate")]


def _play_controls(frames, duration, slider_x=0.17, slider_len=0.29, prefix="Crank angle: ", suffix="°", stride=1):
    names = [f.name for f in frames]
    play = dict(label="▶ Start", method="animate", args=_play_args(names, duration, stride))
    pause = dict(label="❚❚ Pause", method="animate",
                 args=[[None], dict(frame=dict(duration=0, redraw=False), mode="immediate", transition=dict(duration=0))])
    steps = [dict(method="animate", label=f.name,
                  args=[[f.name], dict(mode="immediate", frame=dict(duration=0, redraw=True), transition=dict(duration=0))]) for f in frames]
    menus = [dict(type="buttons", direction="left", x=0.0, y=-0.02, xanchor="left", yanchor="top", buttons=[play, pause], showactive=False,
                  pad=dict(r=6, t=4), bgcolor="#3A3A3A", font=dict(color=FG), bordercolor="#666")]
    sliders = [dict(active=0, x=slider_x, y=-0.02, len=slider_len, yanchor="top", pad=dict(t=30), steps=steps,
                    currentvalue=dict(prefix=prefix, suffix=suffix, font=dict(color=FG)), font=dict(color=FG),
                    bgcolor="#555", activebgcolor=ORANGE)]
    return menus, sliders


def set_speed(fig, speed, base_ms=60, min_ms=35):
    """Return a copy of an animated figure whose Start button plays at 'speed' x the base rate (frames are skipped when needed)."""
    f = go.Figure(fig)
    names = [fr.name for fr in f.frames]
    ms = base_ms / speed
    stride = max(1, int(round(min_ms / ms))) if ms < min_ms else 1
    dur = max(min_ms, ms * stride)
    btn = list(f.layout.updatemenus[0].buttons)
    btn[0] = dict(label="▶ Start", method="animate", args=_play_args(names, dur, stride))
    f.layout.updatemenus[0].buttons = btn
    return f


def _stroke(th):
    return "Intake" if th < -180 else "Compression" if th < 0 else "Power" if th < 180 else "Exhaust"


# ======================================================================
# THERMO CYCLE: ANIMATED 3D PISTON + P-V, P-theta, T-theta, V-theta
# ======================================================================
SEG_COL = dict(intake=GREEN, comp="#22D3EE", comb="#FF3B30", exp=ORANGE, exh=BLUE)
SEG_NAME = dict(intake="Intake (0→1)", comp="Compression (1→2)", comb="Ignition / combustion (2→3)",
                exp="Expansion / power (3→4)", exh="Exhaust (4→1→0)")


def _segments(cyc):
    """Crank-angle limits of the five colour-coded parts of the cycle."""
    thS, thEnd, thEVO = cyc["thS"], cyc["thS"] + cyc["dur"], cyc["thEVO"]
    return [("intake", -360, -180), ("comp", -180, thS), ("comb", thS, thEnd), ("exp", thEnd, thEVO), ("exh", thEVO, 360)]


def _seg_of(th, cyc):
    for key, a, b in _segments(cyc):
        if a <= th <= b:
            return key
    return "exh"


def _sphere_faces(nu, nv):
    I, J, K = [], [], []
    for i in range(nu - 1):
        for j in range(nv):
            jn = (j + 1) % nv
            a, b, c, d = i * nv + j, i * nv + jn, (i + 1) * nv + j, (i + 1) * nv + jn
            I += [a, b]; J += [b, d]; K += [c, c]
    return I, J, K


_SPH = (12, 20)


def _half_shell(r_in, r_out, z0, z1, a0=np.pi / 2, a1=1.5 * np.pi, n=28):
    """Solid half-tube (a cutaway cylinder wall) between angles a0..a1, with closed ends."""
    t = np.linspace(a0, a1, n)
    V = []
    for r in (r_in, r_out):
        for z in (z0, z1):
            V += [[r * np.cos(a), r * np.sin(a), z] for a in t]
    V = np.array(V)
    ib0, it0, ob0, ot0 = 0, n, 2 * n, 3 * n
    I, J, K = [], [], []
    def quad(a, b, c, d):
        I.extend([a, a]); J.extend([b, c]); K.extend([c, d])
    for k in range(n - 1):
        quad(ib0 + k, ib0 + k + 1, it0 + k + 1, it0 + k)      # inner face
        quad(ob0 + k, ob0 + k + 1, ot0 + k + 1, ot0 + k)      # outer face
        quad(it0 + k, it0 + k + 1, ot0 + k + 1, ot0 + k)      # top
        quad(ib0 + k, ib0 + k + 1, ob0 + k + 1, ob0 + k)      # bottom
    for k in (0, n - 1):                                         # the two cut faces
        quad(ib0 + k, ob0 + k, ot0 + k, it0 + k)
    return V, (I, J, K)
_SPH_F = _sphere_faces(*_SPH)


class _Combustion:
    """Spark plug, ports, block cutaway, flame kernel and port flow for the Thermo Cycle cutaway [mm]."""

    def __init__(self, pg, cyc):
        B = pg.B
        self.pg, self.cyc = pg, cyc
        self.xp = 0.33 * B                                         # spark plug sits between the valves, off the valve plane
        self.tip = np.array([self.xp, 0.0, pg.yHead - 2.5])
        self.R = B / 2 - 1.2
        self.Rmax = 1.15 * np.hypot(B / 2 + self.xp, pg.hc + 0.25 * B)
        rng = np.random.default_rng(7)
        d = rng.normal(size=(42, 3)); d[:, 2] = -np.abs(d[:, 2]) * 0.8
        self.dirs = d / np.linalg.norm(d, axis=1)[:, None]
        self.dscale = 0.85 + 0.35 * rng.random(42)
        self.nflow = 16
        self.flow_off = rng.uniform(-0.28, 0.28, (self.nflow, 2)) * B
        self.flow_depth = rng.uniform(0.25, 0.9, self.nflow)
        self.ports = {}
        for w, yv, D, sgn in (("I", pg.yI, pg.Di, -1), ("E", pg.yE, pg.De, 1)):
            p0 = np.array([0.0, yv, pg.yHead + 0.06 * B])
            dvec = np.array([0.0, 0.85 * sgn, 0.55]); dvec /= np.linalg.norm(dvec)
            self.ports[w] = (p0, dvec, 0.42 * D, 0.75 * B)

    # ---- geometry helpers ------------------------------------------------
    def _clip(self, P, ztop_piston):
        rxy = np.hypot(P[:, 0], P[:, 1])
        f = np.minimum(1.0, self.R / np.maximum(rxy, 1e-9))
        P = P.copy()
        P[:, 0] *= f; P[:, 1] *= f
        P[:, 2] = np.clip(P[:, 2], ztop_piston + 0.8, self.pg.yHead - 0.4)
        return P

    def _sphere(self, r, zpist):
        nu, nv = _SPH
        u = np.linspace(0, np.pi, nu)
        v = np.linspace(0, 2 * np.pi, nv, endpoint=False)
        uu, vv = np.meshgrid(u, v, indexing="ij")
        P = np.column_stack([np.sin(uu).ravel() * np.cos(vv).ravel(), np.sin(uu).ravel() * np.sin(vv).ravel(),
                             np.cos(uu).ravel()]) * max(r, 1e-3) + self.tip
        return self._clip(P, zpist)

    def burn(self, th):
        xb, _ = E.wiebe(np.array([th]), self.cyc["thS"], self.cyc["dur"])
        return float(xb[0]) if th >= self.cyc["thS"] else 0.0

    # ---- fixed parts -----------------------------------------------------
    def fixed(self):
        pg, B, out = self.pg, self.pg.B, []
        V, (I, J, K) = _half_shell(B / 2 + 2.5, B / 2 + 0.2 * B, pg.zLin, pg.yHead)
        out.append(go.Mesh3d(x=V[:, 0], y=V[:, 1], z=V[:, 2], i=I, j=J, k=K, color="#5A5F67", flatshading=True,
                             lighting=dict(ambient=0.45, diffuse=0.9, specular=0.35, roughness=0.5),
                             name="Engine block (cut away)", hoverinfo="name", showscale=False))
        V, (I, J, K) = _half_shell(B / 2 + 1.5, B / 2 + 2.5, pg.zLin, pg.yHead)
        out.append(go.Mesh3d(x=V[:, 0], y=V[:, 1], z=V[:, 2], i=I, j=J, k=K, color="#B9BEC6", flatshading=False,
                             lighting=dict(ambient=0.55, diffuse=0.7, specular=0.4, roughness=0.3),
                             name="Cylinder liner (honed)", hoverinfo="name", showscale=False))
        out.append(_box_mesh(_box_verts(lambda x, y, z: np.array([x, y, z]), [-0.65 * B, -0.02 * B], [-0.7 * B, 0.7 * B],
                                        [pg.yHead, pg.yHead + pg.Hh]), "#9AA1AB", 1.0, "Cylinder head (cut away)"))
        out.append(_box_mesh(_box_verts(lambda x, y, z: np.array([x, y, z]), [-0.02 * B, 0.65 * B], [-0.7 * B, 0.7 * B],
                                        [pg.yHead, pg.yHead + pg.Hh]), "#A7ADB7", 0.07, "Cylinder head"))
        x = self.xp
        out.append(_cyl_mesh(_cyl_verts([x, 0, pg.yHead + 0.02 * B], [0, 0, 1], 0.085 * B, 0.12 * B, n=6), "#AEB4BD", 1.0,
                             "Spark plug (hex)", flat=True))
        out.append(_cyl_mesh(_cyl_verts([x, 0, pg.yHead + 0.14 * B], [0, 0, 1], 0.05 * B, 0.42 * B), "#F4F1EA", 1.0, "Spark plug insulator"))
        out.append(_cyl_mesh(_cyl_verts([x, 0, pg.yHead + 0.56 * B], [0, 0, 1], 0.03 * B, 0.07 * B), "#6E737C", 1.0, "Plug terminal"))
        out.append(_cyl_mesh(_cyl_verts([x, 0, pg.yHead - 3.0], [0, 0, 1], 1.4, 0.04 * B + 3.0), "#D0D3D8", 1.0, "Electrode"))
        for w, col in (("I", "#5B6E86"), ("E", "#7A5646")):
            p0, d, r, L = self.ports[w]
            out.append(_cyl_mesh(_cyl_verts(p0, d, r, L), col, 0.22, "Intake port" if w == "I" else "Exhaust port"))
        return out

    # ---- moving parts ----------------------------------------------------
    def moving(self, th, T, zpist, Li, Le):
        cyc, pg, B = self.cyc, self.pg, self.pg.B
        thS, thEnd = cyc["thS"], cyc["thS"] + cyc["dur"]
        xb = self.burn(th)
        hide = np.repeat(self.tip[None, :] + [0, 0, 1.0], _SPH[0] * _SPH[1], axis=0)
        flame_on = thS <= th <= thEnd + 24
        if flame_on:
            r = self.Rmax * max(xb, 0.004) ** (1 / 3)
            fade = np.clip((th - thEnd) / 24, 0, 1)
            outer = self._sphere(r, zpist)
            core = self._sphere(0.55 * r * (1 - 0.8 * fade), zpist)
            oc = "rgb(%d,%d,%d)" % tuple(int(a + (b - a) * fade) for a, b in zip((255, 122, 26), (150, 30, 10)))
            cc = "rgb(%d,%d,%d)" % tuple(int(a + (b - a) * fade) for a, b in zip((255, 246, 194), (255, 140, 40)))
        else:
            outer = core = hide
            oc, cc = "#FF7A1A", "#FFF6C2"
        # spark: a short arc across the plug gap and a small glow, all inside the chamber
        gsize, gcol = [16, 8], ["rgba(170,210,255,0.45)", "white"]
        if thS - 1 <= th < thS + 7:
            t = self.tip
            zz = np.linspace(t[2], t[2] - 3.5, 5)
            arc = ([t[0] + (1.2 if i % 2 else -1.2) * (0 < i < 4) for i in range(5)], [0.0] * 5, zz.tolist())
            glow = ([t[0]] * 2, [0.0] * 2, [t[2] - 1.8] * 2)
        else:
            arc = glow = ([], [], [])
        # intake and exhaust flow through the open valves
        fx, fy, fz = [], [], []
        mode = "I" if (th < 0 and Li > 0.02) else "E" if (th > 0 and Le > 0.02 and th >= cyc["thEVO"]) else None
        if mode:
            p0, d, rp, L = self.ports[mode]
            A = p0 + d * L
            yv = pg.yI if mode == "I" else pg.yE
            Bt = np.array([0.0, yv, pg.yHead + 0.02 * B])
            for i in range(self.nflow):
                s = (i / self.nflow + th / 45.0) % 1.0
                if mode == "E":
                    s = 1 - s
                C = np.array([self.flow_off[i, 0], yv * 0.6 + self.flow_off[i, 1],
                              pg.yHead - self.flow_depth[i] * (pg.yHead - zpist)])
                if s < 0.5:
                    P = A + (Bt - A) * (s / 0.5)
                else:
                    P = Bt + (C - Bt) * ((s - 0.5) / 0.5)
                fx.append(P[0]); fy.append(P[1]); fz.append(P[2])
        fcol = "#8EC5FF" if mode == "I" else ("#E39A5B" if th < 200 else "#A69C92")
        crown_glow = float(np.clip((T - 900) / 1800, 0, 0.65))
        crown = "rgb(%d,%d,%d)" % tuple(int(a + (b - a) * crown_glow) for a, b in zip((199, 201, 209), (255, 120, 40)))
        return dict(outer=outer, core=core, oc=oc, cc=cc, arc=arc, glow=glow, gsize=gsize, gcol=gcol,
                    flow=(fx, fy, fz), fcol=fcol, crown=_cyl_verts([0, 0, zpist - 1.2], [0, 0, 1], B / 2 - 0.9, 1.6),
                    crown_col=crown)


def _comb_traces(cb, m):
    """Plotly traces (initial) for the combustion extras, in a fixed order."""
    I, J, K = _SPH_F
    glow_lt = dict(ambient=1.0, diffuse=0.0, specular=0.0)
    return [
        ("crown", _cyl_mesh(m["crown"], m["crown_col"], name="Piston crown")),
        ("outer", go.Mesh3d(x=m["outer"][:, 0], y=m["outer"][:, 1], z=m["outer"][:, 2], i=I, j=J, k=K, color=m["oc"],
                            opacity=0.5, lighting=glow_lt, name="Flame front", hoverinfo="name", showscale=False)),
        ("core", go.Mesh3d(x=m["core"][:, 0], y=m["core"][:, 1], z=m["core"][:, 2], i=I, j=J, k=K, color=m["cc"],
                           opacity=0.75, lighting=glow_lt, name="Burned gas (hot core)", hoverinfo="name", showscale=False)),
        ("glow", go.Scatter3d(x=m["glow"][0], y=m["glow"][1], z=m["glow"][2], mode="markers", hoverinfo="skip", showlegend=False,
                              marker=dict(size=m["gsize"], color=m["gcol"], line=dict(width=0)))),
        ("arc", go.Scatter3d(x=m["arc"][0], y=m["arc"][1], z=m["arc"][2], mode="lines", line=dict(color="#E8F4FF", width=4),
                             name="Spark", hoverinfo="skip", showlegend=False)),
        ("flow", go.Scatter3d(x=m["flow"][0], y=m["flow"][1], z=m["flow"][2], mode="markers", hoverinfo="skip", showlegend=False,
                              marker=dict(size=3, color=m["fcol"], opacity=0.55, line=dict(width=0)))),
    ]


def _comb_frame(m):
    return [dict(type="mesh3d", x=m["crown"][:, 0], y=m["crown"][:, 1], z=m["crown"][:, 2], color=m["crown_col"]),
            dict(type="mesh3d", x=m["outer"][:, 0], y=m["outer"][:, 1], z=m["outer"][:, 2], color=m["oc"]),
            dict(type="mesh3d", x=m["core"][:, 0], y=m["core"][:, 1], z=m["core"][:, 2], color=m["cc"]),
            dict(type="scatter3d", x=m["glow"][0], y=m["glow"][1], z=m["glow"][2], marker=dict(size=m["gsize"], color=m["gcol"])),
            dict(type="scatter3d", x=m["arc"][0], y=m["arc"][1], z=m["arc"][2]),
            dict(type="scatter3d", x=m["flow"][0], y=m["flow"][1], z=m["flow"][2], marker=dict(color=m["fcol"]))]


def _ref(fig, r, c):
    sp = fig.get_subplot(r, c)
    return sp.xaxis.plotly_name.replace("axis", ""), sp.yaxis.plotly_name.replace("axis", "")


def _arrow(fig, r, c, x0, y0, x1, y1, color):
    xr, yr = _ref(fig, r, c)
    fig.add_annotation(x=x1, y=y1, ax=x0, ay=y0, xref=xr, yref=yr, axref=xr, ayref=yr, text="", showarrow=True,
                       arrowhead=2, arrowsize=1.3, arrowwidth=2.6, arrowcolor=color)


def thermo_cycle_figure(g, Di, De, rc, cam, cyc, step=5, height=860):
    F = cyc["full"]
    th_all = F["theta"]
    pg = _PistonGeom(g, Di, De, rc, cam)
    cb = _Combustion(pg, cyc)
    fig = make_subplots(rows=2, cols=3, column_widths=[0.42, 0.29, 0.29],
                        specs=[[{"type": "scene", "rowspan": 2}, {"type": "xy"}, {"type": "xy"}],
                               [None, {"type": "xy"}, {"type": "xy"}]],
                        subplot_titles=("", "P–V diagram (four strokes)", "Cylinder pressure vs crank angle",
                                        "Cylinder temperature vs crank angle", "Cylinder volume vs crank angle"),
                        horizontal_spacing=0.06, vertical_spacing=0.15)

    # ---------- 3D cutaway ----------
    def zpist(th):
        a, L = pg.a, pg.L
        t = np.radians(th)
        return a * np.cos(t) + np.sqrt(L ** 2 - (a * np.sin(t)) ** 2) + pg.ch

    k0 = 0
    th0 = th_all[k0]
    fixed, moving = _piston_traces(pg, th0, "", F["T"][k0], show_gas=True)
    fixed = [t for t in fixed if getattr(t, "name", "") not in ("Cylinder head", "Cylinder wall")]
    for key, t in moving:
        if key == "gas":
            t.update(opacity=0.6, flatshading=True, lighting=dict(ambient=1.0, diffuse=0.0, specular=0.0))
    fixed += cb.fixed()
    m0 = cb.moving(th0, F["T"][k0], zpist(th0), F["Li"][k0], F["Le"][k0])
    moving += _comb_traces(cb, m0)
    for t in fixed:
        fig.add_trace(t, row=1, col=1)
    mov_idx = []
    for _, t in moving:
        fig.add_trace(t, row=1, col=1)
        mov_idx.append(len(fig.data) - 1)
    
    # ---------- 2D plots, colour-coded by stroke ----------
    V, P, T = F["V"] * 1e6, F["P"] / 1e5, F["T"]
    segs = _segments(cyc)
    for key, a, b in segs:
        msk = (th_all >= np.floor(a)) & (th_all <= np.ceil(b))
        col, nm = SEG_COL[key], SEG_NAME[key]
        fig.add_trace(go.Scatter(x=V[msk], y=P[msk], mode="lines", line=dict(color=col, width=3.5), name=nm,
                                 legendgroup=key), row=1, col=2)
        for (y, r, c) in ((P, 1, 3), (T, 2, 2), (V, 2, 3)):
            fig.add_trace(go.Scatter(x=th_all[msk], y=y[msk], mode="lines", line=dict(color=col, width=3), name=nm,
                                     legendgroup=key, showlegend=False), row=r, col=c)
        # arrows that show the direction of travel around the loop
        idx = np.where(msk)[0]
        if key == "exh":
            picks = [int(np.argmin(np.abs(th_all - (cyc["thEVO"] + 180) / 2))), int(np.argmin(np.abs(th_all - 270)))]
        elif key == "comb":
            picks = [idx[len(idx) // 3]]
        else:
            picks = [idx[len(idx) // 2]]
        for i in picks:
            j0, j1 = max(i - 3, 0), min(i + 3, len(th_all) - 1)
            _arrow(fig, 1, 2, V[j0], P[j0], V[j1], P[j1], col)
            for (y, r, c) in ((P, 1, 3), (T, 2, 2), (V, 2, 3)):
                _arrow(fig, r, c, th_all[j0], y[j0], th_all[j1], y[j1], col)

    # numbered states as in the textbook Otto-cycle sketch
    iS = int(np.argmin(np.abs(th_all - cyc["thS"])))
    iE = int(np.argmin(np.abs(th_all - (cyc["thS"] + cyc["dur"]))))
    iEVO = int(np.argmin(np.abs(th_all - cyc["thEVO"])))
    iB = int(np.argmin(np.abs(th_all + 180)))
    pts = [(0, "0"), (iB, "1"), (iS, "2"), (int(np.argmax(P)), "3"), (iEVO, "4")]
    fig.add_trace(go.Scatter(x=[V[i] for i, _ in pts], y=[P[i] for i, _ in pts], mode="markers+text",
                             text=[f"<b>{s}</b>" for _, s in pts], textposition=["bottom left", "bottom right", "middle left", "top right", "top right"],
                             textfont=dict(color=FG, size=14), marker=dict(color=FG, size=7), showlegend=False, hoverinfo="skip"),
                  row=1, col=2)
    Patm = 1.01325
    fig.add_hline(y=Patm, line=dict(color="#777", dash="dot", width=1), row=1, col=2)
    xr, yr = _ref(fig, 1, 2)
    fig.add_annotation(x=V.max(), y=Patm, xref=xr, yref=yr, text="P<sub>atm</sub>", showarrow=False, xanchor="left",
                       yanchor="bottom", font=dict(color="#AAA", size=11))
    for lbl, i in (("V<sub>2</sub>", int(np.argmin(V))), ("V<sub>1</sub>", int(np.argmax(V)))):
        fig.add_vline(x=V[i], line=dict(color="#666", dash="dash", width=1), row=1, col=2)
        fig.add_annotation(x=V[i], y=0, xref=xr, yref=f"{yr} domain", text=lbl, showarrow=False, yanchor="bottom",
                           xanchor="left", font=dict(color="#AAA", size=12))

    # stroke bands and spark marker on the crank-angle plots
    bands = [(-360, -180, "INTAKE", SEG_COL["intake"]), (-180, 0, "COMPRESSION", SEG_COL["comp"]),
             (0, 180, "POWER", SEG_COL["exp"]), (180, 360, "EXHAUST", SEG_COL["exh"])]
    for (r, c) in ((1, 3), (2, 2), (2, 3)):
        for a, b, lbl, col in bands:
            fig.add_vrect(x0=a, x1=b, fillcolor=col, opacity=0.08, line_width=0, layer="below", row=r, col=c)
        fig.add_vline(x=cyc["thS"], line=dict(color=SEG_COL["comb"], dash="dot", width=1.5), row=r, col=c)
    for (r, c) in ((1, 3), (2, 2)):
        xr, yr = _ref(fig, r, c)
        for a, b, lbl, col in bands:
            fig.add_annotation(x=(a + b) / 2, y=1.0, xref=xr, yref=f"{yr} domain", text=f"<b>{lbl}</b>", showarrow=False,
                               yanchor="top", font=dict(color=col, size=10))
    xr, yr = _ref(fig, 1, 3)
    fig.add_annotation(x=cyc["thS"], y=0.82, xref=xr, yref=f"{yr} domain", text="spark", showarrow=False, xanchor="right",
                       font=dict(color=SEG_COL["comb"], size=11))

    mk = lambda col: dict(mode="markers", marker=dict(color=col, size=13, line=dict(color="white", width=2)), showlegend=False,
                          hoverinfo="skip")
    c0 = SEG_COL[_seg_of(th0, cyc)]
    fig.add_trace(go.Scatter(x=[V[0]], y=[P[0]], **mk(c0)), row=1, col=2)
    fig.add_trace(go.Scatter(x=[th0], y=[P[0]], **mk(c0)), row=1, col=3)
    fig.add_trace(go.Scatter(x=[th0], y=[T[0]], **mk(c0)), row=2, col=2)
    fig.add_trace(go.Scatter(x=[th0], y=[V[0]], **mk(c0)), row=2, col=3)
    mk_idx = list(range(len(fig.data) - 4, len(fig.data)))

    # ---------- frames ----------
    ks = list(range(0, len(th_all) - 1, step))
    ks = sorted(set(ks + [int(np.argmin(np.abs(th_all - cyc["thS"]))) + 1]))
    frames = []
    for k in ks:
        th = th_all[k]
        _, mv = _piston_traces(pg, th, "", T[k], show_gas=True)
        m = cb.moving(th, T[k], zpist(th), F["Li"][k], F["Le"][k])
        data = _frame_data(mv) + _comb_frame(m)
        col = SEG_COL[_seg_of(th, cyc)]
        mkr = dict(color=col)
        data += [dict(type="scatter", x=[V[k]], y=[P[k]], marker=mkr),
                 dict(type="scatter", x=[th], y=[P[k]], marker=mkr),
                 dict(type="scatter", x=[th], y=[T[k]], marker=mkr),
                 dict(type="scatter", x=[th], y=[V[k]], marker=mkr)]
        xb = cb.burn(th)
        tag = ("⚡ SPARK  |  " if cyc["thS"] - 1 <= th < cyc["thS"] + 9 else
               f"🔥 COMBUSTION {xb * 100:.0f}% burned  |  " if 0 < xb < 0.99 and th <= cyc["thS"] + cyc["dur"] else "")
        for d in data:                                            # 0.1 mm is plenty and keeps the page light
            for ax in ("x", "y", "z"):
                if d["type"] in ("mesh3d", "scatter3d") and d.get(ax) is not None and len(d[ax]):
                    d[ax] = [None if v is None else round(float(v), 1) for v in d[ax]]
        frames.append(go.Frame(data=data, traces=mov_idx + mk_idx, name=f"{int(th)}",
                               layout=dict(title_text=f"{tag}{_stroke(th)} stroke  |  crank angle {int(th)}°  |  "
                                                      f"P = {P[k]:.1f} bar, T = {T[k]:.0f} K")))
    fig.frames = frames
    menus, sliders = _play_controls(frames, 45)
    sc = _piston_scene(pg, eye=(1.15, 0.6, 0.3))
    sc["camera"] = dict(eye=dict(x=1.15, y=0.6, z=0.3), center=dict(x=0, y=0, z=0.06))
    sc["annotations"] = [
        dict(x=cb.xp, y=0, z=pg.yHead + 0.66 * pg.B, text="Spark plug", showarrow=False, font=dict(color="#F4F1EA", size=12)),
        dict(x=0, y=pg.yI - 0.55 * pg.B, z=pg.yHead + 0.55 * pg.B, text="Intake", showarrow=False, font=dict(color=BLUE, size=13)),
        dict(x=0, y=pg.yE + 0.55 * pg.B, z=pg.yHead + 0.55 * pg.B, text="Exhaust", showarrow=False, font=dict(color=ORANGE, size=13))]
    sc["yaxis"]["range"] = [-1.25 * pg.B, 1.25 * pg.B]
    zr = sc["zaxis"]["range"]
    span = zr[1] - zr[0]
    sc["aspectratio"] = dict(x=sc["aspectratio"]["x"], y=2.5 * pg.B / span * 1.25, z=1.25)
    fig.update_layout(height=height, margin=dict(l=10, r=10, t=70, b=10), paper_bgcolor=BG,
                      title=dict(text=f"Intake stroke  |  crank angle {int(th0)}°", x=0.01, font=dict(size=15)),
                      scene=sc, legend=dict(orientation="h", x=0.43, y=1.10, font=dict(size=11)),
                      updatemenus=menus, sliders=sliders)
    ticks = dict(tickvals=[-360, -180, 0, 180, 360], ticktext=["−360<br>TDC", "−180<br>BDC", "0<br>TDC (fire)", "180<br>BDC", "360<br>TDC"])
    fig.update_xaxes(title_text="Volume (cc)", row=1, col=2)
    fig.update_yaxes(title_text="Pressure (bar)", row=1, col=2)
    for (r, c, yt) in ((1, 3, "Pressure (bar)"), (2, 2, "Temperature (K)"), (2, 3, "Volume (cc)")):
        fig.update_xaxes(title_text="Crank angle (deg)", range=[-360, 360], row=r, col=c, **ticks)
        fig.update_yaxes(title_text=yt, row=r, col=c)
    return _axes_dark(fig)


# ======================================================================
# TUTORIAL: PISTON + CAMSHAFT + TIMING CHAIN MECHANISM
# ======================================================================
def mechanism_figure(g, Di, De, rc, cam, step=8, height=700):
    pg = _PistonGeom(g, Di, De, rc, cam)
    fig = make_subplots(rows=1, cols=2, column_widths=[0.5, 0.5], horizontal_spacing=0.08,
                        specs=[[{"type": "scene"}, {"type": "xy"}]])
    th0 = -360.0
    fixed, moving = _piston_traces(pg, th0, mech=True)
    for t in fixed:
        fig.add_trace(t, row=1, col=1)
    B = pg.B
    _, (ycI, zcI), _ = pg.cam_profile("I", 0)
    _, (ycE, zcE), _ = pg.cam_profile("E", 0)
    fig.add_trace(go.Scatter3d(x=[pg.xS, pg.xS, pg.xS, 0, 0], y=[0, ycI - 0.25 * B, ycE + 0.25 * B, -0.62 * B, 0.62 * B],
                               z=[-0.32 * B, zcI + 0.42 * B, zcE + 0.42 * B, pg.yHead + 0.2 * B, pg.yHead + 0.2 * B], mode="text",
                               text=["Crank sprocket", "Intake cam", "Exhaust cam", "<b>IN</b>", "<b>EX</b>"],
                               textfont=dict(color=["#FFD166", BLUE, ORANGE, BLUE, ORANGE], size=12), hoverinfo="skip", showlegend=False),
                  row=1, col=1)
    mov_idx = []
    for _, t in moving:
        fig.add_trace(t, row=1, col=1)
        mov_idx.append(len(fig.data) - 1)
    th = np.arange(-360, 361, 2.0)
    a, L = pg.a, pg.L
    s = a * np.cos(np.radians(th)) + np.sqrt(L ** 2 - (a * np.sin(np.radians(th))) ** 2)
    x_mm = (L + a) - s
    li = np.array([pg.lift_at(t, "I") for t in th])
    le = np.array([pg.lift_at(t, "E") for t in th])
    for x0, x1, lab, c in ((-360, -180, "INTAKE", "#1F3550"), (-180, 0, "COMPRESSION", "#2A2A2A"),
                           (0, 180, "POWER", "#4A2A14"), (180, 360, "EXHAUST", "#2A2A2A")):
        fig.add_vrect(x0=x0, x1=x1, fillcolor=c, opacity=0.8, line_width=0, layer="below", row=1, col=2,
                      annotation_text=lab, annotation_position="top", annotation_font=dict(size=11, color="#BBBBBB"))
    fig.add_trace(go.Scatter(x=th, y=x_mm, name="Piston distance from top (mm)", line=dict(color="#DDDDDD", width=3)), row=1, col=2)
    fig.add_trace(go.Scatter(x=th, y=li * 5, name="Intake valve lift ×5 (mm)", line=dict(color=BLUE, width=3)), row=1, col=2)
    fig.add_trace(go.Scatter(x=th, y=le * 5, name="Exhaust valve lift ×5 (mm)", line=dict(color=ORANGE, width=3)), row=1, col=2)
    ymax = max(x_mm.max(), 5 * li.max(), 5 * le.max()) * 1.12
    fig.add_trace(go.Scatter(x=[th0, th0], y=[0, ymax], mode="lines", line=dict(color="red", width=2), showlegend=False), row=1, col=2)
    i_line = len(fig.data) - 1
    frames = []
    for t in np.arange(-360, 360, step):
        _, mv = _piston_traces(pg, t, mech=True)
        data = _frame_data(mv) + [dict(type="scatter", x=[t, t], y=[0, ymax])]
        camdeg = (t + 360) / 2
        frames.append(go.Frame(data=data, traces=mov_idx + [i_line], name=f"{int(t)}",
                               layout=dict(title_text=f"<b>{_stroke(t)} stroke</b>  |  crankshaft {int(t + 360)}° of 720°  |  "
                                                      f"camshaft {camdeg:.0f}° of 360°")))
    fig.frames = frames
    menus, sliders = _play_controls(frames, 50, slider_x=0.15, slider_len=0.33)
    fig.update_layout(height=height, margin=dict(l=10, r=10, t=60, b=10), paper_bgcolor=BG,
                      title=dict(text="<b>Intake stroke</b>  |  crankshaft 0° of 720°  |  camshaft 0° of 360°", x=0.01, font=dict(size=15)),
                      scene=_piston_scene(pg, mech=True, eye=(1.5, 1.05, 0.25)),
                      legend=dict(orientation="h", x=0.53, y=-0.12), updatemenus=menus, sliders=sliders)
    fig.update_xaxes(title_text="Crank angle (deg, 0 = top of the power stroke)", range=[-360, 360], dtick=90, row=1, col=2)
    fig.update_yaxes(title_text="mm", range=[0, ymax], row=1, col=2)
    return _axes_dark(fig)


# ======================================================================
# TUTORIAL: EXPLODE / ASSEMBLE ANIMATION
# ======================================================================
def _xyz(tr):
    return [np.array([np.nan if v is None else v for v in arr], float) for arr in (tr.x, tr.y, tr.z)]


def _tolist(a):
    return [None if np.isnan(v) else float(v) for v in a]


def exploded_anim_figure(g, Di, De, rc, cam, nframes=20, height=680):
    """Engine that flies apart (Explode) or comes back together (Assemble) in one smooth client-side animation."""
    G = V8Geom(g, Di, De, rc, cam)
    parts = _engine_parts(G, "", 30.0)
    base = [_xyz(p["trace"]) for p in parts]
    exs = [p["ex"] for p in parts]
    lab_names, lab_pos, lab_ex = [], [], []
    for p, (x, y, z) in zip(parts, base):
        if p["name"] in lab_names:
            continue
        lab_names.append(p["name"])
        zl = np.nanmean(z) if isinstance(p["trace"], go.Scatter3d) else np.nanmax(z) + 0.25 * G.B
        if p["name"] == "Connecting rods":
            zl -= 0.9 * G.B
        if p["name"] == "Engine block":
            zl = np.nanmin(z) + 0.2 * G.B
        lab_pos.append([np.nanmean(x), np.nanmean(y), zl])
        lab_ex.append(p["ex"])
    lab_pos, lab_ex = np.array(lab_pos), np.array(lab_ex)

    allx, ally, allz = [], [], []
    for (x, y, z), ex in zip(base, exs):
        for e in (0.0, 1.0):
            allx += list(x + e * ex[0]); ally += list(y + e * ex[1]); allz += list(z + e * ex[2])
    lo = np.nanmin([allx, ally, allz], axis=1) - 0.3 * G.B
    hi = np.nanmax([allx, ally, allz], axis=1) + 0.6 * G.B
    span = hi - lo

    fig = go.Figure([p["trace"] for p in parts])
    n_tr = len(fig.data)

    def labels(e):
        # always the same number of labels; they are only switched visible when the engine is (nearly) fully exploded.
        # (an empty list in a frame does not clear annotations in Plotly, which left labels behind after Assemble)
        P = lab_pos + e * lab_ex
        show = e >= 0.85
        return [dict(x=p[0], y=p[1], z=p[2], text=f"<b>{nm}</b>", showarrow=False, font=dict(color="#FFD166", size=13),
                     bgcolor="rgba(23,23,23,0.65)", visible=show) for p, nm in zip(P, lab_names)]

    frames = []
    for k in range(nframes):
        u = k / (nframes - 1)
        e = u * u * (3 - 2 * u)                                              # smoothstep easing
        data = []
        for (x, y, z), ex, p in zip(base, exs, parts):
            data.append(dict(type="mesh3d" if isinstance(p["trace"], go.Mesh3d) else "scatter3d",
                             x=_tolist(x + e * ex[0]), y=_tolist(y + e * ex[1]), z=_tolist(z + e * ex[2])))
        frames.append(go.Frame(data=data, traces=list(range(n_tr)), name=f"e{k}", layout=dict(scene=dict(annotations=labels(e)))))
    fig.frames = frames
    names = [f.name for f in frames]
    opts = dict(frame=dict(duration=45, redraw=True), transition=dict(duration=0), mode="immediate")
    fig.update_layout(
        height=height, margin=dict(l=0, r=0, t=0, b=0), paper_bgcolor=PANEL, showlegend=False,
        scene=dict(xaxis=dict(visible=False, range=[lo[0], hi[0]]), yaxis=dict(visible=False, range=[lo[1], hi[1]]),
                   zaxis=dict(visible=False, range=[lo[2], hi[2]]), aspectmode="manual",
                   aspectratio=dict(x=span[0] / span.max() * 1.6, y=span[1] / span.max() * 1.6, z=span[2] / span.max() * 1.6),
                   bgcolor=PANEL, camera=dict(eye=dict(x=-1.45, y=-1.35, z=0.5), center=dict(x=0, y=0, z=0.06)), annotations=labels(0.0)),
        updatemenus=[dict(type="buttons", direction="left", x=0.02, y=0.98, xanchor="left", yanchor="top", showactive=False,
                          bgcolor="#3A3A3A", bordercolor="#888", font=dict(color=FG, size=14), pad=dict(r=8, t=6, l=8, b=6),
                          buttons=[dict(label="💥 Explode", method="animate", args=[names, opts]),
                                   dict(label="🔧 Assemble", method="animate", args=[names[::-1], opts])])])
    return fig


# ======================================================================
# TUTORIAL: FOUR-STROKE CYCLE
# ======================================================================
STROKE_INFO = {
    "Intake": ("#5AA9FF", "Intake valve OPEN  •  piston moves DOWN  •  fresh air–fuel mixture is drawn in"),
    "Compression": ("#C39BD3", "Both valves CLOSED  •  piston moves UP  •  mixture is squeezed, P and T rise (work done ON the gas)"),
    "Power": ("#F28C28", "Spark fires near TDC  •  burning gas pushes the piston DOWN  •  the only stroke that MAKES work"),
    "Exhaust": ("#A8A8A8", "Exhaust valve OPEN  •  piston moves UP  •  burned gas is pushed out"),
}


def _gas_color(th, T):
    if th < -180:
        return "#8EC5FF"                                      # fresh charge
    if th >= 180 or (th > 100 and T < 1250):
        return "#8C8177"                                      # spent gas
    return temp_color(T)


def four_stroke_figure(g, Di, De, rc, cam, cyc, step=8, height=680):
    pg = _PistonGeom(g, Di, De, rc, cam)
    F = cyc["full"]
    th_all, T_all, P_all = F["theta"], F["T"], F["P"] / 1e5
    fig = make_subplots(rows=1, cols=2, column_widths=[0.48, 0.52], horizontal_spacing=0.07,
                        specs=[[{"type": "scene"}, {"type": "xy"}]])
    th0 = -360.0
    fixed, moving = _piston_traces(pg, th0, "", T_all[0], show_gas=True, mech=True)
    for t in fixed:
        fig.add_trace(t, row=1, col=1)
    mov_idx = []
    for _, t in moving:
        fig.add_trace(t, row=1, col=1)
        mov_idx.append(len(fig.data) - 1)
    zs = pg.yHead - 3
    fig.add_trace(go.Scatter3d(x=[0], y=[0], z=[zs], mode="markers+text", text=[""], textposition="top center",
                               textfont=dict(color="#FFE066", size=16), marker=dict(size=1, color="#FFE066", symbol="diamond"),
                               hoverinfo="skip", showlegend=False), row=1, col=1)
    i_spark = len(fig.data) - 1
    for x0, x1, lab, c in ((-360, -180, "INTAKE", "#1F3550"), (-180, 0, "COMPRESSION", "#3A2A45"),
                           (0, 180, "POWER", "#4A2A14"), (180, 360, "EXHAUST", "#333333")):
        fig.add_vrect(x0=x0, x1=x1, fillcolor=c, opacity=0.85, line_width=0, layer="below", row=1, col=2,
                      annotation_text=f"<b>{lab}</b>", annotation_position="top", annotation_font=dict(size=12, color="#DDDDDD"))
    fig.add_trace(go.Scatter(x=th_all, y=P_all, mode="lines", line=dict(color="#EDEDED", width=3), name="Cylinder pressure"),
                  row=1, col=2)
    ymax = P_all.max() * 1.18
    fig.add_annotation(x=8, y=P_all.max(), text="⚡ spark → peak pressure", showarrow=True, arrowcolor="#FFE066", ax=70, ay=-10,
                       font=dict(color="#FFE066", size=12), row=1, col=2)
    fig.add_trace(go.Scatter(x=[th0], y=[P_all[0]], mode="markers", marker=dict(color="red", size=13, line=dict(color="white", width=1)),
                             showlegend=False), row=1, col=2)
    i_mk = len(fig.data) - 1

    def title(th, k):
        st_ = _stroke(th)
        col, txt = STROKE_INFO[st_]
        n = {"Intake": 1, "Compression": 2, "Power": 3, "Exhaust": 4}[st_]
        return (f"<span style='color:{col}'><b>Stroke {n} of 4 — {st_.upper()}</b></span>   "
                f"<span style='color:#AAAAAA'>crank {int(th + 360)}° of 720°</span><br><span style='font-size:13px'>{txt}</span>")

    frames = []
    for k in range(0, len(th_all) - 1, step):
        th = th_all[k]
        _, mv = _piston_traces(pg, th, "", T_all[k], show_gas=True, mech=True)
        mv = [(key, t) for key, t in mv]
        for key, t in mv:
            if key == "gas":
                t.color = _gas_color(th, T_all[k])
        data = _frame_data(mv)
        spark = -20 <= th <= 12
        data.append(dict(type="scatter3d", x=[0], y=[0], z=[zs], text=["⚡ SPARK" if spark else ""],
                         marker=dict(size=9 if spark else 1, color="#FFE066")))
        data.append(dict(type="scatter", x=[th], y=[P_all[k]]))
        frames.append(go.Frame(data=data, traces=mov_idx + [i_spark, i_mk], name=f"{int(th)}",
                               layout=dict(title_text=title(th, k))))
    fig.frames = frames
    menus, sliders = _play_controls(frames, 70, slider_x=0.15, slider_len=0.31)
    fig.update_layout(height=height, margin=dict(l=10, r=10, t=85, b=10), paper_bgcolor=BG,
                      title=dict(text=title(th0, 0), x=0.01, y=0.97, font=dict(size=16)),
                      scene=_piston_scene(pg, mech=True, eye=(1.5, 1.05, 0.25)), showlegend=False,
                      updatemenus=menus, sliders=sliders)
    fig.update_xaxes(title_text="Crank angle (deg)", range=[-360, 360], dtick=180,
                     tickvals=[-360, -180, 0, 180, 360], ticktext=["0°<br>TDC", "180°<br>BDC", "360°<br>TDC", "540°<br>BDC", "720°<br>TDC"],
                     row=1, col=2)
    fig.update_yaxes(title_text="Cylinder pressure (bar)", range=[0, ymax], row=1, col=2)
    return _axes_dark(fig)


# ======================================================================
# TUTORIAL: SLIDER-CRANK (PISTON, ROD, CRANK) 2D ANIMATION
# ======================================================================
def slider_crank_figure(g, step=10, height=520):
    a, L, B = g["stroke"] * 500, g["rod"] * 1000, g["bore"] * 1000           # [mm]
    th = np.arange(0, 361, 2.0)
    thr = np.radians(th)
    s = a * np.cos(thr) + np.sqrt(L ** 2 - (a * np.sin(thr)) ** 2)
    x = (L + a) - s                                                           # [mm] distance below TDC
    v = np.gradient(x, thr)                                                   # [mm/rad]
    v = v / np.abs(v).max()
    fig = make_subplots(rows=1, cols=2, column_widths=[0.42, 0.58], horizontal_spacing=0.1,
                        subplot_titles=("", "Piston position and speed over one revolution"))
    ph = 0.55 * B                                                              # piston height drawn
    yT, yB = L + a, L - a                                                     # wrist-pin height at TDC / BDC
    wall = 0.5 * B + 3
    fig.add_trace(go.Scatter(x=[-wall, -wall, None, wall, wall], y=[yB - 0.15 * B, yT + ph + 0.15 * B, None, yB - 0.15 * B, yT + ph + 0.15 * B],
                             mode="lines", line=dict(color="#8A93A3", width=3), hoverinfo="skip", showlegend=False), row=1, col=1)
    for yy, lab in ((yT + ph * 0.7, "TDC"), (yB + ph * 0.7, "BDC")):
        fig.add_trace(go.Scatter(x=[-wall - 12, wall + 12], y=[yy, yy], mode="lines+text", text=["", lab], textposition="middle right",
                                 line=dict(color="#666", dash="dot"), textfont=dict(color="#BBBBBB"), hoverinfo="skip", showlegend=False),
                      row=1, col=1)
    t = np.linspace(0, 2 * np.pi, 60)
    fig.add_trace(go.Scatter(x=a * np.cos(t), y=a * np.sin(t), mode="lines", line=dict(color="#555", dash="dash"),
                             hoverinfo="skip", showlegend=False), row=1, col=1)

    def shapes(tq):
        tr = np.radians(tq)
        cp = np.array([a * np.sin(tr), a * np.cos(tr)])
        sp = a * np.cos(tr) + np.sqrt(L ** 2 - (a * np.sin(tr)) ** 2)
        pist_x = [-B / 2, B / 2, B / 2, -B / 2, -B / 2]
        pist_y = [sp - 0.3 * ph, sp - 0.3 * ph, sp + 0.7 * ph, sp + 0.7 * ph, sp - 0.3 * ph]
        return cp, sp, pist_x, pist_y

    cp, sp, px, py = shapes(0)
    fig.add_trace(go.Scatter(x=px, y=py, fill="toself", fillcolor=COL["piston"], line=dict(color="#222", width=1), mode="lines",
                             name="Piston", hoverinfo="name", showlegend=False), row=1, col=1)
    fig.add_trace(go.Scatter(x=[cp[0], 0], y=[cp[1], sp], mode="lines", line=dict(color=COL["steel"], width=10), name="Connecting rod",
                             hoverinfo="name", showlegend=False), row=1, col=1)
    fig.add_trace(go.Scatter(x=[0, cp[0]], y=[0, cp[1]], mode="lines+markers", line=dict(color="#FFD166", width=12),
                             marker=dict(size=[16, 12], color=["#333", "#FFD166"]), name="Crank throw", hoverinfo="name", showlegend=False),
                  row=1, col=1)
    i0 = len(fig.data) - 3
    fig.add_trace(go.Scatter(x=th, y=x, name="Piston distance below TDC (mm)", line=dict(color="#EDEDED", width=3)), row=1, col=2)
    fig.add_trace(go.Scatter(x=th, y=(v * 0.5 + 0.5) * x.max(), name="Piston speed (scaled; middle line = stopped)",
                             line=dict(color=BLUE, width=2, dash="dot")), row=1, col=2)
    fig.add_hline(y=0.5 * x.max(), line=dict(color="#555", dash="dot"), row=1, col=2)
    fig.add_trace(go.Scatter(x=[0], y=[x[0]], mode="markers", marker=dict(color="red", size=12), showlegend=False), row=1, col=2)
    i_mk = len(fig.data) - 1
    frames = []
    for tq in np.arange(0, 360, step):
        cp, sp, px, py = shapes(tq)
        xi = (L + a) - sp
        frames.append(go.Frame(data=[dict(type="scatter", x=px, y=py), dict(type="scatter", x=[cp[0], 0], y=[cp[1], sp]),
                                     dict(type="scatter", x=[0, cp[0]], y=[0, cp[1]]), dict(type="scatter", x=[tq], y=[xi])],
                               traces=[i0, i0 + 1, i0 + 2, i_mk], name=f"{int(tq)}"))
    fig.frames = frames
    menus, sliders = _play_controls(frames, 50, slider_x=0.12, slider_len=0.3)
    fig.update_layout(height=height, margin=dict(l=10, r=10, t=40, b=10), paper_bgcolor=BG, updatemenus=menus, sliders=sliders,
                      legend=dict(orientation="h", x=0.45, y=-0.2))
    fig.update_xaxes(visible=False, scaleanchor="y", row=1, col=1)
    fig.update_yaxes(visible=False, range=[-a - 0.3 * B, yT + ph + 0.25 * B], row=1, col=1)
    fig.update_xaxes(title_text="Crank angle (deg)", range=[0, 360], dtick=90, row=1, col=2)
    fig.update_yaxes(title_text="mm", row=1, col=2)
    for f in fig.frames:
        pass
    return _axes_dark(fig)


# ======================================================================
# TUTORIAL: CAMSHAFT + VALVES 2D ANIMATION
# ======================================================================
def cam_valve_figure(g, cam, step=8, height=560):
    pg = _PistonGeom(g, 2.0 * 0.0254, 1.6 * 0.0254, 10.5, cam)
    rS = 18.0                                                     # [mm] crank sprocket radius (drawing)
    rC = 2 * rS                                                   # cam sprocket: twice the size -> half the speed
    H = 150.0                                                     # chain centre distance (drawing)
    xL = {"I": 95.0, "E": 175.0}                                  # lobe centres (on the same camshaft, drawn to the side)
    k_lift = 3.0                                                  # valve lift drawn 3x

    th_all = np.arange(-360, 361, 2.0)
    li = np.array([pg.lift_at(t, "I") for t in th_all])
    le = np.array([pg.lift_at(t, "E") for t in th_all])
    fig = make_subplots(rows=1, cols=2, column_widths=[0.5, 0.5], horizontal_spacing=0.08,
                        subplot_titles=("", "Valve lift over one full cycle (720°)"))
    t = np.linspace(0, 2 * np.pi, 60)
    circ = lambda xc, yc, r: (xc + r * np.cos(t), yc + r * np.sin(t))
    for (xc, yc, r, nm) in ((0, 0, rS, "Crank sprocket (1×)"), (0, H, rC, "Cam sprocket (2× size → ½ speed)")):
        cx, cy = circ(xc, yc, r)
        fig.add_trace(go.Scatter(x=cx, y=cy, fill="toself", fillcolor="#5C4A2E", line=dict(color="#B08D57", width=3), mode="lines",
                                 name=nm, hoverinfo="name", showlegend=False), row=1, col=1)
    fig.add_trace(go.Scatter(x=[-rS, -rC, None, rS, rC], y=[0, H, None, 0, H], mode="lines", line=dict(color=COL["chain"], width=3, dash="dash"),
                             name="Timing chain", hoverinfo="name", showlegend=False), row=1, col=1)
    fig.add_trace(go.Scatter(x=[rC, xL["E"]], y=[H, H], mode="lines", line=dict(color="#555", width=6), hoverinfo="skip", showlegend=False),
                  row=1, col=1)
    fig.add_trace(go.Scatter(x=[0, 0, xL["I"], xL["E"], -60], y=[-rS - 14, H + rC + 14, H + 62, H + 62, H / 2], mode="text",
                             text=["crank (1 turn = 360°)", "camshaft", "<b>IN</b>", "<b>EX</b>", "timing<br>chain"],
                             textfont=dict(color=["#FFD166", "#FFD166", BLUE, ORANGE, "#BBBBBB"], size=12), hoverinfo="skip", showlegend=False),
                  row=1, col=1)
    for w in ("I", "E"):
        fig.add_trace(go.Scatter(x=[xL[w] - 22, xL[w] + 22], y=[H - pg.r0 - 82, H - pg.r0 - 82], mode="lines",
                                 line=dict(color="#555", width=3), hoverinfo="skip", showlegend=False), row=1, col=1)

    def moving(th):
        out = []
        tr = np.radians(th)
        out.append(dict(x=[0, rS * np.sin(tr)], y=[0, rS * np.cos(tr)]))                      # crank mark
        _, _, psi = pg.cam_profile("I", th)
        out.append(dict(x=[0, -rC * np.sin(psi)], y=[H, H - rC * np.cos(psi)]))                # cam mark
        for w in ("I", "E"):
            prof, (yc, zc), _ = pg.cam_profile(w, th)
            px = list(prof[:, 0] - yc + xL[w]) + [prof[0, 0] - yc + xL[w]]
            py = list(prof[:, 1] - zc + H) + [prof[0, 1] - zc + H]
            out.append(dict(x=px, y=py))
            l = pg.lift_at(th, w)
            ytip = H - pg.r0 - l
            yhead = ytip - 70 - (k_lift - 1) * l
            out.append(dict(x=[xL[w], xL[w], None, xL[w] - 16, xL[w] + 16], y=[ytip, yhead, None, yhead, yhead]))
        return out

    m = moving(-360.0)
    mi = []
    styles = [dict(mode="lines", line=dict(color="#FFD166", width=5)), dict(mode="lines", line=dict(color="#FFD166", width=5)),
              dict(mode="lines", fill="toself", fillcolor="#6F7685", line=dict(color=BLUE, width=3)),
              dict(mode="lines", line=dict(color=BLUE, width=5)),
              dict(mode="lines", fill="toself", fillcolor="#6F7685", line=dict(color=ORANGE, width=3)),
              dict(mode="lines", line=dict(color=ORANGE, width=5))]
    for d_, sty in zip(m, styles):
        fig.add_trace(go.Scatter(x=d_["x"], y=d_["y"], hoverinfo="skip", showlegend=False, **sty), row=1, col=1)
        mi.append(len(fig.data) - 1)
    ov = (li > 0.05) & (le > 0.05)
    fig.add_trace(go.Scatter(x=th_all, y=li, name="Intake valve lift", line=dict(color=BLUE, width=3)), row=1, col=2)
    fig.add_trace(go.Scatter(x=th_all, y=le, name="Exhaust valve lift", line=dict(color=ORANGE, width=3)), row=1, col=2)
    fig.add_trace(go.Scatter(x=th_all[ov], y=np.minimum(li, le)[ov], mode="markers", marker=dict(color="#FFD166", size=4),
                             name="Overlap (both open)"), row=1, col=2)
    ymax = max(li.max(), le.max()) * 1.25
    fig.add_trace(go.Scatter(x=[-360, -360], y=[0, ymax], mode="lines", line=dict(color="red", width=2), showlegend=False), row=1, col=2)
    mi.append(len(fig.data) - 1)
    frames = []
    for th in np.arange(-360, 360, step):
        data = [dict(type="scatter", **d_) for d_ in moving(th)] + [dict(type="scatter", x=[th, th], y=[0, ymax])]
        frames.append(go.Frame(data=data, traces=mi, name=f"{int(th)}",
                               layout=dict(title_text=f"crankshaft <b>{int(th + 360)}°</b> of 720°   →   camshaft <b>{(th + 360) / 2:.0f}°</b> of 360°")))
    fig.frames = frames
    menus, sliders = _play_controls(frames, 50, slider_x=0.12, slider_len=0.33)
    fig.update_layout(height=height, margin=dict(l=10, r=10, t=60, b=10), paper_bgcolor=BG, updatemenus=menus, sliders=sliders,
                      title=dict(text="crankshaft <b>0°</b> of 720°   →   camshaft <b>0°</b> of 360°", x=0.01, font=dict(size=15)),
                      legend=dict(orientation="h", x=0.52, y=-0.22))
    fig.update_xaxes(visible=False, scaleanchor="y", range=[-90, 215], row=1, col=1)
    fig.update_yaxes(visible=False, range=[-45, H + rC + 30], row=1, col=1)
    fig.update_xaxes(title_text="Crank angle (deg)", range=[-360, 360], tickvals=[-360, -180, 0, 180, 360],
                     ticktext=["0°", "180°", "360°", "540°", "720°"], row=1, col=2)
    fig.update_yaxes(title_text="Lift (mm)", range=[0, ymax], row=1, col=2)
    return _axes_dark(fig)
