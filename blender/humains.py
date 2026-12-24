# Génère le public « réaliste » de « Face au public » à partir du corps humain de MakeHuman
# (maillage de base, cibles de morphologie, squelette et poids de l'extension MPFB2, CC0).
#
#   venv/bin/python blender/humains.py DOSSIER_MPFB_DATA humains.glb [--only=0,3] [--no-ao]
#   (DOSSIER_MPFB_DATA = src/mpfb/data du dépôt makehumancommunity/mpfb2)
#
# Étapes, pour chacun des 12 personnages :
#   1. morphologie : cibles « macro » de MakeHuman (sexe, âge, musculature, corpulence, taille, origine) ;
#   2. vêtements : les zones du corps couvertes (haut, pantalon, chaussures) sont légèrement gonflées
#      le long de la normale, ce qui dessine les manches, les ourlets et les cols ;
#   3. pose assise : peau déformée par les poids du squelette (cuisses, genoux, bras, avant-bras) ;
#   4. découpe en pièces rigides, comme blender/personnages.py : corps, tête, bras, avant-bras + main,
#      cuisse, jambe + pied, chacune autour de son articulation (pivots lus par la page) ;
#   5. cheveux (volumes par champs de distance, blender/sdf.py), yeux, sourcils, lèvres, barbe, lunettes ;
#   6. couleurs par sommet assombries par l'occlusion ambiante (Cycles), allègement, export GLB.
#
# Repère de sortie : glTF, Y en haut, le personnage regarde vers +Z, « L » du côté des x négatifs
# (même convention que blender/personnages.py et que la page).
import sys, os, gzip, json, math, random
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
POS = [a for a in ARGS if not a.startswith("--")]
DATA = POS[0]
OUT = POS[1] if len(POS) > 1 else "humains.glb"
ONLY = next(([int(x) for x in a[7:].split(",")] for a in ARGS if a.startswith("--only=")), None)
BAKE = "--no-ao" not in ARGS
GARDE = "--no-garde" not in ARGS


def hexc(h):
    return np.array([int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)])


SKINS = {"claire": "#efc4a4", "rosée": "#e2a98a", "mate": "#c98e66", "olive": "#ad7a52",
         "brune": "#8a5a3c", "foncée": "#5a3a28"}

# sexe, âge (0.5 = 25 ans, 1 = 90 ans), musculature, corpulence, taille (0..1), origine, peau,
# coiffure, couleur des cheveux, barbe, lunettes, iris, haut (type, couleur), pantalon, chaussures
PEOPLE = [
    dict(sex="m", age=.52, mus=.55, wt=.5, h=.6, race="caucasian", skin="rosée", hair="court", hc="#4a2f1f", beard=None,
         glasses=False, iris="#5a4128", top="pull", tc="#2f5d8a", bot="#2b2f3a", shoes="#2a1d14"),
    dict(sex="f", age=.5, mus=.45, wt=.42, h=.5, race="caucasian", skin="claire", hair="long", hc="#8a5a34", beard=None,
         glasses=False, iris="#4f6a7d", top="chemisier", tc="#c84b4b", bot="#22324a", shoes="#1c1a1a"),
    dict(sex="m", age=.72, mus=.4, wt=.78, h=.45, race="caucasian", skin="mate", hair="dégarni", hc="#6b6560", beard=None,
         glasses=True, iris="#3b2a1e", top="veste", tc="#3a3f47", bot="#33363d", shoes="#1a1a1a"),
    dict(sex="m", age=.5, mus=.7, wt=.45, h=.7, race="african", skin="brune", hair="ras", hc="#141110", beard="courte",
         glasses=False, iris="#24180f", top="tshirt", tc="#e8e4da", bot="#3d4a5c", shoes="#e9e9e9"),
    dict(sex="f", age=.55, mus=.45, wt=.55, h=.45, race="african", skin="foncée", hair="afro", hc="#16110e", beard=None,
         glasses=False, iris="#24180f", top="pull", tc="#e0a43a", bot="#2a2a2e", shoes="#3b2618"),
    dict(sex="f", age=.62, mus=.4, wt=.5, h=.4, race="caucasian", skin="rosée", hair="chignon", hc="#c9a46a", beard=None,
         glasses=True, iris="#577048", top="veste", tc="#6b4a7a", bot="#2e2a33", shoes="#4a2c1c"),
    dict(sex="m", age=.55, mus=.55, wt=.6, h=.55, race="caucasian", skin="olive", hair="mèche", hc="#1d1714", beard="pleine",
         glasses=False, iris="#3b2a1e", top="chemise", tc="#9cb8d4", bot="#4a4033", shoes="#2a1d14"),
    dict(sex="m", age=.85, mus=.35, wt=.6, h=.4, race="caucasian", skin="claire", hair="dégarni", hc="#d9d6d0", beard=None,
         glasses=True, iris="#55708a", top="pull", tc="#7a2e2e", bot="#5b5548", shoes="#3a2a1c"),
    dict(sex="f", age=.5, mus=.5, wt=.45, h=.55, race="asian", skin="mate", hair="queue", hc="#1a1410", beard=None,
         glasses=False, iris="#2a1d16", top="tshirt", tc="#3e8a6a", bot="#2b3442", shoes="#2a2a2a"),
    dict(sex="m", age=.5, mus=.5, wt=.4, h=.5, race="caucasian", skin="rosée", hair="court", hc="#a4552a", beard="courte",
         glasses=False, iris="#4f6a7d", top="capuche", tc="#4b5a3a", bot="#2b2f3a", shoes="#2a2a2a"),
    dict(sex="f", age=.58, mus=.45, wt=.5, h=.45, race="caucasian", skin="olive", hair="carré", hc="#3a2418", beard=None,
         glasses=False, iris="#3b2a1e", top="chemisier", tc="#f0ece2", bot="#1f2633", shoes="#1c1c1e"),
    dict(sex="m", age=.6, mus=.5, wt=.62, h=.6, race="african", skin="foncée", hair="ras", hc="#0f0d0c", beard="bouc",
         glasses=True, iris="#24180f", top="chemise", tc="#f1efe9", bot="#2d2f38", shoes="#1c1c1e"),
]

