# Génère le public de « Face au public » : 12 personnages assis, découpés en pièces rigides
# (corps, tête, bras, avant-bras + main, cuisses, jambes + chaussures), exportés en GLB.
#
#   python blender/personnages.py sortie.glb          (module Python bpy + numpy + scikit-image)
#   python blender/personnages.py sortie.glb --only=0,3
#
# Méthode : chaque pièce est modelée par champs de distance (blender/sdf.py) — volumes simples
# fondus les uns dans les autres par union douce, orbites et bouche creusées par soustraction
# douce, coiffures découpées par des plans — puis la surface est extraite (marching cubes),
# importée dans Blender et allégée. Les couleurs sont peintes par région puis assombries par
# l'occlusion ambiante calculée avec Cycles. L'alpha de la couleur marque les vêtements dont la
# page peut changer la teinte (0 = vêtement recolorable, 1 = le reste).
#
# Chaque tête existe en deux finesses : Pxx_head (salle) et Pxx_headHQ (premiers rangs).
# Repère : tout est écrit en coordonnées glTF (Y en haut, le personnage regarde vers +Z) ;
# les pivots sont ceux qu'attend la page (index.html, parseGLB).
import bpy, bmesh, sys, os, math, random
import numpy as np
from mathutils import Vector, Matrix, noise

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sdf import Shape

ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
OUT = next((a for a in ARGS if not a.startswith("--")), "personnages.glb")
ONLY = next(([int(x) for x in a[7:].split(",")] for a in ARGS if a.startswith("--only=")), None)

PIV = {"body": (0, 0, 0), "head": (0, 1.12, -.04),
       "upL": (-.217, .99, -.05), "upR": (.217, .99, -.05), "armL": (-.237, .74, -.07), "armR": (.237, .74, -.07),
       "thighL": (-.095, .57, -.02), "thighR": (.095, .57, -.02), "shinL": (-.105, .56, .42), "shinR": (.105, .56, .42)}
TRIS = {"head": 2000, "headHQ": 5200, "body": 1500, "up": 260, "arm": 720, "thigh": 320, "shin": 420}
STEP = {"head": .0013, "body": .004, "up": .0035, "arm": .0018, "thigh": .0035, "shin": .003}

TOB = Matrix(((1, 0, 0), (0, 0, -1), (0, 1, 0)))     # glTF -> Blender
TOG = TOB.inverted()


def hexc(h):
    return tuple(int(h[i:i + 2], 16) / 255 for i in (1, 3, 5))


def mix(a, b, t):
    return tuple(x + (y - x) * t for x, y in zip(a, b))


def mul(a, k):
    return tuple(min(1, x * k) for x in a)


# ---------------------------------------------------------------- le public
SKINS = {"claire": "#f2c9ab", "rosée": "#e9b597", "mate": "#cf956c", "olive": "#b27c55",
         "brune": "#8e5b3c", "foncée": "#5e3b28"}
