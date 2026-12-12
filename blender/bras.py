# Génère les bras (épaule → bout des doigts) habillés de peau, avec squelette,
# et les exporte en bras.glb pour la scène « Face au public ».
#
#   blender -b -P blender/bras.py -- sortie.glb
#   (ou, avec le module Python bpy : python blender/bras.py sortie.glb)
#
# Repère Blender : Z en haut, le bras tendu vers +Y (devant), paume vers le bas.
# Les noms des os suivent les points de MediaPipe Hands (0 = poignet, 1-4 pouce,
# 5-8 index, 9-12 majeur, 13-16 annulaire, 17-20 auriculaire).
import bpy, bmesh, sys
from mathutils import Vector, Matrix

OUT = (sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:] or ["bras.glb"])[0]
SKIN = (0.80, 0.55, 0.42, 1.0)      # teinte de la peau
NAIL = (0.97, 0.84, 0.80, 1.0)      # ongles, un peu plus clairs et rosés
PALM = (0.86, 0.54, 0.46, 1.0)      # intérieur de la main, plus rosé

# articulations du bras droit : nom -> (position, rayon horizontal, rayon vertical)
J = {
 "S": ((0, 0, 0), .050, .050),       # épaule
 "E": ((0, .29, 0), .037, .036),     # coude
 "F": ((0, .42, 0), .034, .029),     # milieu de l'avant-bras
 "W": ((0, .545, 0), .028, .018),    # poignet
 "T1": ((-.027, .574, -.010), .017, .014), "T2": ((-.046, .601, -.016), .0118, .0108),
 "T3": ((-.059, .629, -.018), .0100, .0094), "T4": ((-.067, .653, -.018), .0084, .0080),
 "I1": ((-.026, .636, 0), .0095, .0090), "I2": ((-.030, .679, 0), .0090, .0085),
 "I3": ((-.032, .705, 0), .0083, .0078), "I4": ((-.033, .726, 0), .0074, .0068),
 "M1": ((-.006, .640, 0), .0098, .0092), "M2": ((-.006, .686, 0), .0092, .0087),
 "M3": ((-.006, .715, 0), .0085, .0080), "M4": ((-.006, .739, 0), .0076, .0070),
 "R1": ((.014, .636, 0), .0094, .0088), "R2": ((.016, .678, 0), .0088, .0082),
 "R3": ((.017, .705, 0), .0080, .0075), "R4": ((.018, .727, 0), .0071, .0066),
 "P1": ((.031, .628, 0), .0086, .0080), "P2": ((.035, .661, 0), .0080, .0074),
 "P3": ((.037, .681, 0), .0073, .0068), "P4": ((.038, .700, 0), .0065, .0060),
}
# os : nom, tête, queue, parent, déforme
BONES = [("upperarm", "S", "E", None), ("forearm", "E", "F", "upperarm"),
         ("twist", "F", "W", "forearm"), ("hand", "W", "M1", "twist")]
for f, nm in (("T", "thumb"), ("I", "index"), ("M", "middle"), ("R", "ring"), ("P", "pinky")):
    BONES += [(nm + "1", f + "1", f + "2", "hand"), (nm + "2", f + "2", f + "3", nm + "1"),
              (nm + "3", f + "3", f + "4", nm + "2")]


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def P(name, side):
    x, y, z = J[name][0]
    return Vector((x * side, y, z))