# ---------------------------------------------------------------- données MakeHuman
def load_obj(path):
    V, F, G = [], [], []
    g = None
    for l in open(path):
        if l.startswith("v "):
            V.append([float(x) for x in l.split()[1:4]])
        elif l.startswith("g "):
            g = l.split()[1]
        elif l.startswith("f "):
            F.append([int(t.split("/")[0]) - 1 for t in l.split()[1:]])
            G.append(g)
    return np.array(V), F, G


def load_target(path):
    import warnings
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        d = np.loadtxt(gzip.open(path), dtype=np.float64, comments="#", ndmin=2)
    if d.size == 0:
        return None                                  # cible vide (le maillage de base lui-même)
    return d[:, 0].astype(int), d[:, 1:4]


V0, FACES, FGROUP = load_obj(os.path.join(DATA, "3dobjs", "base.obj"))
NV = len(V0)
GROUPV = {}
for f, g in zip(FACES, FGROUP):
    GROUPV.setdefault(g, set()).update(f)
GROUPV = {k: np.array(sorted(v)) for k, v in GROUPV.items()}
W = json.load(open(os.path.join(DATA, "rigs", "standard", "weights.default.json")))["weights"]
TCACHE = {}


def target(rel):
    if rel not in TCACHE:
        p = os.path.join(DATA, "targets", rel + ".target.gz")
        TCACHE[rel] = load_target(p) if os.path.exists(p) else None
    return TCACHE[rel]


def tri3(v):
    """min / moyen / max : poids des trois cibles pour une valeur 0..1."""
    return {"min": max(0, 1 - 2 * v), "average": 1 - abs(2 * v - 1), "max": max(0, 2 * v - 1)}


def morph(P):
    v = V0.copy()
    gen = {"female": 0., "male": 1.} if P["sex"] == "m" else {"female": 1., "male": 0.}
    a = P["age"]
    age = {"young": 1 - (a - .5) / .5, "old": (a - .5) / .5} if a >= .5 else {"young": 1.}
    mus, wt = tri3(P["mus"]), tri3(P["wt"])
    hf = {"max": max(0, 2 * P["h"] - 1), "min": max(0, 1 - 2 * P["h"])}
    race = {"african": 0., "asian": 0., "caucasian": 0.}
    race[P["race"]] = .85
    for k in race:
        race[k] += .05
    def add(rel, w):
        if w < 1e-4:
            return
        t = target(rel)
        if t is not None:
            v[t[0]] += w * t[1]
    for g, gw in gen.items():
        for ag, aw in age.items():
            for m, mw in mus.items():
                for wn, ww in wt.items():
                    base = gw * aw * mw * ww
                    add("macrodetails/universal-%s-%s-%smuscle-%sweight" % (g, ag, m, wn), base)
                    for hn, hw in hf.items():
                        add("macrodetails/height/%s-%s-%smuscle-%sweight-%sheight" % (g, ag, m, wn, hn), base * hw)
            for r, rw in race.items():
                add("macrodetails/%s-%s-%s" % (r, g, ag), gw * aw * rw)
    # sous un vêtement : pointe des seins effacée, poitrine moins pointue
    add("breast/nipple-point-decr", 1.)
    add("breast/nipple-size-decr", 1.)
    add("breast/breast-point-decr", .6 if P["sex"] == "f" else .3)
    return v


def joint(v, name):
    return v[GROUPV["joint-" + name]].mean(0)


# ---------------------------------------------------------------- segments du squelette
def seg_of_bone(b):
    # « L » de la page = côté x négatif = côté droit (.R) de MakeHuman
    s = "L" if b.endswith(".R") else "R" if b.endswith(".L") else ""
    if b.startswith(("upperleg",)):
        return "thigh" + s
    if b.startswith(("lowerleg", "foot", "toe")):
        return "shin" + s
    if b.startswith("upperarm"):
        return "up" + s
    if b.startswith(("lowerarm", "wrist", "metacarpal", "finger")):
        return "arm" + s
    if b.startswith("neck"):
        return "head"                                  # le cou tourne avec la tête, dans le col
    if b.startswith(("spine", "pelvis", "clavicle", "shoulder", "breast", "root")):
        return "body"
    return "head"


SEGS = ["body", "head", "upL", "upR", "armL", "armR", "thighL", "thighR", "shinL", "shinR"]
SW = np.zeros((NV, len(SEGS)))
for b, lst in W.items():
    k = SEGS.index(seg_of_bone(b))
    for i, w in lst:
        SW[i, k] += w
SW[SW.sum(1) == 0, 0] = 1
SW /= SW.sum(1, keepdims=True)
LABEL0 = SW.argmax(1)
LABEL = LABEL0.copy()



def rot_align(a, b):
    a = a / np.linalg.norm(a)
    b = b / np.linalg.norm(b)
    c = np.cross(a, b)
    s, d = np.linalg.norm(c), np.dot(a, b)
    if s < 1e-8:
        return np.eye(3)
    k = c / s
    K = np.array([[0, -k[2], k[1]], [k[2], 0, -k[0]], [-k[1], k[0], 0]])
    return np.eye(3) + math.sin(math.atan2(s, d)) * K + (1 - d) * K @ K


def rx(t):
    c, s = math.cos(t), math.sin(t)
    return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])


def affine(R, p):
    """rotation R autour du point p, sous forme (R, t) : x -> R x + t."""
    return R, p - R @ p


def compose(A, B):
    """A ∘ B"""
    return A[0] @ B[0], A[0] @ B[1] + A[1]


def apply(T, x):
    return x @ T[0].T + T[1]