PEOPLE = [
 dict(sex="m", w=1.0, belly=0, skin="rosée", hair="court", hc="#4a2f1f", beard=None, glasses=False, iris="#5a4128",
      top="pull", tc="#355c8c", bot="#2f3b52", shoes="#1c1c1e"),
 dict(sex="f", w=.92, belly=0, skin="claire", hair="long", hc="#8a5a34", beard=None, glasses=False, iris="#4f6a7d",
      top="chemisier", tc="#efe7dc", bot="#2b2d33", shoes="#1c1c1e"),
 dict(sex="m", w=1.06, belly=.7, skin="mate", hair="dégarni", hc="#2b211c", beard=None, glasses=True, iris="#3b2a1e",
      top="veste", tc="#4b4b52", inner="#e9eef4", tie="#7a1f2b", bot="#3a3a40", shoes="#2b1d14"),
 dict(sex="m", w=1.0, belly=0, skin="brune", hair="ras", hc="#141110", beard="courte", glasses=False, iris="#24180f",
      top="tshirt", tc="#2f6e55", bot="#3b5a85", shoes="#ece9e2"),
 dict(sex="f", w=.94, belly=0, skin="foncée", hair="afro", hc="#16110e", beard=None, glasses=False, iris="#24180f",
      top="pull", tc="#c96f2e", bot="#24262b", shoes="#1c1c1e"),
 dict(sex="f", w=.9, belly=0, skin="rosée", hair="chignon", hc="#c9a46a", beard=None, glasses=True, iris="#577048",
      top="robe", tc="#6f2f6a", bot="#6f2f6a", shoes="#1c1c1e"),
 dict(sex="m", w=1.02, belly=.2, skin="olive", hair="mèche", hc="#1d1714", beard="pleine", glasses=False, iris="#3b2a1e",
      top="chemise", tc="#9fb9d6", bot="#b09a70", shoes="#4a2f20"),
 dict(sex="m", w=1.0, belly=.4, skin="claire", hair="dégarni", hc="#d9d6d0", beard=None, glasses=True, iris="#55708a",
      top="veste", tc="#28324a", inner="#f2f2f0", tie=None, bot="#28324a", shoes="#1c1c1e", gold=True),
 dict(sex="f", w=.95, belly=.1, skin="mate", hair="queue", hc="#2a1d16", beard=None, glasses=False, iris="#3b2a1e",
      top="tshirt", tc="#b23a48", bot="#3b5a85", shoes="#ece9e2"),
 dict(sex="m", w=.96, belly=0, skin="rosée", hair="court", hc="#a4552a", beard="courte", glasses=False, iris="#4f6a7d",
      top="capuche", tc="#5d6b3c", bot="#2a2a2e", shoes="#ece9e2"),
 dict(sex="f", w=.93, belly=0, skin="olive", hair="carré", hc="#3a2418", beard=None, glasses=False, iris="#3b2a1e",
      top="veste", tc="#a9806a", inner="#1f1f22", tie=None, bot="#1f1f22", shoes="#1c1c1e"),
 dict(sex="m", w=1.04, belly=.3, skin="foncée", hair="ras", hc="#0f0d0c", beard="bouc", glasses=True, iris="#24180f",
      top="chemise", tc="#f1efe9", bot="#2d2f38", shoes="#1c1c1e"),
]


# ---------------------------------------------------------------- volumes (repère du personnage)
def body_shape(P):
    s = Shape()
    w, b, f = P["w"], P["belly"], P["sex"] == "f"
    ws = w * (.92 if f else 1.04)
    s.ell((0, .555, -.06), (.165 * w * (1.06 if f else 1), .09, .13), k=0)                     # bassin
    for sx in (-1, 1):
        s.ell((sx * .078 * w, .53, -.07), (.095 * w, .07, .11), k=.03)                         # fessiers
    s.ell((0, .66, -.048), (.142 * w, .1, .105), k=.05)
    s.ell((0, .68, -.03 + .035 * b), (.135 * w * (1 + .2 * b), .09 + .02 * b, .09 + .05 * b), k=.05)   # ventre
    s.ell((0, .75, -.055), (.128 * ws * (1 + .22 * b) * (.92 if f else 1), .09, .095 * (1 + .3 * b)), k=.06)
    s.ell((0, .86, -.058), (.152 * ws, .11, .1), k=.06)                                         # poitrine
    s.ell((0, .955, -.062), (.17 * ws, .07, .082), k=.05)
    for sx in (-1, 1):
        s.ell((sx * .19 * ws, .975, -.055), (.06, .055, .058), k=.04)                           # épaules
        s.cone((sx * .05, 1.05, -.07), (sx * .17 * ws, 1.0, -.06), .043, .043, k=.04)           # trapèzes
        if f:
            s.ell((sx * .057, .878, .022), (.06, .056, .05), k=.035)                            # poitrine
    s.cone((0, .99, -.062), (0, 1.13, -.046), .056, .05, k=.035)                                # cou
    if P["top"] == "capuche":
        s.ell((0, 1.04, -.14), (.13, .06, .06), "habit", k=.02)                                 # capuche
    if P["top"] == "veste":
        for sx in (-1, 1):
            s.cone((sx * .068, 1.0, .015), (sx * .02, .79, .042), .016, .01, "habit", k=.008)   # revers
    return s


