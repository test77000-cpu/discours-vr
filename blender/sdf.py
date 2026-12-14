# Modelage par champs de distance (SDF) : union et soustraction « douces » de volumes simples,
# puis extraction de la surface par marching cubes (scikit-image). Utilisé par personnages.py.
import numpy as np
from skimage.measure import marching_cubes


def _ell(P, c, r):
    """Distance approchée à un ellipsoïde (formule d'Inigo Quilez)."""
    q = (P - c) / r
    k0 = np.sqrt((q * q).sum(-1))
    q2 = q / r
    k1 = np.sqrt((q2 * q2).sum(-1)) + 1e-9
    return k0 * (k0 - 1) / k1


def _cone(P, a, b, r1, r2):
    """Distance à un cône arrondi (deux sphères reliées), formule d'Inigo Quilez."""
    ba = b - a
    l2 = ba @ ba
    rr = r1 - r2
    a2 = l2 - rr * rr
    il2 = 1 / l2
    pa = P - a
    y = pa @ ba
    z = y - l2
    w = pa * l2 - y[..., None] * ba
    x2 = (w * w).sum(-1)
    y2 = y * y * l2
    z2 = z * z * l2
    k = np.sign(rr) * rr * rr * x2
    d3 = (np.sqrt(np.maximum(x2 * a2 * il2, 0)) + y * rr) * il2 - r1
    d1 = np.sqrt(x2 + z2) * il2 - r2
    d2 = np.sqrt(x2 + y2) * il2 - r1
    return np.where(np.sign(z) * a2 * z2 > k, d1, np.where(np.sign(y) * a2 * y2 < k, d2, d3))


def smin(a, b, k):
    if k <= 0:
        return np.minimum(a, b)
    h = np.maximum(k - np.abs(a - b), 0) / k
    return np.minimum(a, b) - h * h * k * .25


class Shape:
    """Liste ordonnée d'opérations : ('+', forme, k) union douce, ('-', forme, k) soustraction douce."""
    def __init__(self):
        self.ops = []

    def ell(self, c, r, tag="peau", k=.01, neg=False, cut=None):
        """cut = (normale, d) : on ne garde que la partie où normale·p >= d (ligne des cheveux…)."""
        r = (r, r, r) if isinstance(r, (int, float)) else r
        cut = None if cut is None else (np.array(cut[0], float) / np.linalg.norm(cut[0]), float(cut[1]) / np.linalg.norm(cut[0]))
        self.ops.append(("-" if neg else "+", ("e", np.array(c, float), np.array(r, float), cut), k, tag))

    def cone(self, a, b, r1, r2, tag="peau", k=.01, neg=False):
        self.ops.append(("-" if neg else "+", ("c", np.array(a, float), np.array(b, float), float(r1), float(r2)), k, tag))

    def bounds(self):
        lo, hi = np.full(3, 9.), np.full(3, -9.)
        for sgn, f, k, tag in self.ops:
            if sgn == "-":
                continue
            if f[0] == "e":
                lo, hi = np.minimum(lo, f[1] - f[2]), np.maximum(hi, f[1] + f[2])
            else:
                for p, r in ((f[1], f[3]), (f[2], f[4])):
                    lo, hi = np.minimum(lo, p - r), np.maximum(hi, p + r)
        return lo, hi

    @staticmethod
    def prim(P, f):
        if f[0] == "c":
            return _cone(P, f[1], f[2], f[3], f[4])
        d = _ell(P, f[1], f[2])
        if f[3] is not None:
            d = np.maximum(d, f[3][1] - P @ f[3][0])
        return d

    def field(self, P):
        d = np.full(P.shape[:-1], 9., np.float32)
        for sgn, f, k, tag in self.ops:
            g = self.prim(P, f)
            d = smin(d, g, k) if sgn == "+" else -smin(-d, g, k)
        return d

    def tag_of(self, P, tags=None):
        """Étiquette du volume positif le plus proche de chaque point, et distances par étiquette."""
        best = np.full(len(P), 9.)
        lab = np.empty(len(P), object)
        per = {}
        for sgn, f, k, tag in self.ops:
            if sgn == "-":
                continue
            g = self.prim(P, f)
            per[tag] = np.minimum(per.get(tag, np.full(len(P), 9.)), g)
            m = g < best
            best[m] = g[m]
            lab[m] = tag
        return lab, per

    def mesh(self, h, margin=.012):
        lo, hi = self.bounds()
        lo, hi = lo - margin, hi + margin
        n = np.ceil((hi - lo) / h).astype(int) + 1
        vol = np.empty(n, np.float32)
        xs = lo[0] + np.arange(n[0]) * h
        ys = lo[1] + np.arange(n[1]) * h
        zs = lo[2] + np.arange(n[2]) * h
        Y, Z = np.meshgrid(ys, zs, indexing="ij")
        for i, x in enumerate(xs):                     # tranche par tranche pour limiter la mémoire
            P = np.stack([np.full_like(Y, x), Y, Z], -1)
            vol[i] = self.field(P)
        v, f, nrm, _ = marching_cubes(vol, 0., spacing=(h, h, h))
        return v + lo, f