def seated(v):
    """Transformations par segment pour la pose assise (repère MakeHuman, décimètres)."""
    T = {s: (np.eye(3), np.zeros(3)) for s in SEGS}
    J = {}
    for s, mh in (("L", "r"), ("R", "l")):          # « L » de la page = côté x négatif = côté droit MakeHuman
        hip, knee, ank = joint(v, mh + "-upper-leg"), joint(v, mh + "-knee"), joint(v, mh + "-ankle")
        sh, el, wr = joint(v, mh + "-shoulder"), joint(v, mh + "-elbow"), joint(v, mh + "-hand")
        sx = -1 if s == "L" else 1
        # cuisse vers l'avant, à peine écartée
        Rt = rot_align(knee - hip, np.array([sx * .1, -.02, 1.]))
        Tt = affine(Rt, hip)
        knee2 = apply(Tt, knee)
        # jambe verticale (pied à plat), légèrement avancée
        Rs = rot_align(apply(Tt, ank) - knee2, np.array([sx * .02, -1., .06]))
        Ts = compose(affine(Rs, knee2), Tt)
        T["thigh" + s], T["shin" + s] = Tt, Ts
        # bras le long du corps, avant-bras vers l'avant (mains sur les cuisses)
        Ru = rot_align(el - sh, np.array([sx * .1, -1., -.12]))
        Tu = affine(Ru, sh)
        el2 = apply(Tu, el)
        Ra = rot_align(apply(Tu, wr) - el2, np.array([-sx * .12, -.32, 1.]))
        Ta = compose(affine(Ra, el2), Tu)
        T["up" + s], T["arm" + s] = Tu, Ta
        J["hip" + s], J["knee" + s], J["ankle" + s] = hip, knee2, apply(Ts, ank)
        J["shoulder" + s], J["elbow" + s], J["wrist" + s] = sh, el2, apply(Ta, wr)
    # pivot de la tête à la base du cou (au niveau du col) : le cou ne sort pas du col quand la tête bouge
    nk = joint(v, "neck")
    shy = (joint(v, "l-shoulder")[1] + joint(v, "r-shoulder")[1]) / 2
    J["neck"] = nk - np.array([0, .3 * (nk[1] - shy), 0])
    return T, J


# Hanche : pas de mélange de poids entre le bassin et la cuisse. La cuisse tourne d'un bloc ; le bassin
# garde sa forme debout. Debout (cuisse ramenée à la verticale par la page) la jonction est parfaite ;
# assis, la cuisse rentre dans le ventre et l'ouverture se fait derrière, contre le siège.
SWH = SW.copy()
for _s in "LR":
    _t = SEGS.index("thigh" + _s)
    _ib = LABEL0 == 0
    _it = LABEL0 == _t
    SWH[_ib, _t] = 0
    SWH[_it, 0] = 0
SWH /= SWH.sum(1, keepdims=True)


def skin(v, T):
    out = np.zeros_like(v)
    for k, s in enumerate(SEGS):
        w = SWH[:, k]
        m = w > 0
        out[m] += w[m, None] * apply(T[s], v[m])
    return out


# ---------------------------------------------------------------- géométrie
BODY_F = [i for i, g in enumerate(FGROUP) if g == "body"]
EYE_F = [i for i, g in enumerate(FGROUP) if g in ("helper-l-eye", "helper-r-eye")]


def tris_of(faces):
    out = []
    for f in faces:
        for k in range(1, len(f) - 1):
            out.append((f[0], f[k], f[k + 1]))
    return np.array(out)


BODY_T = tris_of([FACES[i] for i in BODY_F])


def vnormals(v, T):
    n = np.zeros_like(v)
    fn = np.cross(v[T[:, 1]] - v[T[:, 0]], v[T[:, 2]] - v[T[:, 0]])
    for k in range(3):
        np.add.at(n, T[:, k], fn)
    l = np.linalg.norm(n, axis=1, keepdims=True)
    return n / np.maximum(l, 1e-12)