def up_shape(P, sx):
    s = Shape()
    S = Vector((sx * .217, .99, -.05))
    E = Vector((sx * .237, .74, -.07))
    s.ell((sx * .222, .958, -.05), (.056, .068, .056), k=0)                                    # deltoïde
    s.cone(S + Vector((0, -.01, 0)), E, .046, .037, k=.03)
    return s


def wrist(sx):
    return Vector((sx * .2, .668, .17))


def arm_shape(P, sx):
    s = Shape()
    E = Vector((sx * .237, .74, -.07))
    W = wrist(sx)
    M = E.lerp(W, .42)
    s.ell(E, .039, k=0)
    s.cone(E, M, .039, .036, k=.02)
    s.ell(M, (.038, .035, .037), k=.04)                                                        # muscles de l'avant-bras
    s.cone(M, W, .034, .026, k=.03)
    s.ell(W, (.029, .02, .024), k=.012)
    # main posée sur la cuisse : paume, doigts, pouce vers l'intérieur
    s.ell(W + Vector((-sx * .004, -.005, .046)), (.039, .015, .047), k=.014)
    for k, dx in enumerate((-.025, -.009, .007, .022)):
        x = W.x - sx * dx
        ln = (.07, .078, .072, .058)[k]
        z0 = W.z + .083
        s.cone((x, .657, z0), (x, .647, z0 + ln * .55), .0095, .0088, k=.004)
        s.cone((x, .647, z0 + ln * .55), (x, .634, z0 + ln), .0088, .0078, k=.004)
    s.cone(W + Vector((-sx * .027, -.006, .016)), W + Vector((-sx * .046, -.016, .064)), .012, .0092, k=.01)
    return s


def thigh_shape(P, sx):
    s = Shape()
    I = Vector((sx * .095, .57, -.02))
    K = Vector((sx * .105, .56, .42))
    r0 = .084 * P["w"] * (1.05 if P["sex"] == "f" else 1)
    s.cone(I + Vector((0, 0, -.03)), K + Vector((0, 0, -.03)), r0, .057, k=0)
    s.ell(K + Vector((0, .005, -.012)), (.056, .056, .06), k=.03)
    if P["top"] == "robe":
        s.cone(I + Vector((sx * .01, .012, 0)), K + Vector((sx * .014, .014, .012)), r0 + .012, .07, "habit", k=.01)
    return s


def shin_shape(P, sx):
    s = Shape()
    K = Vector((sx * .105, .56, .42))
    A = K + Vector((0, -.47, .03))
    s.ell(K, (.054, .054, .058), k=0)
    s.cone(K, A, .05, .034, k=.02)
    s.ell(K + Vector((0, -.15, -.025)), (.05, .095, .052), k=.05)                              # mollet
    sole = ((0, 1, 0), .014)
    s.ell(A + Vector((0, -.045, .058)), (.045, .036, .105), "chaussure", k=.015, cut=sole)    # chaussure
    s.ell(A + Vector((0, -.04, -.012)), (.044, .042, .048), "chaussure", k=.015, cut=sole)
    return s


HY = -.022                       # le visage est 2,2 cm sous le pivot de la tête (cou caché dans le col)


def eye_pos(sx):
    return Vector((sx * .031, .1245 + HY, .0705))