def build(side):
    sfx = ".R" if side > 0 else ".L"
    # ----- peau : volumes qui se chevauchent, fusionnés ensuite en une seule surface -----
    # chaînes sans embranchement (bras, pouce, chaque doigt) : sommets + modificateur Skin
    chains = [["S", "E", "F", "W", "Wp"], ["Tb", "T1", "T2", "T3", "T4"]]
    extra = {"Tb": ((-.013, .557, -.009), .015, .0105), "Wp": ((.001, .578, -.003), .030, .0125)}
    for f in "IMRP":
        x = J[f + "1"][0][0]
        extra[f + "b"] = ((x, .612, -.001), J[f + "1"][1], J[f + "1"][2])
        chains.append([f + "b", f + "1", f + "2", f + "3", f + "4"])
    JJ = {**J, **extra}
    parts = []
    for ch in chains:
        me = bpy.data.meshes.new("chaine")
        x, y, z = zip(*[JJ[n][0] for n in ch])
        me.from_pydata([Vector((JJ[n][0][0] * side, JJ[n][0][1], JJ[n][0][2])) for n in ch],
                       [(k, k + 1) for k in range(len(ch) - 1)], [])
        o = bpy.data.objects.new("chaine", me)
        bpy.context.collection.objects.link(o)
        sk = o.modifiers.new("skin", "SKIN")
        sk.use_smooth_shade = True
        for k, n in enumerate(ch):
            r = me.skin_vertices[0].data[k]
            r.radius = (JJ[n][1], JJ[n][2])
            r.use_root = k == 0
        o.modifiers.new("lisse", "SUBSURF").levels = 2
        parts.append(o)
    # paume : pavé arrondi, plus étroit au poignet
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1)
    y0, y1 = .546, .632
    for v in bm.verts:
        t = v.co.y + .5
        v.co = Vector((v.co.x * .078 * (.8 + .2 * t) + .002 * side, y0 + t * (y1 - y0), v.co.z * .025 - .003))
    bmesh.ops.bevel(bm, geom=list(bm.edges) + list(bm.verts), offset=.0095, segments=5, profile=.5, affect="EDGES")
    me = bpy.data.meshes.new("paume")
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new("paume", me)
    bpy.context.collection.objects.link(o)
    parts.append(o)
    # éminences de la paume (base du pouce, bord de l'auriculaire)
    for (cx, cy, cz), (rx, ry, rz), rot in (((-.022, .574, -.010), (.018, .028, .013), -.5),
                                             ((.027, .585, -.009), (.013, .032, .010), .1)):
        bm = bmesh.new()
        bmesh.ops.create_uvsphere(bm, u_segments=24, v_segments=16, radius=1)
        for v in bm.verts:
            v.co = Vector((v.co.x * rx, v.co.y * ry, v.co.z * rz))
            v.co.rotate(Matrix.Rotation(rot * side, 3, "Z"))
            v.co += Vector((cx * side, cy, cz))
        me = bpy.data.meshes.new("bosse")
        bm.to_mesh(me)
        bm.free()
        o = bpy.data.objects.new("bosse", me)
        bpy.context.collection.objects.link(o)
        parts.append(o)
    bpy.ops.object.select_all(action="DESELECT")
    for o in parts:
        o.select_set(True)
    bpy.context.view_layer.objects.active = parts[0]
    bpy.ops.object.convert(target="MESH")
    bpy.ops.object.join()
    ob = bpy.context.view_layer.objects.active
    ob.name = "bras" + sfx
    me = ob.data
    me.name = "peau" + sfx
    # remaillage voxel : une seule surface propre, sans pli aux embranchements (paume, pouce)
    rem = ob.modifiers.new("refait", "REMESH")
    rem.mode = "VOXEL"
    rem.voxel_size = .0014
    bpy.ops.object.modifier_apply(modifier="refait")
    sm = ob.modifiers.new("adoucit", "SMOOTH")
    sm.factor, sm.iterations = .5, 4
    bpy.ops.object.modifier_apply(modifier="adoucit")
    dec = ob.modifiers.new("allege", "DECIMATE")
    dec.ratio = 3600 / len(me.polygons)
    bpy.ops.object.modifier_apply(modifier="allege")
    # le modificateur Skin oriente parfois mal les faces aux embranchements : on les retourne vers l'extérieur
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bmesh.ops.dissolve_degenerate(bm, edges=bm.edges, dist=1e-6)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()
    me.validate()
    bpy.ops.object.shade_smooth()

    # ----- couleurs : ongles et paume -----
    col = me.color_attributes.new("Col", "BYTE_COLOR", "POINT")
    tips = {f: (P(f + "3", side), P(f + "4", side)) for f in "TIMRP"}
    for v in me.vertices:
        c = SKIN
        p = v.co
        for f, (a, b) in tips.items():
            ab = b - a
            t = (p - a).dot(ab) / ab.length_squared
            if .25 < t < 1.25:
                axis = a + ab * min(t, 1)
                rel = p - axis
                if rel.length < .016:
                    up = Vector((0, 0, 1)) if f != "T" else Vector((side * -.5, 0, .85)).normalized()
                    if rel.normalized().dot(up) > .35 and t > .35:
                        c = NAIL
        if c is SKIN and p.y > .56 and p.y < .645 and p.z < -.006 and abs(p.x) < .045:
            c = PALM
        col.data[v.index].color = c

    mat = bpy.data.materials.new("peau")
    mat.diffuse_color = SKIN
    me.materials.append(mat)

    # ----- squelette -----
    arm = bpy.data.armatures.new("squelette" + sfx)
    ao = bpy.data.objects.new("rig" + sfx, arm)
    bpy.context.collection.objects.link(ao)
    bpy.ops.object.select_all(action="DESELECT")
    bpy.context.view_layer.objects.active = ao
    ao.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT")
    eb = {}
    for nm, h, t, par in BONES:
        b = arm.edit_bones.new(nm + sfx)
        b.head, b.tail = P(h, side), P(t, side)
        b.roll = 0
        if par:
            b.parent = eb[par]
            b.use_connect = (b.head - eb[par].tail).length < 1e-6
        eb[nm] = b
    # petits os terminaux (sans influence) : ils donnent la position du bout de chaque doigt
    for f, nm in (("T", "thumb"), ("I", "index"), ("M", "middle"), ("R", "ring"), ("P", "pinky")):
        b = arm.edit_bones.new(nm + "4" + sfx)
        d = (P(f + "4", side) - P(f + "3", side)).normalized()
        b.head, b.tail = P(f + "4", side), P(f + "4", side) + d * .01
        b.parent = eb[nm + "3"]
        b.use_connect = True
        b.use_deform = False
    bpy.ops.object.mode_set(mode="OBJECT")

    # ----- poids automatiques (chaleur des os) -----
    bpy.ops.object.select_all(action="DESELECT")
    ob.select_set(True)
    ao.select_set(True)
    bpy.context.view_layer.objects.active = ao
    bpy.ops.object.parent_set(type="ARMATURE_AUTO")
    nog = sum(1 for v in me.vertices if not v.groups)
    print("bras", sfx, ":", len(me.vertices), "sommets,", len(me.polygons), "faces,", nog, "sans poids")
    if nog:
        raise SystemExit("poids automatiques incomplets")
    return ob, ao


reset()
objs = []
for side in (1, -1):
    objs += build(side)
bpy.ops.object.select_all(action="DESELECT")
for o in objs:
    o.select_set(True)
bpy.ops.export_scene.gltf(filepath=OUT, export_format="GLB", use_selection=True, export_yup=True,
                          export_skins=True, export_def_bones=False, export_animations=False,
                          export_morph=False, export_apply=False, export_vertex_color="ACTIVE",
                          export_all_vertex_colors=False, export_materials="NONE",
                          export_texcoords=False)
print("écrit", OUT)