def smoothstep(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def vnoise(p, f, seed=0):
    """bruit doux (somme de sinus) pour varier les teintes."""
    q = p * f
    return (np.sin(q[:, 0] * 1.7 + seed) * np.sin(q[:, 1] * 2.3 + 1.3 * seed) * np.sin(q[:, 2] * 1.9 + .7 * seed))


# ---------------------------------------------------------------- vêtements et peau (repère MakeHuman, pose debout)
NEIGH = [[] for _ in range(NV)]
for t in BODY_T:
    for a_, b_ in ((0, 1), (1, 2), (2, 0)):
        NEIGH[t[a_]].append(t[b_])
        NEIGH[t[b_]].append(t[a_])
NEIGH = [np.array(sorted(set(n)), int) for n in NEIGH]


import scipy.sparse as _sp
_r = np.concatenate([np.full(len(n), i) for i, n in enumerate(NEIGH)])
_c = np.concatenate(NEIGH)
_A = _sp.csr_matrix((np.ones(len(_r)), (_r, _c)), shape=(NV, NV))
_deg = np.maximum(1, np.asarray(_A.sum(1)).ravel())
AVG = _sp.diags(1 / _deg) @ _A                          # moyenne des voisins


def smooth(v, idx, it, k=.6, taubin=False):
    """lissage des sommets idx ; taubin=True : alternance λ/μ, qui ne fait pas maigrir la forme."""
    v = v.copy()
    m = np.zeros(NV, bool)
    m[idx] = True
    for j in range(it):
        kk = (k if j % 2 == 0 else -k - .03) if taubin else k
        d = AVG @ v - v
        d[~m] = 0
        d[_deg == 1] = 0
        v += kk * d
    return v


def shoes(v):
    lab = np.array([SEGS[k] for k in LABEL])
    anky = joint(v, "l-ankle")[1]
    foot = np.where(np.char.startswith(lab, "shin") & (v[:, 1] < anky + .25) & (np.arange(NV) < 13380))[0]
    return smooth(v, foot, 14)


def dress(P, v):
    """Renvoie (déplacement le long de la normale, couleur, alpha) pour chaque sommet du corps."""
    rnd = np.random.default_rng(hash(P["tc"]) % 2**32)
    n = vnormals(v, BODY_T)
    y, x, z = v[:, 1], v[:, 0], v[:, 2]
    hipy = joint(v, "l-upper-leg")[1]
    necky = joint(v, "neck")[1]
    anky = joint(v, "l-ankle")[1]
    lab = np.array([SEGS[k] for k in LABEL])
    isarm = np.char.startswith(lab, "arm")
    isup = np.char.startswith(lab, "up")
    isshin = np.char.startswith(lab, "shin")
    # position le long du bras : 0 à l'épaule, 1 au coude (haut du bras) ; 1 au coude, 2 au poignet (avant-bras)
    along = np.zeros(NV)
    for side in "lr":
        sh, el, wr = joint(v, side + "-shoulder"), joint(v, side + "-elbow"), joint(v, side + "-hand")
        m = (x > 0) if side == "l" else (x < 0)
        u1, u2 = el - sh, wr - el
        a1 = ((v - sh) @ u1) / (u1 @ u1)
        a2 = 1 + ((v - el) @ u2) / (u2 @ u2)
        along[m & isup] = a1[m & isup]
        along[m & isarm] = a2[m & isarm]
    t = P["top"]
    sleeve = {"tshirt": .45, "chemisier": 1.6, "capuche": 1.93, "pull": 1.93, "chemise": 1.9, "veste": 1.92}[t]
    waist = hipy + 1.25
    front = z > 0.2
    if t in ("chemise", "chemisier", "veste"):
        collar = necky - .15 - .5 * np.clip(1 - np.abs(x) / .75, 0, 1) * front
    else:
        collar = necky - .12 - .3 * front * np.clip(1 - np.abs(x) / 1.1, 0, 1)
    torso = ~isarm & ~isup & ~isshin & (y > waist) & (y < collar) & (lab != "head")   # le cou (tête) reste en peau
    collar_taper = smoothstep(0, .3, collar - y)
    arms = (isup | isarm) & (along < sleeve)
    top = torso | arms
    shoe = isshin & (y < anky + .32)
    legs = ~top & ~shoe & ~isarm & ~isup & (y <= waist + .05)
    off = np.zeros(NV)
    off[legs] = .075
    off[top] = (.085 if t != "veste" else .14) * np.where(torso, collar_taper, 1)[top]
    off[shoe] = .16
    off[isarm & (along > 1.4) & top] *= .7
    # couleurs
    sk = hexc(SKINS[P["skin"]])
    col = np.tile(sk, (NV, 1))
    rosy = smoothstep(.5, 1, np.abs(vnoise(v, 1.3, 3))) * .06
    col += np.outer(rosy, [.06, -.02, -.03])
    alpha = np.ones(NV)
    tc, bc, sc = hexc(P["tc"]), hexc(P["bot"]), hexc(P["shoes"])
    tex = 1 + .05 * vnoise(v, 6, 1) + .03 * vnoise(v, 23, 2)
    col[top] = tc * tex[top, None]
    alpha[top] = 0
    if t == "veste":                                   # chemise claire visible dans l'ouverture de la veste
        vy = necky - 1.5                                 # chemise claire dans l'encolure en V de la veste
        inner = top & front & ~isarm & ~isup & (y > vy) & (np.abs(x) < .34 * (y - vy) / (necky - vy))
        col[inner] = hexc("#dfe5ec")
        alpha[inner] = 1
        off[inner] = .06
    if t == "chemise":                                 # boutonnière
        bt = top & front & (np.abs(x) < .05)
        col[bt] *= .85
    col[legs] = bc * tex[legs, None]
    alpha[legs] = 0                                       # la page fait tourner la teinte des vêtements (et le treillis)
    belt = legs & (y > waist - .12) & (y < waist + .05)
    col[belt] = np.array([.12, .09, .07])
    alpha[belt] = 1
    col[shoe] = sc
    sole = shoe & (y < anky - .62)
    col[sole] = sc * .5 if sc.sum() > 1.5 else np.minimum(1, sc + .25)
    face(P, v, lab, off, col, alpha)
    # bord des vêtements adouci, et tissu lissé sur le buste (le haut ne colle pas à la peau)
    cl = alpha == 0
    for _ in range(2):
        off2 = off.copy()
        for i in range(13380):
            nb = NEIGH[i]
            if len(nb) and (cl[i] or cl[nb].any()) and lab[i] != "head":
                off2[i] = .5 * off[i] + .5 * off[nb].mean()
        off = off2
    # un sommet de peau soulevé par le bord du vêtement prend la couleur du vêtement (col ajusté)
    for i in range(13380):
        if not cl[i] and off[i] > .015 and cl[NEIGH[i]].any() and lab[i] != "head":
            nb = NEIGH[i][cl[NEIGH[i]]]
            col[i] = col[nb].mean(0)
            alpha[i] = 0
    tors = np.where(torso & (alpha == 0))[0]
    base = smooth(v, tors, 120, .5, taubin=True)
    # drapé : le tissu tombe de la poitrine au lieu d'épouser le creux dessous et le sillon entre les seins
    nb0 = vnormals(base, BODY_T)
    frontc = np.zeros(NV, bool)
    frontc[tors] = True
    frontc &= (nb0[:, 2] > .15) & (y < necky - .5)
    fi = np.where(frontc)[0]
    for rnd in range(2):
        for _ in range(140):
            zs = (AVG @ base)[:, 2]
            base[frontc, 2] = np.maximum(base[frontc, 2], zs[frontc])
        base = smooth(base, fi, 50 if rnd == 0 else 30, .5)   # arrondit la pointe (le drapé fait un cône)
    # sommet de la poitrine aplati en douceur (min « doux » avec un plafond 1,5 cm sous la pointe)
    for sx in (-1, 1):
        side = fi[np.sign(base[fi, 0]) == sx]
        if len(side):
            cap = base[side, 2].max() - (.18 if P["sex"] == "f" else .1)
            zz = base[side, 2]
            k = .05
            base[side, 2] = cap - k * np.logaddexp(0, (cap - zz) / k)
    base = smooth(base, fi, 12, .5)
    # flou gaussien de la profondeur dans le plan du buste : plus aucune pointe, le tissu reste bombé
    from scipy.spatial import cKDTree
    if len(fi) > 10:
        xy = base[fi][:, :2]
        tree = cKDTree(xy)
        sig = .32 if P["sex"] == "f" else .25
        zb = np.empty(len(fi))
        for q, nbr in enumerate(tree.query_ball_point(xy, 3 * sig)):
            d2 = ((xy[nbr] - xy[q]) ** 2).sum(1)
            w = np.exp(-d2 / (2 * sig * sig))
            zb[q] = (w * base[fi[nbr], 2]).sum() / w.sum()
        yy = base[fi, 1]
        fade = smoothstep(.12, .45, nb0[fi, 2]) * smoothstep(yy.min(), yy.min() + .5, yy) * smoothstep(yy.max(), yy.max() - .5, yy)
        base[fi, 2] = base[fi, 2] * (1 - fade) + zb * fade
    # col net : les sommets du bord sont posés sur la ligne d'encolure (plus de dents de scie)
    tm = torso & top
    for i in np.where(tm & (np.abs(y - collar) < .3))[0]:
        if (~top[NEIGH[i]]).any():
            base[i, 1] = collar[i] - .005
            for j in NEIGH[i]:
                if not top[j] and abs(y[j] - collar[j]) < .3 and lab[j] in ("body", "head"):
                    base[j, 1] = max(base[j, 1], collar[j] + .03) if y[j] > collar[j] - .05 else base[j, 1]
    n = vnormals(base, BODY_T)
    return base, off, col, alpha, n, top | legs


def face(P, v, lab, off, col, alpha):
    """Cheveux courts (couche gonflée), sourcils, lèvres, barbe ; repère MakeHuman, relatif aux yeux."""
    x, y, z = v[:, 0], v[:, 1], v[:, 2]
    E = joint(v, "l-eye")
    ey, ez, ex = E[1], E[2], abs(E[0])
    head = (lab == "head") & (np.arange(NV) < 13380)
    sk = col.copy()
    hc = hexc(P["hc"])
    # sourcils
    bx = np.abs(x)
    browy = ey + .27 + .06 * np.sin(np.clip((bx - .1) / .55, 0, 1) * math.pi) - .05 * smoothstep(.45, .7, bx)
    brow = head & (z > ez - .1) & (bx > .1) & (bx < .68) & (np.abs(y - browy) < .055 + .02 * (bx < .35))
    bc = hc if P["hair"] != "dégarni" else hexc("#5a4c42")
    col[brow] = sk[brow] * .35 + bc * .65
    # lèvres
    lipc = sk[0] * np.array([.9, .72, .7]) + np.array([.03, .0, .0])
    lip = head & (z > ez + .05) & (np.abs(x) < .3 - 2.5 * (np.abs(y - (ey - .73))) ** 2) & (np.abs(y - (ey - .73)) < .085)
    col[lip] = lipc
    col[head & (z > ez + .05) & (np.abs(x) < .27) & (np.abs(y - (ey - .735)) < .012)] = lipc * .72
    # joues un peu rosées, paupières un peu plus sombres
    cheek = head & (z > ez) & (np.abs(bx - .45) < .2) & (np.abs(y - (ey - .38)) < .2)
    col[cheek] = col[cheek] * np.array([1.03, .96, .95])
    # cheveux : calotte au-dessus d'une ligne qui descend du front vers la nuque
    st = P["hair"]
    line = ey + .62 - 1.05 * smoothstep(1.25, -.3, z) - .1 * smoothstep(.55, .9, bx) * (z > .3)
    if st in ("long", "carré", "queue", "chignon"):
        line = line - .05
    ear = (bx > .72) & (y < ey + .3) & (y > ey - .75) & (z > -.35) & (z < .75)
    hair = head & (y > line) & ~ear
    if st == "dégarni":
        hair &= ~((y > ey + .55) & (z > -.25 + .25 * (bx > .5)))
    thick = {"ras": .02, "court": .1, "dégarni": .07, "mèche": .14, "long": .16, "carré": .16, "afro": .1,
             "chignon": .12, "queue": .12}[st]
    edge = smoothstep(0, .12, y - line)
    off[hair] = thick * edge[hair]
    strand = 1 + .08 * vnoise(v, 30, 5) + .05 * vnoise(v, 9, 7)
    if st == "ras":
        col[hair] = sk[hair] * .45 + hc * .55
    else:
        col[hair] = hc * strand[hair, None]
    # barbe
    b = P.get("beard")
    if b:
        chin = head & (z > -.1) & (y < ey - .45) & (y > ey - 1.45) & ~lip
        jaw = smoothstep(.0, .25, z - (ez - 1.2))
        if b == "bouc":
            chin &= (np.abs(x) < .32) & ((y < ey - .78) | ((y > ey - .68) & (y < ey - .55)))
        elif b == "courte":
            chin &= (z > ez - 1.0) & (y < ey - .25 - .3 * (bx < .55))
        else:
            chin &= (z > ez - 1.1)
        chin &= ~((y > ey - .62) & (np.abs(x) > .25) & (z > ez + .1) & (b != "pleine"))
        k = {"bouc": .9, "courte": .55, "pleine": 1.}[b]
        col[chin] = sk[chin] * (1 - k) + hc * k * strand[chin, None]
        off[chin] = {"bouc": .06, "courte": .025, "pleine": .12}[b] * jaw[chin]


HAIRX = {}


def hair_extra(P, v):
    """Volumes de cheveux (champs de distance) : chignon, queue, afro, cheveux longs, carré, mèche."""
    from sdf import Shape
    E = joint(v, "l-eye")
    ey = E[1]
    S = Shape()
    st = P["hair"]
    if st == "afro":
        S.ell((0, ey + .62, .2), (1.32, 1.22, 1.3), cut=((0, -.45, -1), -(ey + .62) * .45 - 1.42))
    elif st == "chignon":
        S.ell((0, ey + .55, -.78), (.42, .38, .36), k=.05)
        S.ell((0, ey + .5, -.45), (.5, .45, .3), k=.05)
    elif st == "queue":
        S.ell((0, ey + .2, -.62), (.22, .22, .22))
        S.cone((0, ey + .15, -.72), (0, ey - 1.25, -.95), .22, .09, k=.08)
    elif st in ("long", "carré"):
        ez = E[2]
        cut = ((0, .35, -1), .35 * (ey + .62) - (ez + .15))       # on dégage le visage
        S.ell((0, ey + .38, .12), (.97, 1.0, 1.13), k=.2, cut=cut)
        if st == "long":
            S.ell((0, ey - .75, -.35), (.88, 1.25, .42), k=.25)
            for sx in (-1, 1):
                S.cone((sx * .8, ey + .1, .25), (sx * .74, ey - 1.35, -.08), .2, .13, k=.25)
        else:
            S.ell((0, ey - .25, -.3), (.95, .72, .5), k=.25)
            for sx in (-1, 1):
                S.cone((sx * .82, ey + .1, .35), (sx * .8, ey - .85, .3), .19, .17, k=.25)
    elif st == "mèche":
        S.ell((.15, ey + .95, .95), (.62, .25, .42), k=.03)
    else:
        return None
    vv, ff = S.mesh(.07)
    c = hexc(P["hc"]) * (1 + .07 * vnoise(vv, 30, 5)[:, None] + .04 * vnoise(vv, 9, 7)[:, None])
    return vv, ff, c


# ---------------------------------------------------------------- assemblage d'un personnage (numpy, mètres, repère glTF)
def person(P):
    global LABEL
    v = shoes(morph(P))
    LABEL = LABEL0
    base, off, col, alpha, n, cloth = dress(P, v)
    vd = base + n * off[:, None]
    T, J = seated(v)
    vp = skin(vd, T)
    S = .1
    floor = vp[GROUPV["body"]][:, 1].min()
    hipc = (J["hipL"] + J["hipR"]) / 2
    o = np.array([hipc[0], floor, hipc[2] + .2])          # hanches à z = -0.02 m
    vp = (vp - o) * S
    J = {k: (p - o) * S for k, p in J.items()}
    J["head"] = J["neck"]
    # yeux : blanc, iris, pupille selon la direction depuis le centre du globe
    for g in ("helper-l-eye", "helper-r-eye"):
        ix = GROUPV[g]
        c = v[ix].mean(0)
        d = v[ix] - c
        d /= np.linalg.norm(d, axis=1, keepdims=True)
        zz = d[:, 2]
        ec = np.where(zz[:, None] > .93, .03, np.where(zz[:, None] > .78, hexc(P["iris"]) * (.75 + .25 * (zz[:, None] > .82)),
                                                       np.array([.9, .88, .85])))
        col[ix] = ec
        alpha[ix] = 1
    for g in GROUPV:
        if "eyelashes" in g:
            col[GROUPV[g]] = hexc(P["hc"]) * .4 + .02
    extra = hair_extra(P, v)
    if extra is not None:
        hv, hf, hcol = extra
        hv = (apply(T["head"], hv) - o) * S
        extra = (hv, hf, hcol)
    return dict(v=vp, col=col, alpha=alpha, J=J, vstand=v, cloth=cloth, extra=extra, n=vnormals(vp, BODY_T))


PIVOT_OF = {"body": None, "head": "neck", "upL": "shoulderL", "upR": "shoulderR", "armL": "elbowL", "armR": "elbowR",
            "thighL": "hipL", "thighR": "hipR", "shinL": "kneeL", "shinR": "kneeR"}


SECOND = {}


def split(H):
    """Faces du corps réparties par segment (majorité des sommets)."""
    parts = {}
    for fi in BODY_F:
        f = FACES[fi]
        labs = [LABEL[i] for i in f]
        k = max(set(labs), key=labs.count)
        ks = {k}
        # recouvrement d'une rangée de faces aux articulations : pas de fente quand une pièce tourne
        for kk in set(labs):
            thr = .06
            if kk != k and min(SW[i, kk] for i in f) > thr:
                ks.add(kk)
        for kk in ks:
            parts.setdefault(SEGS[kk], []).append(f)
            if kk != k:
                SECOND.setdefault(SEGS[kk], set()).update(f)
    parts["head"] += [FACES[fi] for fi in EYE_F]
    return parts


# ---------------------------------------------------------------- Blender : objets, occlusion, allègement, export
TRIS = {"head": 1700, "headHQ": 6500, "body": 1650, "up": 300, "arm": 560, "thigh": 360, "shin": 420}
TOB = np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0]])      # glTF -> Blender