def head_shape(P):
    """Tête dans son propre repère (pivot à la base du cou), regard vers +Z."""
    s = Shape()
    f = P["sex"] == "f"
    jw = .9 if f else 1.03
    o = Vector((0, HY, 0))

    def E(c, r, tag="peau", k=.01, neg=False, cut=None):
        if cut is not None:                                    # le plan suit le décalage du visage
            n = Vector(cut[0]).normalized()
            cut = (tuple(n), cut[1] / Vector(cut[0]).length + n.dot(o))
        s.ell(tuple(Vector(c) + o), r, tag, k, neg, cut)

    def C(a, b, r1, r2, tag="peau", k=.01):
        s.cone(tuple(Vector(a) + o), tuple(Vector(b) + o), r1, r2, tag, k)

    C((0, -.04, -.018), (0, .06, -.012), .047 if not f else .042, .045 if not f else .04, k=.03)
    E((0, .14, -.012), (.076, .088, .094), k=0)                                    # crâne
    E((0, .1, .018), (.063 * (.95 if f else 1), .074, .077), k=.03)                # visage
    E((0, .064, .028), (.054 * jw, .04, .06), k=.025)                              # mâchoire
    E((0, .04, .06), (.022 * jw, .019, .02), k=.018)                               # menton
    for sx in (-1, 1):
        E((sx * .037, .094, .048), (.028, .024, .026), k=.025)                      # joues
        E((sx * .048, .116, .043), (.02, .013, .022), k=.018)                       # pommettes
        E((sx * .076, .115, -.014), (.01, .027, .017), k=.006)                      # oreilles
    E((0, .147, .062), (.053, .011 if f else .013, .018), k=.016)                  # arcades
    C((0, .142, .078), (0, .105, .099), .0068, .0105, k=.012)                      # arête du nez
    E((0, .099, .099), (.0125 * (.9 if f else 1), .0115, .0115), k=.007)          # bout du nez
    for sx in (-1, 1):
        E((sx * .0115, .0942, .0905), (.0085, .0075, .008), k=.006)                 # ailes du nez
    E((0, .0745, .0855), (.019, .0062, .0095), "lèvre", k=.006)
    E((0, .0635, .084), (.0172, .007 if not f else .0078, .0095), "lèvre", k=.006)
    E((0, .069, .093), (.017, .0012, .009), neg=True, k=.002)                      # fente de la bouche
    for sx in (-1, 1):
        E((sx * .031, .1255, .087), (.0158, .0082, .0125), neg=True, k=.007)        # orbites
        E((sx * .031, .1345, .078), (.017, .0045, .008), k=.006)                    # paupières supérieures
        E((sx * .03, .1488, .0762), (.0185, .0026 if f else .0032, .0036), "sourcil", k=.004)
        E((sx * .083, .115, -.011), (.0035, .016, .009), neg=True, k=.003)          # creux des oreilles
    # coiffures (plan de la ligne des cheveux : y - 0.57 z >= d)
    hs, H = P["hair"], "cheveux"
    line = lambda d: ((0, 1, -.57), d)
    cap = dict(c=(0, .15, -.018), r=(.0822, .0915, .1015))
    if hs in ("court", "mèche", "long", "carré", "chignon", "queue"):
        E(cap["c"], cap["r"], H, k=.007, cut=line(.134 if f else .138))
    if hs in ("court", "mèche"):
        E((0, .198, .058), (.052, .017, .03), H, k=.024, cut=line(.15))            # frange / volume avant
        for sx in (-1, 1):
            E((sx * .066, .158, -.004), (.02, .046, .058), H, k=.012, cut=line(.11))   # volume des tempes
            E((sx * .07, .122, .03), (.006, .02, .008), H, k=.006)               # pattes
    if hs == "ras":
        E((0, .145, -.014), (.079, .0895, .097), H, k=.005, cut=line(.14))
    if hs == "mèche":
        E((.012, .226, .05), (.05, .024, .045), H, k=.012)
    if hs == "dégarni":
        E((0, .122, -.03), (.0828, .052, .098), H, k=.003, cut=((0, 0, -1), -.025))
    if hs == "afro":
        E((0, .172, -.02), (.115, .105, .12), H, k=.008, cut=line(.13))
    if hs == "chignon":
        E((0, .2, -.1), (.04, .038, .038), H, k=.008)
    if hs == "queue":
        C((0, .17, -.1), (0, .05, -.13), .026, .019, H, k=.008)
    if hs == "long":
        E((0, .06, -.055), (.087, .125, .058), H, k=.01, cut=((0, 0, -1), .0))
        for sx in (-1, 1):
            E((sx * .072, .09, -.008), (.02, .09, .04), H, k=.01)
    if hs == "carré":
        E((0, .1, -.03), (.09, .07, .09), H, k=.008, cut=((0, 0, -1), -.025))
    bd = P["beard"]
    if bd in ("pleine", "courte"):
        rr = (.0635, .05, .0655) if bd == "pleine" else (.0605, .047, .0635)
        E((0, .06, .032), rr, "barbe", k=.006, cut=((0, -1, 0), -.083))
    if bd:
        E((0, .0795, .0905), (.024, .006, .009), "barbe", k=.004)                  # moustache
    if bd == "bouc":
        E((0, .044, .066), (.022, .022, .02), "barbe", k=.006)
    return s