def make_object(name, verts, faces, cols, alphas, pivot):
    """Objet Blender en coordonnées locales autour du pivot ; couleur (avec alpha « vêtement ») par sommet."""
    import bpy
    used = sorted({i for f in faces for i in f})
    remap = {o: k for k, o in enumerate(used)}
    pv = np.zeros(3) if pivot is None else np.asarray(pivot)
    me = bpy.data.meshes.new(name)
    me.from_pydata(((verts[used] - pv) @ TOB.T).tolist(), [], [[remap[i] for i in f] for f in faces])
    me.validate()
    ca = me.color_attributes.new("Col", "FLOAT_COLOR", "POINT")
    rgba = np.concatenate([np.clip(cols[used], 0, 1) ** 2.2, alphas[used, None]], 1)
    ca.data.foreach_set("color", rgba.ravel())
    ob = bpy.data.objects.new(name, me)
    ob.location = tuple(TOB @ pv)
    bpy.context.collection.objects.link(ob)
    for p in me.polygons:
        p.use_smooth = True
    # bords ouverts de la pièce (cou, emmanchures, hanches) : gardés tels quels à l'allègement, pour que
    # deux pièces voisines restent jointives (sinon chacune grignote son bord et une fente apparaît)
    from collections import Counter
    ec = Counter()
    for f in me.polygons:
        vs_ = list(f.vertices)
        for a_ in range(len(vs_)):
            ec[tuple(sorted((vs_[a_], vs_[(a_ + 1) % len(vs_)])))] += 1
    edge = np.zeros(len(used), bool)
    for (a_, b_), n_ in ec.items():
        if n_ == 1:
            edge[a_] = edge[b_] = True
    vg = ob.vertex_groups.new(name="garde")
    keep = np.where(edge)[0].tolist()
    rest = np.where(~edge)[0].tolist()
    if keep:
        vg.add(keep, 0.0, "REPLACE")
    if rest:
        vg.add(rest, 1.0, "REPLACE")
    return ob


def decimate(ob, tris):
    import bpy
    n = sum(len(p.vertices) - 2 for p in ob.data.polygons)
    if n <= tris:
        return
    bpy.ops.object.select_all(action="DESELECT")
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    m = ob.modifiers.new("allege", "DECIMATE")
    m.ratio = tris / n
    if GARDE and "garde" in ob.vertex_groups:
        m.vertex_group = "garde"
        m.vertex_group_factor = 1.0
    bpy.ops.object.modifier_apply(modifier="allege")


def empty(name, p):
    import bpy
    e = bpy.data.objects.new(name, None)
    e.location = tuple(TOB @ np.asarray(p))
    bpy.context.collection.objects.link(e)
    return e


def setup_bake():
    import bpy, addon_utils
    addon_utils.enable("cycles")
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = 40
    sc.render.bake.target = "VERTEX_COLORS"
    w = bpy.data.worlds.new("w")
    sc.world = w
    w.light_settings.distance = .18


def seat_objects():
    """Siège temporaire : il assombrit le dessous des cuisses et le dos pendant le calcul."""
    import bpy
    obs = []
    for c, sz in (((0, .435, .02), (.56, .07, .5)), ((0, .78, -.215), (.56, .7, .07))):
        bpy.ops.mesh.primitive_cube_add(size=1)
        ob = bpy.context.object
        ob.location = tuple(TOB @ np.array(c))
        ob.scale = (sz[0], sz[2], sz[1])
        obs.append(ob)
    return obs