# ---------------------------------------------------------------- maillage
def make_mesh(name, shape, pivot, part, head_local=False):
    v, f = shape.mesh(STEP[part])
    pv = Vector(pivot)
    me = bpy.data.meshes.new(name)
    off = Vector((0, 0, 0)) if head_local else pv
    me.from_pydata([TOB @ (Vector(p) - off) for p in v], [], [tuple(int(i) for i in x) for x in f])
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-7)
    bm.to_mesh(me)
    bm.free()
    return me


def finish(name, me, pivot, tris):
    me = me.copy()
    me.name = name
    ob = bpy.data.objects.new(name, me)
    ob.location = TOB @ Vector(pivot)
    bpy.context.collection.objects.link(ob)
    bpy.ops.object.select_all(action="DESELECT")
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    m = ob.modifiers.new("allege", "DECIMATE")
    m.ratio = min(1, tris / len(me.polygons))
    bpy.ops.object.modifier_apply(modifier="allege")
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = True
    return ob


def add_extra(ob, P):
    """Yeux (globe, iris, pupille) et lunettes, ajoutés à la tête remaillée. Renvoie {sommet: couleur}."""
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    cols = {}
    iris = hexc(P["iris"])
    for sx in (-1, 1):
        e = eye_pos(sx)
        res = bmesh.ops.create_uvsphere(bm, u_segments=16, v_segments=12, radius=.0122)
        for vv in res["verts"]:
            d = Vector(vv.co).normalized()
            vv.co = TOB @ (Vector(vv.co) + e)
            z = d.z
            c = (.93, .91, .88) if z < .8 else (iris if z < .945 else (.03, .03, .03))
            if .8 <= z < .84:
                c = mul(iris, .7)                                        # bord de l'iris
            cols[vv.co.copy().freeze()] = c
    if P["glasses"]:
        frame = hexc("#b8933f") if P.get("gold") else hexc("#1b1b1d")
        lines = []
        for sx in (-1, 1):
            c = eye_pos(sx) + Vector((0, -.001, .027))
            lines.append([c + Vector((.019 * math.cos(a) * 1.12, .0155 * math.sin(a), 0)) for a in
                          [i / 20 * 2 * math.pi for i in range(21)]])
            a = c + Vector((sx * .0212, .003, 0))
            lines.append([a, Vector((sx * .066, .1275 + HY, .088)), Vector((sx * .079, .1275 + HY, .06)),
                          Vector((sx * .085, .127 + HY, .02)), Vector((sx * .084, .122 + HY, -.01))])
        lines.append([eye_pos(-1) + Vector((.0205, .005, .027)), Vector((-.006, .1315 + HY, .1035)),
                      Vector((.006, .1315 + HY, .1035)), eye_pos(1) + Vector((-.0205, .005, .027))])
        for pts in lines:
            rings = []
            for i, p in enumerate(pts):
                d = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
                u = d.cross(Vector((0, 0, 1)))
                if u.length < .3:
                    u = d.cross(Vector((0, 1, 0)))
                u.normalize()
                w2 = d.cross(u)
                ring = []
                for k in range(5):
                    a2 = k / 5 * 2 * math.pi
                    bv = bm.verts.new(TOB @ (p + u * (.0017 * math.cos(a2)) + w2 * (.0017 * math.sin(a2))))
                    ring.append(bv)
                    cols[bv.co.copy().freeze()] = frame
                rings.append(ring)
            for r1, r2 in zip(rings, rings[1:]):
                for k in range(5):
                    bm.faces.new((r1[k], r1[(k + 1) % 5], r2[(k + 1) % 5], r2[k]))
    bm.to_mesh(ob.data)
    bm.free()
    return cols