def bake_ao(obs):
    """Occlusion ambiante cuite dans la couleur (cou sous le menton, aisselles, plis)."""
    import bpy
    mat = bpy.data.materials.get("ao") or bpy.data.materials.new("ao")
    for ob in obs:
        me = ob.data
        if not me.materials:
            me.materials.append(mat)
        ca = me.color_attributes.new("AO", "FLOAT_COLOR", "POINT")
        me.color_attributes.active_color = ca
        bpy.ops.object.select_all(action="DESELECT")
        ob.select_set(True)
        bpy.context.view_layer.objects.active = ob
        bpy.ops.object.bake(type="AO")
        n = len(me.vertices)
        ao = np.empty(n * 4, np.float32)
        ca.data.foreach_get("color", ao)
        col = np.empty(n * 4, np.float32)
        me.color_attributes["Col"].data.foreach_get("color", col)
        o = np.minimum(1, ao[0::4] * 1.08)
        k = (.45 + .55 * o ** 1.2) if ob.name.endswith(("head", "headHQ")) else (.55 + .45 * o ** 1.3)
        if ob.name.endswith("body"):                    # bassin : pas d'ombre « assise » quand ils sont debout
            zl = np.array([vv.co.z for vv in me.vertices])
            k = np.where(zl < .8, np.maximum(k, .9), k)
        for c in range(3):
            col[c::4] *= k
        me.color_attributes["Col"].data.foreach_set("color", col)
        me.color_attributes.remove(me.color_attributes["AO"])
        me.attributes.active_color_name = "Col"
        me.attributes.default_color_name = "Col"
        me.materials.clear()


def sphere(c, r, nu=12, nv=8):
    vs = [(0, 0, -1)]
    for j in range(1, nv):
        t = math.pi * j / nv - math.pi / 2
        for i in range(nu):
            a = 2 * math.pi * i / nu
            vs.append((math.cos(t) * math.cos(a), math.cos(t) * math.sin(a), math.sin(t)))
    vs.append((0, 0, 1))
    fs = [[0, 1 + (i + 1) % nu, 1 + i] for i in range(nu)]
    for j in range(nv - 2):
        for i in range(nu):
            a, b = 1 + j * nu + i, 1 + j * nu + (i + 1) % nu
            fs.append([a, b, b + nu, a + nu])
    top = len(vs) - 1
    fs += [[top, 1 + (nv - 2) * nu + i, 1 + (nv - 2) * nu + (i + 1) % nu] for i in range(nu)]
    return np.array(vs) * np.asarray(r) + c, fs


def slice_radius(H, seg, a, b, t0, t1, q=40):
    """rayon du membre juste après l'articulation a (vers b), mesuré sur la peau ou le vêtement."""
    k = SEGS.index(seg)
    ix = np.where((LABEL == k) & (np.arange(NV) < 13380))[0]
    u = (b - a) / np.linalg.norm(b - a)
    d = H["v"][ix] - a
    t = d @ u
    m = (t > t0) & (t < t1)
    r = np.linalg.norm(d[m] - np.outer(t[m], u), axis=1)
    return float(np.percentile(r, q)) if m.sum() > 5 else .05