# ---------------------------------------------------------------- couleurs
def paint(ob, P, part, sx, shape, extra):
    me = ob.data
    pv = TOG @ ob.location
    if part == "head":
        pts = np.array([tuple(TOG @ v.co) for v in me.vertices])
    else:
        pts = np.array([tuple(TOG @ v.co + pv) for v in me.vertices])
    lab, per = shape.tag_of(pts)
    far = np.full(len(pts), 9.)
    D = lambda t: per.get(t, far)
    sk = hexc(SKINS[P["skin"]])
    top, bot, sho, hair = hexc(P["tc"]), hexc(P["bot"]), hexc(P["shoes"]), hexc(P["hc"])
    t = P["top"]
    out = []
    for i, v in enumerate(me.vertices):
        key = v.co.copy().freeze()
        if key in extra:
            out.append((extra[key], 1., True))
            continue
        p = Vector(pts[i])
        col, cloth = sk, False
        if part == "head":
            skin_d = min(D("peau")[i], D("lèvre")[i], D("sourcil")[i])
            if lab[i] == "cheveux" and skin_d > .0002:
                col = mix(sk, hair, min(1, (skin_d - .0002) / .0016))     # lisière douce
            elif lab[i] == "barbe" and skin_d > .0002:
                col = mix(sk, mix(hair, sk, .1), min(1, (skin_d - .0002) / .0014))
            elif lab[i] == "sourcil" and D("sourcil")[i] < .0012:
                col = mix(hair if P["hc"] != "#d9d6d0" else hexc("#a09a92"), sk, .2)
            elif lab[i] == "lèvre" and p.z > .07:
                col = mix(sk, hexc("#b0505a" if P["sex"] == "f" else "#9e5a55"), .5 if P["sex"] == "f" else .3)
            if col == sk:
                for s2 in (-1, 1):                                       # joues un peu rosées
                    dc = (p - Vector((s2 * .04, .094 + HY, .07))).length
                    if dc < .026:
                        col = mix(col, mix(sk, hexc("#c2635c"), .5), .2 * (1 - dc / .026))
                if P["beard"] in ("courte", "pleine") and p.y < .09 + HY and p.z > .0 and D("lèvre")[i] > .002:
                    col = mix(col, hair, .35)                            # ombre de barbe
        elif part == "body":
            col, cloth = top, True
            rn = math.hypot(p.x, p.z + .052)
            if p.y > .99 and rn < .058:
                col, cloth = sk, False                                   # cou
            if t in ("tshirt", "robe", "capuche") and p.y > .975 and p.z > -.03 and abs(p.x) < .062:
                col, cloth = sk, False                                   # encolure
            if t == "pull" and .985 < p.y < 1.05 and .05 < rn < .075:
                col = mul(top, .8)                                       # col
            if t == "chemisier" and p.z > .0 and abs(p.x) < .068 - (1.0 - p.y) * .25 and p.y > .9:
                col, cloth = sk, False                                   # col en V
            if t == "chemise":
                if p.y > .99 and .05 < rn < .078:
                    col = mix(top, (1, 1, 1), .25)                       # col de chemise
                if .96 < p.y < 1.03 and p.z > .0 and abs(p.x) < .03 - (p.y - .96) * .1:
                    col, cloth = sk, False                               # col ouvert
                if abs(p.x) < .0035 and p.z > .02 and p.y < .98:
                    col = mul(top, .8)                                   # patte de boutonnage
            if t == "veste":
                vw = .075 - (1.0 - p.y) * .3
                if p.z > .0 and abs(p.x) < vw and p.y > .79:
                    col, cloth = hexc(P["inner"]), False                 # chemise sous la veste
                    if P.get("tie") and abs(p.x) < .011 + (1.0 - p.y) * .02 and p.y < .99:
                        col = hexc(P["tie"])
                    if p.y > .99 and rn < .058:
                        col = sk
                if lab[i] == "habit":
                    col, cloth = mul(top, .9), True                      # revers
                if p.z > .03 and abs(p.x) < .004 and p.y < .79:
                    col = mul(top, .7)
            if t == "capuche" and lab[i] == "habit":
                col = mul(top, .85)
            if p.y < .64:
                col, cloth = (bot, False) if t != "robe" else (top, True)
                if t != "robe" and .63 > p.y > .603:
                    col = hexc("#1e1712")                               # ceinture
        elif part == "up":
            col, cloth = top, True
            if t in ("tshirt", "chemisier", "robe") and p.y < (.86 if t != "robe" else .92):
                col, cloth = sk, False
            if t == "tshirt" and abs(p.y - .865) < .008:
                col = mul(top, .85)                                      # ourlet de la manche
        elif part == "arm":
            W = wrist(sx)
            E = Vector((sx * .237, .74, -.07))
            d_w = (p - W).dot((W - E).normalized())
            col, cloth = top, True
            if t in ("tshirt", "robe", "chemisier"):
                col, cloth = sk, False
            if d_w > -.004:
                col, cloth = sk, False                                   # main
                if t in ("chemise", "veste", "pull", "capuche") and -.004 < d_w < .003:
                    col = hexc(P.get("inner", P["tc"])) if t == "veste" else mul(top, .85)   # poignet
                if p.y > .628 and p.z > W.z + .135:
                    col = mix(sk, hexc("#f3d8d0"), .45)                  # ongles
        elif part == "thigh":
            col, cloth = bot, False
            if t == "robe":
                col, cloth = top, True
                if p.z > .37 and lab[i] != "habit":
                    col, cloth = mix(sk, hexc("#3a2a26"), .25), False    # collants
        elif part == "shin":
            col = bot if t != "robe" else mix(sk, hexc("#3a2a26"), .25)
            if lab[i] == "chaussure" or p.y < .075:
                col = sho
                if p.y < .022:
                    col = mul(sho, .55) if sum(sho) > 1.5 else mix(sho, (1, 1, 1), .22)   # semelle
        out.append((col, 0. if cloth else 1., False))
    return out


# ---------------------------------------------------------------- occlusion ambiante
def setup_bake():
    import addon_utils
    addon_utils.enable("cycles")
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = 48
    sc.render.bake.target = "VERTEX_COLORS"
    w = bpy.data.worlds.new("w")
    sc.world = w
    w.light_settings.distance = .18


def seat_objects():
    """Siège temporaire (assise, dossier, accoudoirs) : il assombrit le dessous et le dos."""
    obs = []
    for c, sz in (((0, .435, .02), (.56, .07, .5)), ((0, .78, -.215), (.56, .7, .07)),
                  ((-.29, .62, -.02), (.05, .04, .44)), ((.29, .62, -.02), (.05, .04, .44))):
        bpy.ops.mesh.primitive_cube_add(size=1)
        ob = bpy.context.object
        ob.location = TOB @ Vector(c)
        ob.scale = (sz[0], sz[2], sz[1])
        obs.append(ob)
    return obs


def bake_ao(objs):
    mat = bpy.data.materials.get("ao") or bpy.data.materials.new("ao")
    for ob in objs:
        if not ob.data.materials:
            ob.data.materials.append(mat)
        ca = ob.data.color_attributes.new("AO", "FLOAT_COLOR", "POINT")
        ob.data.color_attributes.active_color = ca
        bpy.ops.object.select_all(action="DESELECT")
        ob.select_set(True)
        bpy.context.view_layer.objects.active = ob
        bpy.ops.object.bake(type="AO")