def joint_balls(P, H, parts):
    """Rotules aux articulations (hanche, genou, épaule, coude) : rien ne s'ouvre quand le membre tourne."""
    J = H["J"]
    tc, bc, sk = hexc(P["tc"]), hexc(P["bot"]), hexc(SKINS[P["skin"]])
    short = P["top"] == "tshirt"
    add = []
    for s_ in "LR":
        add.append(("body", J["hip" + s_], slice_radius(H, "thigh" + s_, J["hip" + s_], J["knee" + s_], .03, .09) * .8, bc, 0))
        add.append(("thigh" + s_, J["knee" + s_], slice_radius(H, "shin" + s_, J["knee" + s_], J["ankle" + s_], .0, .05) * .98, bc, 0))
        add.append(("body", J["shoulder" + s_], slice_radius(H, "up" + s_, J["shoulder" + s_], J["elbow" + s_], .04, .1) * .82, tc, 0))
        add.append(("up" + s_, J["elbow" + s_], slice_radius(H, "arm" + s_, J["elbow" + s_], J["wrist" + s_], .0, .05) * .97,
                    sk if short else tc, 1 if short else 0))
    # bouchon de cou : un ellipsoïde dans la tête, centré sur son pivot, qui bouche le col quand la tête tourne
    pv = J["neck"]
    ix = np.where((LABEL == 1) & (np.arange(NV) < 13380) & (np.abs(H["v"][:, 1] - pv[1]) < .012))[0]
    if len(ix) > 5:
        d = H["v"][ix][:, [0, 2]] - pv[[0, 2]]
        rx_, rz_ = np.percentile(np.abs(d[:, 0]), 90) * .96, np.percentile(np.abs(d[:, 1]), 90) * .96
        add.append(("head", pv, np.array([rx_, .045, rz_]), sk * .8, 1))
    for part, c, r, col, al in add:
        rr = np.asarray(r, float) * np.ones(3)
        if part == "body" and col is bc:                 # hanche : aplatie sur les côtés, pas de renflement
            rr = np.array([.7 * r, .95 * r, .95 * r])
            c = c + np.array([np.sign(c[0]) * .2 * r, 0, 0])
        vs, fs = sphere(c, rr)
        n0 = len(H["v"])
        H["v"] = np.concatenate([H["v"], vs])
        H["n"] = np.concatenate([H["n"], (vs - c) / np.linalg.norm(vs - c, axis=1, keepdims=True)])
        H["col"] = np.concatenate([H["col"], np.tile(col, (len(vs), 1))])
        H["alpha"] = np.concatenate([H["alpha"], np.full(len(vs), float(al))])
        parts[part] += [[n0 + i for i in f] for f in fs]


def build(idx, P):
    import bpy
    pre = "P%02d_" % idx
    H = person(P)
    parts = split(H)
    joint_balls(P, H, parts)
    obs = []
    for nm, fs in parts.items():
        piv = None if PIVOT_OF[nm] is None else H["J"][PIVOT_OF[nm]]
        if nm == "head":
            vs, cs, al = H["v"], H["col"], H["alpha"]
            if H["extra"] is not None:
                hv, hf, hc = H["extra"]
                n0 = len(vs)
                vs = np.concatenate([vs, hv])
                cs = np.concatenate([cs, hc])
                al = np.concatenate([al, np.ones(len(hv))])
                fs = fs + [[n0 + int(a) for a in t] for t in hf]
            for hn in ("head", "headHQ"):
                ob = make_object(pre + hn, vs, fs, cs, al, piv)
                decimate(ob, TRIS[hn])
                obs.append(ob)
        else:
            # les faces de recouvrement passent juste sous la pièce voisine : ni fente ni scintillement
            vs = H["v"].copy()
            prim = {i for f in fs for i in f} - SECOND.get(nm, set()) | set()
            sec = np.array(sorted(SECOND.get(nm, set()) - {i for f2 in fs if not set(f2) <= SECOND.get(nm, set()) for i in f2}), int)
            if len(sec):
                vs[sec] -= H["n"][sec] * .004
            ob = make_object(pre + nm, vs, fs, H["col"], H["alpha"], piv)
            decimate(ob, TRIS[nm.rstrip("LR")])
            obs.append(ob)
    for s in "LR":                                     # repères lus par la page : cheville et main
        obs.append(empty(pre + "ankle" + s, H["J"]["ankle" + s]))
        obs.append(empty(pre + "hand" + s, H["J"]["wrist" + s]))
    meshes = [o for o in obs if o.type == "MESH"]
    if BAKE:
        seat = []
        for o in meshes:                              # la tête fine ne fait pas d'ombre sur la tête simple
            o.hide_render = o.name.endswith("headHQ")
        bake_ao([o for o in meshes if not o.name.endswith("headHQ")])
        for o in meshes:
            o.hide_render = not o.name.endswith("headHQ")
        bake_ao([o for o in meshes if o.name.endswith("headHQ")])
        for o in meshes:
            o.hide_render = True                      # n'occulte plus les personnages suivants
        bpy.data.batch_remove(seat)
    tri = lambda o: sum(len(p.vertices) - 2 for p in o.data.polygons) if o.type == "MESH" else 0
    print(pre, P["sex"], P["top"], P["hair"], ":", sum(tri(o) for o in obs if not o.name.endswith("headHQ")), "triangles", flush=True)
    return obs


def main():
    import bpy
    bpy.ops.wm.read_factory_settings(use_empty=True)
    if BAKE:
        setup_bake()
    allobs = []
    for i, P in enumerate(PEOPLE):
        if ONLY is None or i in ONLY:
            allobs += build(i, P)
    bpy.ops.object.select_all(action="DESELECT")
    for o in allobs:
        o.select_set(True)
    bpy.ops.export_scene.gltf(filepath=OUT, export_format="GLB", use_selection=True, export_yup=True,
                              export_skins=False, export_animations=False, export_morph=False, export_apply=False,
                              export_vertex_color="ACTIVE", export_all_vertex_colors=False,
                              export_materials="NONE", export_texcoords=False)
    print("écrit", OUT)


if __name__ == "__main__":
    main()