def apply_colors(ob, cols, part):
    me = ob.data
    ao = me.color_attributes["AO"].data
    ca = me.color_attributes.new("Col", "FLOAT_COLOR", "POINT")
    for i, (c, a, keep) in enumerate(cols):
        o = min(1, ao[i].color[0] * 1.08)
        k = 1 if keep else ((.42 + .58 * o ** 1.2) if part == "head" else (.36 + .64 * o ** 1.3))
        ca.data[i].color = tuple((x ** 2.2) * k for x in c) + (a,)
    me.color_attributes.remove(me.color_attributes["AO"])
    me.attributes.default_color_name = "Col"
    me.attributes.active_color_name = "Col"


# ---------------------------------------------------------------- un personnage
def build(idx, P):
    random.seed(idx * 7 + 3)
    pre = "P%02d_" % idx
    specs = [("body", "body", 0, body_shape(P))]
    for sx, sd in ((-1, "L"), (1, "R")):
        specs += [("up" + sd, "up", sx, up_shape(P, sx)), ("arm" + sd, "arm", sx, arm_shape(P, sx)),
                  ("thigh" + sd, "thigh", sx, thigh_shape(P, sx)), ("shin" + sd, "shin", sx, shin_shape(P, sx))]
    made = []
    for nm, part, sx, sh in specs:
        me = make_mesh(pre + nm, sh, PIV[nm], part)
        made.append((finish(pre + nm, me, PIV[nm], TRIS[part]), part, sx, sh, {}))
        bpy.data.meshes.remove(me)
    hs = head_shape(P)
    hme = make_mesh(pre + "head", hs, PIV["head"], "head", head_local=True)
    heads = []
    for nm, tr in (("head", TRIS["head"]), ("headHQ", TRIS["headHQ"])):
        ob = finish(pre + nm, hme, PIV["head"], tr)
        if P["hair"] == "afro":                                     # cheveux crépus : relief irrégulier
            pts = np.array([tuple(TOG @ v.co) for v in ob.data.vertices])
            lab, per = hs.tag_of(pts)
            for i, v in enumerate(ob.data.vertices):
                if lab[i] == "cheveux" and per["peau"][i] > .004:
                    p = Vector(pts[i])
                    v.co += v.normal * (.004 * noise.noise(p * 150))
        heads.append((ob, add_extra(ob, P)))
    bpy.data.meshes.remove(hme)
    seat = seat_objects()
    hq = heads[1][0]
    hq.hide_render = True                                           # les deux têtes ne s'ombrent pas l'une l'autre
    bake_ao([m[0] for m in made] + [heads[0][0]])
    hq.hide_render = False
    heads[0][0].hide_render = True
    bake_ao([hq])
    for ob in seat:
        bpy.data.objects.remove(ob)
    for ob, part, sx, sh, ex in made:
        apply_colors(ob, paint(ob, P, part, sx, sh, ex), part)
    for ob, ex in heads:
        apply_colors(ob, paint(ob, P, "head", 0, hs, ex), "head")
    allobs = [m[0] for m in made] + [h[0] for h in heads]
    for ob in allobs:
        ob.hide_render = True                                       # n'ombrent pas les personnages suivants
    tri = lambda o: sum(len(p.vertices) - 2 for p in o.data.polygons)
    print(pre, P["sex"], P["top"], P["hair"], ": corps", sum(tri(m[0]) for m in made),
          "+ tête", tri(heads[0][0]), "/", tri(heads[1][0]), "triangles", flush=True)
    return allobs


bpy.ops.wm.read_factory_settings(use_empty=True)
setup_bake()
allobs = []
for i, P in enumerate(PEOPLE):
    if ONLY is None or i in ONLY:
        allobs += build(i, P)
bpy.ops.object.select_all(action="DESELECT")
for o in allobs:
    o.hide_render = False
    o.select_set(True)
bpy.ops.export_scene.gltf(filepath=OUT, export_format="GLB", use_selection=True, export_yup=True,
                          export_skins=False, export_animations=False, export_morph=False, export_apply=False,
                          export_vertex_color="ACTIVE", export_all_vertex_colors=False,
                          export_materials="NONE", export_texcoords=False)
print("écrit", OUT)
