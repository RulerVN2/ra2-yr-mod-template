"""Dung 10 cong trinh Anh bang Blender theo chuan RA2.

Chay: python tools/england/build.py <unittem.pal> <thu muc ra> [TEN ...] [--quick]
(unittem.pal lay tu game cua ban, khong commit)

Chuan: o 60x30, tam khung anh = goc tren cua nen mong; bang mau don vi, mau phe o 16-31;
<ten>.shp = binh thuong, hong, do nat (rieng ENSH: trong, hong, co linh, co linh va hong) + bong;
<ten>mk.shp = 20 khung xay + bong. --quick chi dung khung binh thuong de xem thu.
"""
import math, os, random, struct, sys, tempfile
import numpy as np
from PIL import Image

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import bpy
from make_hud_xoviet import ghi_shp, bang_mau

L = 30 * math.sqrt(2)                 # canh mot o trong khong gian dung: chieu len man hinh thanh (30, 15)
ZK = 1 / math.cos(math.radians(30))   # z tinh bang diem anh man hinh
SS, BUILD = 3, 20

# ---------------------------------------------------------------- vat lieu
STYLE = dict(                          # mau sRGB, mau mach, co vien (ngang, cao), do nhieu
    stone=((204, 190, 158), (112, 98, 78), (7, 4), .2), stone2=((168, 154, 130), (86, 76, 62), (9, 5), .24),
    plaster=((216, 214, 192), None, None, .12), timber=((76, 44, 24), None, None, .22),
    wood=((148, 104, 60), (86, 56, 32), (14, 3.4), .18), plank=((166, 124, 76), (100, 70, 42), (3.6, 30), .15),
    slate=((56, 104, 130), (18, 40, 54), (4, 3.2), .24), thatch=((204, 160, 76), (112, 80, 34), (2, 7), .4),
    dirt=((112, 100, 74), (84, 76, 58), (9, 7), .28), dark=((34, 26, 22), None, None, 0), iron=((88, 90, 100), None, None, .1),
    gold=((216, 170, 52), None, None, 0), glass=((52, 68, 92), None, None, 0), water=((70, 120, 170), None, None, .3),
    sack=((190, 168, 120), None, None, .25), canvas=((224, 214, 190), None, None, .08), team=((190, 34, 30), None, None, .06),
    fire=((255, 150, 40), None, None, .35), scaffold=((150, 112, 66), None, None, .15))
MATS, CUTS = {}, []
OCCLUDE = [False]                       # build() bat len khi dung cong trinh


def lin(c):
    return tuple(((v / 255 + .055) / 1.055) ** 2.4 if v > 10.3 else v / 255 / 12.92 for v in c) + (1,)


def material(name):
    if name in MATS: return MATS[name]
    col, seam, size, grain = STYLE[name]
    m = bpy.data.materials.new(name); m.use_nodes = True
    N, K = m.node_tree.nodes, m.node_tree.links
    N.clear()
    out = N.new('ShaderNodeOutputMaterial'); bsdf = N.new('ShaderNodeBsdfPrincipled')
    bsdf.inputs['Roughness'].default_value = .45 if name in ('iron', 'gold', 'glass', 'water') else .85
    bsdf.inputs['Metallic'].default_value = .6 if name in ('iron', 'gold') else 0
    geo = N.new('ShaderNodeNewGeometry'); xyz = N.new('ShaderNodeSeparateXYZ'); K.new(geo.outputs['Position'], xyz.inputs[0])

    def math_(op, a, b=None):
        n = N.new('ShaderNodeMath'); n.operation = op
        for i, v in enumerate((a, b)):
            if v is None: continue
            if isinstance(v, (int, float)): n.inputs[i].default_value = v
            else: K.new(v, n.inputs[i])
        return n.outputs[0]

    colour = None
    if seam:
        uv = N.new('ShaderNodeCombineXYZ')
        flat = math_('ADD', xyz.outputs[0], xyz.outputs[1])
        K.new(flat, uv.inputs[0]); K.new(xyz.outputs[1 if name == 'dirt' else 2], uv.inputs[1])
        if name == 'dirt': K.new(xyz.outputs[0], uv.inputs[0])
        br = N.new('ShaderNodeTexBrick')
        br.inputs['Color1'].default_value = lin(col)
        br.inputs['Color2'].default_value = lin(tuple(int(v * .84) for v in col))
        br.inputs['Mortar'].default_value = lin(seam)
        br.inputs['Scale'].default_value = 1; br.inputs['Mortar Size'].default_value = .55
        br.inputs['Brick Width'].default_value = size[0]; br.inputs['Row Height'].default_value = size[1]
        K.new(uv.outputs[0], br.inputs['Vector']); colour = br.outputs['Color']
    no = N.new('ShaderNodeTexNoise'); no.inputs['Scale'].default_value = .22; no.inputs['Detail'].default_value = 2
    K.new(geo.outputs['Position'], no.inputs['Vector'])
    fac = math_('ADD', math_('MULTIPLY', math_('SUBTRACT', no.outputs['Fac'], .5), grain * 3), 1)
    mul = N.new('ShaderNodeVectorMath'); mul.operation = 'SCALE'
    if colour is None: mul.inputs[0].default_value = lin(col)[:3]
    else: K.new(colour, mul.inputs[0])
    K.new(fac, mul.inputs['Scale'])
    K.new(mul.outputs[0], bsdf.inputs['Base Color'])
    if OCCLUDE[0]:                                           # toi dan vao goc, khe, duoi mai hien
        ao = N.new('ShaderNodeAmbientOcclusion'); ao.inputs['Distance'].default_value = 16; ao.samples = 8
        shade = N.new('ShaderNodeVectorMath'); shade.operation = 'SCALE'
        K.new(mul.outputs[0], shade.inputs[0])
        K.new(math_('ADD', math_('MULTIPLY', math_('POWER', ao.outputs['AO'], 1.5), .68), .32), shade.inputs['Scale'])
        K.new(shade.outputs[0], bsdf.inputs['Base Color'])
    if name == 'fire':
        K.new(mul.outputs[0], bsdf.inputs['Emission Color']); bsdf.inputs['Emission Strength'].default_value = 1.6
    cut = N.new('ShaderNodeValue'); cut.name = 'cut_at'; cut.outputs[0].default_value = 1e6; CUTS.append(cut)
    # mat trong (nhin thay khi nha dang xay): mau dat toi, khong den kit
    inner = N.new('ShaderNodeEmission'); inner.inputs[0].default_value = lin((74, 60, 46))
    side = N.new('ShaderNodeMixShader'); K.new(geo.outputs['Backfacing'], side.inputs[0])
    K.new(bsdf.outputs[0], side.inputs[1]); K.new(inner.outputs[0], side.inputs[2])
    mix = N.new('ShaderNodeMixShader'); mix.name = 'cut'; clear = N.new('ShaderNodeBsdfTransparent')
    K.new(math_('GREATER_THAN', xyz.outputs[2], cut.outputs[0]), mix.inputs[0])
    K.new(side.outputs[0], mix.inputs[1]); K.new(clear.outputs[0], mix.inputs[2]); K.new(mix.outputs[0], out.inputs[0])
    MATS[name] = m
    return m


# ---------------------------------------------------------------- hinh khoi (u, v tinh bang o; z bang diem anh)
ZS = [1.]                              # he so cao rieng cua cong trinh dang dung


def P(u, v, z): return (v * L, u * L, z * ZK * ZS[0])


def mesh(verts, faces, mat):
    me = bpy.data.meshes.new('m'); me.from_pydata([P(*p) for p in verts], [], faces); me.update()
    import bmesh
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
    me.materials.append(material(mat))
    o = bpy.data.objects.new('o', me); bpy.context.scene.collection.objects.link(o)
    return o


def prism(bottom, top, mat):
    n = len(bottom)
    faces = [list(range(n))[::-1], [n + i for i in range(n)]]
    faces += [[i, (i + 1) % n, n + (i + 1) % n, n + i] for i in range(n)]
    return mesh(bottom + top, faces, mat)


def box(u0, v0, u1, v1, z0, z1, mat):
    q = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
    if z0 > 0: z0 += .06
    return prism([(u, v, z0) for u, v in q], [(u, v, z1) for u, v in q], mat)


def ring(u, v, r, z, n=14, turn=0):
    return [(u + r * math.cos(2 * math.pi * i / n + turn), v + r * math.sin(2 * math.pi * i / n + turn), z) for i in range(n)]


def cyl(u, v, r, z0, z1, mat, n=14, r2=None):
    return prism(ring(u, v, r, z0, n), ring(u, v, r if r2 is None else r2, z1, n), mat)


def cone(u, v, r, z0, z1, mat, n=14, turn=0):
    verts = ring(u, v, r, z0, n, turn) + [(u, v, z1)]
    return mesh(verts, [[i, (i + 1) % n, n] for i in range(n)] + [list(range(n))[::-1]], mat)


def beam(a, b, t, mat='timber'):
    """thanh vuong noi hai diem (u, v, z), be day t diem anh"""
    import mathutils
    A, B = mathutils.Vector(P(*a)), mathutils.Vector(P(*b)); d = B - A
    side = d.cross(mathutils.Vector((0, 0, 1)))
    if side.length < 1e-3: side = mathutils.Vector((1, 0, 0))
    side.normalize(); up = side.cross(d).normalized()
    q = [side * t / 2 + up * t / 2, -side * t / 2 + up * t / 2, -side * t / 2 - up * t / 2, side * t / 2 - up * t / 2]
    me = bpy.data.meshes.new('b')
    me.from_pydata([tuple(A + x) for x in q] + [tuple(B + x) for x in q], [],
                   [[0, 1, 2, 3], [7, 6, 5, 4]] + [[i, 4 + i, 4 + (i + 1) % 4, (i + 1) % 4] for i in range(4)])
    me.materials.append(material(mat))
    o = bpy.data.objects.new('b', me); bpy.context.scene.collection.objects.link(o)
    return o


def gable(u0, v0, u1, v1, z0, z1, axis='u', roof='slate', wall='plaster', over=.09, timbered=True):
    """mai hai doc; axis = huong cua noc"""
    T = lambda a, b, z: (a, b, z) if axis == 'u' else (b, a, z)
    a0, a1, b0, b1 = (u0, u1, v0, v1) if axis == 'u' else (v0, v1, u0, u1)
    bm = (b0 + b1) / 2
    for a in (a0, a1):
        tri = [(b0, z0 + .06), (b1, z0 + .06), (bm, z1 - 1.5)]
        d = -.02 if a == a1 else .02
        prism([T(a, b, z) for b, z in tri], [T(a + d, b, z) for b, z in tri], wall)
    for b, s in ((b0, -1), (b1, 1)):
        e = b + s * over; drop = z0 - (z1 - z0) * over / max(abs(bm - b), 1e-3)
        lo = [T(a0 - over, e, drop), T(a1 + over, e, drop)]; hi = [T(a1 + over, bm, z1), T(a0 - over, bm, z1)]
        prism(lo + hi, [(u, v, z + 2.6) for u, v, z in lo + hi], roof)
    beam(T(a0 - over, bm, z1 + 3), T(a1 + over, bm, z1 + 3), 2.4)
    if timbered:
        a = a1 + .012
        beam(T(a, b0, z0), T(a, bm, z1 - 1), 2.2); beam(T(a, b1, z0), T(a, bm, z1 - 1), 2.2)
        beam(T(a, bm, z0), T(a, bm, z1 - 1), 1.8); beam(T(a, b0, z0), T(a, b1, z0), 2.4)


# mat nhin thay: 'v' = mat truoc ben trai (v = v1, chay theo u), 'u' = mat truoc ben phai (u = u1, chay theo v)
def F(face, plane, s, out=0.):
    return (s, plane + out) if face == 'v' else (plane + out, s)


def panel(face, plane, s0, s1, z0, z1, mat, depth=.025):
    q = [F(face, plane, s0), F(face, plane, s1), F(face, plane, s1, depth), F(face, plane, s0, depth)]
    return prism([(u, v, z0) for u, v in q], [(u, v, z1) for u, v in q], mat)


def timbers(face, plane, s0, s1, z0, z1, bays, brace=True):
    at = lambda s, z: F(face, plane, s, .018) + (z,)
    for z in (z0, z1): beam(at(s0, z), at(s1, z), 2.2)
    step = (s1 - s0) / bays
    for i in range(bays + 1): beam(at(s0 + i * step, z0), at(s0 + i * step, z1), 2.0)
    if brace:
        for i in range(bays):
            a, b = s0 + i * step, s0 + (i + 1) * step
            beam(at(a, z0), at(b, z1), 1.4) if i % 2 == 0 else beam(at(a, z1), at(b, z0), 1.4)


def window(face, plane, s, z, w=.13, h=9, frame='timber'):
    panel(face, plane, s - w / 2 - .025, s + w / 2 + .025, z - 1.5, z + h + 1.5, frame, .03)
    panel(face, plane, s - w / 2, s + w / 2, z, z + h, 'glass', .045)


def arch(face, plane, s, z, w, h, frame='stone2', fill='dark'):
    for k, (grow, depth, mat) in enumerate(((.05, .03, frame), (0, .05, fill))):
        pts = [(s - w / 2 - grow, z)]
        for i in range(9):
            a = math.pi * (1 - i / 8)
            pts.append((s + (w / 2 + grow) * math.cos(a), z + h - 7 + (7 + grow * 30) * math.sin(a)))
        pts.append((s + w / 2 + grow, z))
        prism([F(face, plane, a) + (b,) for a, b in pts], [F(face, plane, a, depth) + (b,) for a, b in pts], mat)


def banner(face, plane, s, z, w=.17, h=18):
    at = lambda a, zz: F(face, plane, a, .07) + (zz,)
    pts = [(s - w / 2, z + h), (s + w / 2, z + h), (s + w / 2, z + 3), (s, z), (s - w / 2, z + 3)]
    prism([F(face, plane, a, .04) + (b,) for a, b in pts], [F(face, plane, a, .065) + (b,) for a, b in pts], 'team')
    beam(at(s - w / 2 - .02, z + h), at(s + w / 2 + .02, z + h), 1.6, 'gold')
    for k in (5, 9, 13): panel(face, plane, s - w / 5, s + w / 5, z + k, z + k + 1.6, 'gold', .08)


def awning(face, plane, s0, s1, z, out=.3, drop=6):
    n = max(2, int(round((s1 - s0) / .11)))
    for i in range(n):
        a, b = s0 + (s1 - s0) * i / n, s0 + (s1 - s0) * (i + 1) / n
        q = [F(face, plane, a) + (z,), F(face, plane, b) + (z,), F(face, plane, b, out) + (z - drop,), F(face, plane, a, out) + (z - drop,)]
        prism(q, [(u, v, zz + 1.8) for u, v, zz in q], 'team' if i % 3 != 2 else 'canvas')
    for s in (s0, s1): beam(F(face, plane, s, out) + (0,), F(face, plane, s, out) + (z - drop,), 1.8)


def flag(u, v, z, h=22):
    beam((u, v, z), (u, v, z + h), 1.8, 'iron'); cyl(u, v, .025, z + h, z + h + 3, 'gold', 6)
    pts = [(0, h), (.2, h - 2), (.34, h - 1), (.34, h - 10), (.2, h - 11), (0, h - 9)]
    prism([(u + a, v - .004, z + b) for a, b in pts], [(u + a, v + .02, z + b) for a, b in pts], 'team')
    box(u + .07, v + .02, u + .2, v + .03, z + h - 7, z + h - 5, 'gold')


def merlons_ring(u, v, r, z, n=10, mat='stone'):
    cyl(u, v, r, z, z + 3, mat)
    for i in range(n):
        a = 2 * math.pi * i / n
        cu, cv = u + (r - .045) * math.cos(a), v + (r - .045) * math.sin(a)
        box(cu - .055, cv - .055, cu + .055, cv + .055, z + 3, z + 9, mat)


def merlons_box(u0, v0, u1, v1, z, mat='stone'):
    box(u0 - .04, v0 - .04, u1 + .04, v1 + .04, z, z + 3, mat)
    for (a0, b0), (a1, b1) in (((u0, v0), (u1, v0)), ((u1, v0), (u1, v1)), ((u1, v1), (u0, v1)), ((u0, v1), (u0, v0))):
        n = max(2, int(round(math.hypot(a1 - a0, b1 - b0) / .22)))
        for i in range(n):
            t = i / n; u, v = a0 + (a1 - a0) * t, b0 + (b1 - b0) * t
            box(u - .055, v - .055, u + .055, v + .055, z + 3, z + 9, mat)


def chimney(u, v, z0, z1, s=.1):
    box(u - s, v - s, u + s, v + s, z0, z1, 'stone2'); box(u - s - .03, v - s - .03, u + s + .03, v + s + .03, z1, z1 + 3, 'stone')
    box(u - s / 2, v - s / 2, u + s / 2, v + s / 2, z1 + 3, z1 + 4, 'dark')


def barrel(u, v, z=0):
    cyl(u, v, .085, z, z + 5, 'wood', 10, .105); cyl(u, v, .105, z + 5, z + 10, 'wood', 10, .085)
    for k in (2, 8): cyl(u, v, .108, z + k, z + k + 1.2, 'iron', 10)


def crate(u, v, s=.12, z=0, h=10):
    box(u - s, v - s, u + s, v + s, z, z + h, 'plank')
    for a, b in ((-s, -s), (s, -s), (s, s), (-s, s)): beam((u + a, v + b, z), (u + a, v + b, z + h), 1.6)
    beam((u - s, v + s + .01, z), (u + s, v + s + .01, z + h), 1.4)


def sack(u, v, z=0):
    cyl(u, v, .1, z, z + 5, 'sack', 8, .085); cone(u, v, .085, z + 5, z + 9, 'sack', 8)


def log(u0, v, u1, z, r=3.4):
    ry = r / L
    ends = [[(u, v + ry * math.cos(2 * math.pi * i / 8), z + r * math.sin(2 * math.pi * i / 8)) for i in range(8)] for u in (u0, u1)]
    prism(ends[0], ends[1], 'timber')
    end = [(v + ry * .7 * math.cos(2 * math.pi * i / 8), z + r * .7 * math.sin(2 * math.pi * i / 8)) for i in range(8)]
    prism([(u1, a, b) for a, b in end], [(u1 + .012, a, b) for a, b in end], 'plank')


def wheel(face, plane, s, z, r, spokes=8, t=2.4, mat='timber'):
    rs = r / L
    pts = [F(face, plane, s + rs * math.cos(2 * math.pi * i / 16)) + (z + r * math.sin(2 * math.pi * i / 16),) for i in range(16)]
    for i in range(16): beam(pts[i], pts[(i + 1) % 16], t, mat)
    for i in range(0, 16, 16 // spokes): beam(F(face, plane, s) + (z,), pts[i], t * .7, mat)


def fence(u0, v0, u1, v1, h=9):
    n = max(1, int(round(math.hypot(u1 - u0, v1 - v0) / .2)))
    for i in range(n + 1):
        u, v = u0 + (u1 - u0) * i / n, v0 + (v1 - v0) * i / n
        beam((u, v, 0), (u, v, h), 2.0)
    for z in (h * .45, h * .85): beam((u0, v0, z), (u1, v1, z), 1.4, 'wood')


def tent(u, v, r=.22, z=0):
    cyl(u, v, r, z, z + 9, 'team', 8)
    cone(u, v, r + .05, z + 9, z + 25, 'team', 8)
    for i in range(0, 8, 2):
        a = 2 * math.pi * i / 8
        beam((u + (r + .05) * math.cos(a), v + (r + .05) * math.sin(a), z + 9.5), (u, v, z + 25.5), 1.6, 'canvas')
    flag(u, v, z + 22, 9)


def yard(n, m, mat='dirt'):
    """san: vien lom chom, nam gon trong nen mong"""
    rng = random.Random(n * 31 + m)
    pts = []
    for (a0, b0), (a1, b1) in (((0, 0), (n, 0)), ((n, 0), (n, m)), ((n, m), (0, m)), ((0, m), (0, 0))):
        k = int(math.hypot(a1 - a0, b1 - b0) * 5)
        for i in range(k):
            u, v = a0 + (a1 - a0) * i / k, b0 + (b1 - b0) * i / k
            ins = rng.uniform(.03, .13)
            pts.append((min(max(u, ins), n - ins), min(max(v, ins), m - ins)))
    prism([(u, v, 0) for u, v in pts], [(u, v, 1.5) for u, v in pts], mat)


# ---------------------------------------------------------------- tung cong trinh
def house(u0, v0, u1, v1, base, wall, ridge, axis='u', roof='slate', stone='stone', body='plaster'):
    box(u0, v0, u1, v1, 0, base, stone)
    box(u0, v0, u1, v1, base, wall, body)
    if body == 'plaster':
        timbers('v', v1, u0, u1, base, wall, max(2, int((u1 - u0) / .36)))
        timbers('u', u1, v0, v1, base, wall, max(2, int((v1 - v0) / .36)))
    box(u0 + .01, v0 + .01, u1 - .01, v1 - .01, wall, wall + .3, 'plank')
    gable(u0, v0, u1, v1, wall, ridge, axis, roof, body, timbered=body == 'plaster')


def ENTC():
    yard(3, 3)
    house(.3, .35, 2.55, 1.75, 16, 40, 66, 'u')
    for u0 in (.4, 1.6):
        house(u0, 1.6, u0 + .75, 2.3, 16, 38, 60, 'v')
        window('v', 2.3, u0 + .2, 21); window('v', 2.3, u0 + .55, 21); window('v', 2.3, u0 + .375, 42, .14, 8)
        banner('v', 2.3, u0 + .09, 6, .13, 15)
    arch('v', 2.3, 1.975, 0, .34, 19, fill='timber')
    awning('v', 2.3, 1.15, 1.6, 27, .32)
    arch('v', 1.75, 1.375, 0, .28, 17)
    for s in (.55, .95): window('u', 2.55, s + .1, 21)
    banner('u', 2.55, 1.55, 6)
    # thap dong ho
    box(1.15, .45, 1.75, 1.05, 30, 92, 'stone'); merlons_box(1.15, .45, 1.75, 1.05, 92)
    cone(1.45, .75, .34, 101, 130, 'slate', 4, math.pi / 4); flag(1.45, .75, 127, 12)
    for face, plane, s in (('v', 1.05, 1.45), ('u', 1.75, .75)):
        arch(face, plane, s, 70, .2, 17); panel(face, plane, s - .11, s + .11, 56, 66, 'canvas', .04)
        beam(F(face, plane, s, .06) + (61,), F(face, plane, s, .06) + (65,), 1.2, 'dark')
    for i in range(3): box(1.75 - i * .05, 2.3, 2.2 + i * .05, 2.42 + (2 - i) * .1, 0, 2.5 * (i + 1), 'stone2')
    barrel(2.75, 1.3); barrel(2.72, 1.55)


def ENLM():
    yard(2, 2)
    box(.2, .2, 1.45, 1.05, 0, 9, 'stone')
    box(.2, .2, 1.45, .45, 9, 34, 'wood')
    for u in (.22, .84, 1.43):
        for v in (.45, 1.03): beam((u, v, 0), (u, v, 34), 3.4)
    gable(.2, .2, 1.45, 1.05, 34, 58, 'u', 'slate', 'plaster')
    awning('v', 1.05, .25, .95, 27, .38)
    wheel('u', 1.66, .62, 23, 21, 8, 3.2); wheel('u', 1.8, .62, 23, 21, 8, 3.2)
    for i in range(10):
        a = 2 * math.pi * i / 10; s = .62 + 21 / L * math.cos(a); z = 23 + 21 * math.sin(a)
        beam((1.62, s, z), (1.85, s, z), 3.6, 'wood')
    beam((1.45, .62, 23), (1.9, .62, 23), 3, 'iron')
    box(1.55, .1, 1.95, 1.4, 1.5, 3, 'water'); box(1.95, .1, 2 - .02, 1.4, 0, 7, 'stone2')
    for i, z in enumerate((5, 5, 5)): log(.2, 1.35 + i * .17, .95, z)
    for i in range(2): log(.2, 1.43 + i * .17, .95, 11)
    cyl(1.2, 1.45, .03, 6, 8, 'iron')
    box(1.05, 1.3, 1.45, 1.62, 0, 8, 'wood'); wheel('v', 1.47, 1.25, 13, 7, 8, 2, 'iron')
    chimney(.45, .35, 34, 62, .08)


def ENWH():
    yard(3, 3)
    box(.3, .35, 2.45, 2.0, 0, 30, 'stone')
    gable(.3, .35, 2.45, 2.0, 30, 70, 'v', 'slate', 'plaster', timbered=True)
    for u in (.82, 1.82):
        arch('v', 2.0, u, 0, .6, 30)
        for d in (-.14, 0, .14): beam((u + d, 2.06, 0), (u + d, 2.06, 25), 2.2, 'wood')
        beam((u - .28, 2.07, 13), (u + .28, 2.07, 13), 2, 'iron')
    banner('v', 2.015, 1.32, 24, .2, 22)
    arch('u', 2.45, .9, 0, .4, 22, fill='timber'); awning('u', 2.45, 1.2, 1.9, 27, .34)
    window('u', 2.45, .6, 15, .16, 10, 'stone2')
    crate(2.15, 2.45, .14, 0, 13); crate(1.82, 2.6, .12, 0, 10); crate(2.16, 2.45, .09, 13, 8)
    for u, v in ((.35, 2.3), (.6, 2.35), (.45, 2.55)): barrel(u, v)
    for u, v in ((.95, 2.45), (1.2, 2.55), (1.08, 2.3)): sack(u, v)
    crate(2.75, 1.5); barrel(2.72, 1.9)


def ENBR():
    yard(3, 3)
    house(.25, .35, 2.75, 1.45, 24, 44, 72, 'u')
    for u in (.5, .95, 2.05, 2.5): window('v', 1.45, u, 28); window('v', 1.45, u, 8, .12, 9, 'stone2')
    window('v', 1.45, 1.5, 29, .18)
    arch('v', 1.45, 1.5, 0, .36, 22, fill='timber')
    for s in (.65, 1.1): window('u', 2.75, s, 28)
    banner('v', 1.45, 1.22, 8); banner('v', 1.45, 1.78, 8); banner('u', 2.75, .9, 3, .2, 20)
    for u in (.8, 1.9):
        house(u, 1.0, u + .34, 1.5, 0, 56, 68, 'v', body='plaster') if False else None
        box(u, 1.05, u + .34, 1.35, 46, 60, 'plaster'); gable(u, 1.05, u + .34, 1.35, 60, 72, 'v', timbered=True)
        window('v', 1.35, u + .17, 49, .11, 8)
    chimney(.4, .7, 50, 84); chimney(2.6, .7, 50, 84)
    tent(.55, 2.35, .25); tent(2.5, 2.2, .25)
    for u in (1.05, 1.95):
        for d in (0, .42): beam((u + d, 2.25, 0), (u + d, 2.25, 13), 2)
        beam((u, 2.25, 11), (u + .42, 2.25, 11), 1.6)
        for k in range(4):
            x = u + .06 + k * .1
            beam((x, 2.42, 0), (x, 2.2, 24), 1.3, 'iron'); cone(x, 2.2, .025, 23, 29, 'iron', 4)
    for u in (1.45, 1.68):
        cyl(u, 2.62, .1, 2, 4, 'canvas', 10); box(u - .02, 2.54, u + .02, 2.7, 4, 5, 'team')


def cottage(u0, v0, u1, v1, axis):
    house(u0, v0, u1, v1, 8, 25, 52, axis, 'thatch')


def ENST():
    yard(3, 3)
    cottage(.25, .35, 1.45, 1.55, 'v')
    arch('v', 1.55, .85, 0, .3, 17, 'timber', 'wood'); window('v', 1.55, .48, 10, .12, 8)
    window('v', 1.55, 1.22, 10, .12, 8); banner('v', 1.55, .85, 26, .18, 17)
    window('u', 1.45, .9, 10)
    cottage(1.85, .25, 2.7, 1.15, 'u')
    window('v', 1.15, 2.05, 10); arch('v', 1.15, 2.45, 0, .22, 15, 'timber', 'wood')
    chimney(.5, .6, 30, 66); chimney(2.1, .5, 30, 62, .08)
    awning('u', 1.45, .75, 1.5, 22, .42)
    # xe cho bao
    box(1.45, 2.05, 2.35, 2.45, 8, 13, 'wood')
    for u, z in ((1.62, 13), (1.88, 13), (2.14, 13), (1.75, 19), (2.0, 19)): sack(u, 2.25, z)
    wheel('v', 2.5, 1.65, 9, 9); wheel('v', 2.5, 2.2, 9, 9)
    beam((2.35, 2.15, 10), (2.75, 2.15, 2), 2); beam((2.35, 2.38, 10), (2.75, 2.38, 2), 2)
    barrel(.45, 2.0); barrel(.7, 2.1); sack(.95, 1.95); crate(1.1, 2.4, .11)
    fence(.15, 1.75, .15, 2.85); fence(.15, 2.85, 1.2, 2.85); fence(2.85, .3, 2.85, 2.4)


def ENBS():
    yard(2, 2)
    box(.2, .2, 1.55, .5, 0, 34, 'stone'); box(.2, .2, .45, 1.2, 0, 34, 'stone')
    for u, v in ((.45, 1.2), (1.0, 1.2), (1.53, 1.2), (1.53, .5)): beam((u, v, 0), (u, v, 34), 3.6)
    beam((.45, 1.2, 33), (1.53, 1.2, 33), 3); beam((1.53, .5, 33), (1.53, 1.2, 33), 3)
    gable(.2, .2, 1.55, 1.2, 34, 57, 'u', 'slate', 'plaster')
    # lo ren
    box(.85, .5, 1.45, .85, 0, 14, 'stone2'); arch('v', .85, 1.15, 2, .42, 13, 'stone', 'dark')
    panel('v', .85, 1.0, 1.3, 3, 10, 'fire', .07); box(.95, .55, 1.35, .8, 14, 16, 'fire')
    box(.9, .48, 1.4, .8, 26, 34, 'stone2'); chimney(1.15, .45, 34, 74, .17)
    awning('v', 1.2, .2, .95, 28, .36)
    box(.85, 1.55, 1.0, 1.66, 0, 8, 'timber'); box(.76, 1.53, 1.12, 1.68, 8, 12, 'iron')
    wheel('v', 1.6, .42, 10, 8, 8, 2.6, 'stone'); beam((.28, 1.6, 0), (.42, 1.6, 10), 2); beam((.56, 1.6, 0), (.42, 1.6, 10), 2)
    barrel(1.75, .95); crate(1.75, 1.35, .1, 0, 8)
    banner('u', 1.55, .35, 14, .15, 15)


def ENSW():
    yard(3, 3)
    for k in range(9): box(.15, 1.0 + k * .2, 1.75, 1.18 + k * .2, 1.5, 3, 'plank')
    house(1.7, .25, 2.8, 1.65, 18, 36, 62, 'v')
    arch('v', 1.65, 2.25, 0, .5, 26); awning('u', 2.8, .45, 1.45, 27, .15)
    window('u', 2.8, .65, 8); window('u', 2.8, 1.25, 8); banner('v', 1.65, 1.85, 10, .14, 17)
    chimney(2.5, .55, 40, 72)
    # khung may ban da
    for v in (.55, 1.35):
        beam((.35, v, 2), (.85, v, 76), 4.6, 'wood'); beam((1.35, v, 2), (.85, v, 76), 4.6, 'wood')
        beam((.25, v, 3), (1.45, v, 3), 4.6, 'wood'); beam((.55, v, 32), (1.15, v, 32), 3, 'wood')
    beam((.85, .45, 76), (.85, 1.45, 76), 4.6, 'timber')
    beam((.3, .95, 96), (1.55, .95, 62), 4, 'plank')
    box(1.38, .78, 1.72, 1.12, 36, 54, 'wood'); beam((1.55, .95, 62), (1.55, .95, 54), 1.6, 'iron')
    beam((.3, .95, 96), (.35, 1.15, 46), 1.2, 'sack'); cyl(.35, 1.15, .07, 42, 48, 'stone2', 8)
    for s in (.5, 1.15): wheel('v', 1.55, s, 11, 10, 8, 3)
    wheel('v', 2.55, 2.35, 13, 12, 8, 3); wheel('v', 2.55, 1.85, 13, 12, 8, 3); box(1.75, 2.2, 2.65, 2.5, 12, 16, 'wood')
    log(1.9, 2.0, 2.7, 4); log(1.9, 2.15, 2.7, 4); log(.3, 2.75, 1.3, 5)
    crate(.35, 2.35); flag(2.8, 2.8, 0, 36)


def ENUN():
    yard(3, 3)
    box(.3, .45, 2.7, 1.9, 0, 46, 'stone')
    gable(.3, .45, 2.7, 1.9, 46, 78, 'u', 'slate', 'stone', timbered=False)
    box(1.05, 1.7, 1.95, 2.3, 0, 52, 'stone'); gable(1.05, 1.7, 1.95, 2.3, 52, 80, 'v', 'slate', 'stone', timbered=False)
    arch('v', 2.3, 1.5, 24, .36, 26, 'plaster', 'glass'); arch('v', 2.3, 1.5, 0, .34, 19, 'plaster', 'timber')
    beam((1.5, 2.38, 24), (1.5, 2.38, 50), 1.2, 'plaster')
    for u in (.55, .85, 2.15, 2.45): arch('v', 1.9, u, 13, .17, 27, 'plaster', 'glass')
    for s in (.75, 1.15, 1.6): arch('u', 2.7, s, 13, .18, 27, 'plaster', 'glass')
    awning('v', 1.9, .35, 1.0, 14, .3, 4); awning('v', 1.9, 2.0, 2.65, 14, .3, 4)
    banner('v', 2.3, 1.14, 22, .13, 20); banner('v', 2.3, 1.86, 22, .13, 20)
    pin = [(u, v, 58) for u in (.33, 1.0, 2.0, 2.67) for v in (1.93,)] + [(2.72, .45, 58), (2.72, 1.18, 58), (1.05, 2.32, 66), (1.95, 2.32, 66), (.3, .45, 58)]
    for u, v, z in pin:
        box(u - .07, v - .07, u + .07, v + .07, 0, z, 'stone'); cone(u, v, .11, z, z + 17, 'stone2', 4, math.pi / 4)
    box(1.2, .55, 1.8, 1.15, 46, 108, 'stone'); merlons_box(1.2, .55, 1.8, 1.15, 108)
    arch('v', 1.15, 1.5, 80, .22, 20, 'plaster', 'glass'); arch('u', 1.8, .85, 80, .22, 20, 'plaster', 'glass')
    for u, v in ((1.2, .55), (1.8, .55), (1.8, 1.15), (1.2, 1.15)): cone(u, v, .08, 114, 132, 'stone2', 4, math.pi / 4)
    cone(1.5, .85, .3, 117, 156, 'slate', 4, math.pi / 4); cyl(1.5, .85, .025, 154, 164, 'gold', 6)
    box(1.44, .845, 1.56, .855, 159, 161, 'gold')
    for i in range(3): box(1.2 - i * .04, 2.3, 1.8 + i * .04, 2.45 + (2 - i) * .1, 0, 2.5 * (i + 1), 'stone2')


def ENGT():
    ZS[0] = .72
    yard(1, 1, 'dirt')
    cyl(.5, .5, .4, 0, 10, 'stone2', 16, .36); cyl(.5, .5, .33, 10, 62, 'stone', 16, .29)
    arch('v', .815, .5, 0, .24, 17, 'stone2', 'timber')
    banner('v', .79, .5, 30, .2, 22)
    window('u', .8, .5, 36, .07, 10, 'stone2')
    cyl(.5, .5, .31, 62, 66, 'timber', 16, .44); cyl(.5, .5, .44, 66, 80, 'wood', 16)
    for i in range(16):
        a = 2 * math.pi * i / 16
        beam((.5 + .445 * math.cos(a), .5 + .445 * math.sin(a), 66), (.5 + .445 * math.cos(a), .5 + .445 * math.sin(a), 80), 2)
    for k in (70, 72): cyl(.5, .5, .446, k, k + .8, 'dark', 16)
    merlons_ring(.5, .5, .47, 80, 10)
    cyl(.5, .5, .24, 83, 96, 'stone', 12); cone(.5, .5, .36, 95, 122, 'slate', 12)
    flag(.5, .5, 120, 18)


def tower(u, v, h, r=.36):
    cyl(u, v, r + .06, 0, 12, 'stone2', 16, r); cyl(u, v, r, 12, h, 'stone', 16, r - .02)
    cyl(u, v, r - .02, h - 4, h, 'stone', 16, r + .05); merlons_ring(u, v, r + .06, h, 9)
    for z in (h * .42, h * .68):
        panel('v', v + r - .025, u - .03, u + .03, z, z + 10, 'dark'); panel('u', u + r - .025, v - .03, v + .03, z, z + 10, 'dark')


def ENSH(manned=False):
    yard(4, 4)
    tower(.65, .65, 76); tower(3.3, .65, 76)
    box(.65, .5, 3.3, .8, 0, 46, 'stone'); box(.5, .65, .8, 3.3, 0, 46, 'stone')
    merlons_box(.75, .52, 3.2, .76, 46); merlons_box(.52, .75, .76, 3.2, 46)
    box(1.2, 1.15, 2.6, 2.45, 0, 104, 'stone'); merlons_box(1.2, 1.15, 2.6, 2.45, 104)
    box(1.55, 1.45, 2.25, 2.1, 104, 122, 'stone2'); merlons_box(1.55, 1.45, 2.25, 2.1, 122)
    for u in (1.5, 1.9, 2.3): arch('v', 2.45, u, 66, .16, 19, 'stone2', 'glass')
    for s in (1.55, 2.05): arch('u', 2.6, s, 66, .16, 19, 'stone2', 'glass')
    flag(1.9, 1.75, 131, 24)
    box(.65, 3.15, 3.3, 3.45, 0, 46, 'stone'); box(3.15, .65, 3.45, 3.3, 0, 46, 'stone')
    merlons_box(.75, 3.18, 3.2, 3.42, 46); merlons_box(3.18, .75, 3.42, 3.2, 46)
    tower(.65, 3.3, 76); tower(3.3, 3.3, 76)
    for u, v in ((.65, .65), (3.3, .65), (.65, 3.3)): flag(u, v, 79, 24)
    box(1.45, 3.2, 2.5, 3.62, 0, 66, 'stone'); merlons_box(1.45, 3.2, 2.5, 3.62, 66)
    arch('v', 3.62, 1.975, 0, .52, 34, 'stone2', 'dark')
    for k in range(5): beam((1.77 + k * .1, 3.69, 0), (1.77 + k * .1, 3.69, 31), 1.6, 'wood')
    for z in (10, 20): beam((1.73, 3.695, z), (2.22, 3.695, z), 1.4, 'iron')
    banner('v', 3.62, 1.57, 28); banner('v', 3.62, 2.38, 28); banner('u', 3.45, 1.9, 14, .2, 22)
    for i in range(8):
        face, plane, s = ('v', 3.45, (1.05, 1.25, 2.75, 2.95)[i % 4]) if i < 4 else ('u', 3.45, (1.3, 1.6, 2.3, 2.7)[i % 4])
        panel(face, plane, s - .045, s + .045, 22, 35, 'dark')
        if manned:
            panel(face, plane, s - .03, s + .03, 24, 30, 'canvas', .045); panel(face, plane, s - .022, s + .022, 30, 34, 'sack', .05)
    if manned:
        for u in (1.3, 1.9, 2.5): cyl(u, 2.38, .07, 113, 120, 'team', 8); cyl(u, 2.38, .045, 120, 125, 'iron', 8)


# ten: (ham, o rong, o sau, cao nhat tinh bang diem anh)
def ENFM():
    """ruong lua: luong dat, lua chin, kho nho, bu nhin, coi rom"""
    yard(3, 3)
    rng = random.Random(7)
    for row in range(9):
        v = 1.18 + row * .19
        box(.22, v - .055, 2.78, v + .055, 1.5, 3, 'wood')
        u = .28
        while u < 2.74:
            h = rng.uniform(7, 11); du = rng.uniform(-.02, .02); dv = rng.uniform(-.03, .03)
            beam((u, v + dv, 2), (u + du, v + dv, h), 2.2, 'thatch')
            cone(u + du, v + dv, .035, h - 1, h + 4, 'gold', 5)
            u += .085
    house(.3, .22, 1.35, .9, 12, 24, 44, 'u', 'thatch', 'stone2', 'wood')
    arch('v', .9, .82, 0, .34, 17, fill='timber')
    for u, v, r in ((1.75, .45, .2), (2.2, .62, .16)):                     # coi rom
        cyl(u, v, r, 0, 12, 'thatch', 12); cone(u, v, r + .03, 12, 24, 'thatch', 12)
    sack(2.55, .35); sack(2.62, .6); barrel(1.55, .75)
    beam((2.45, 1.05, 0), (2.45, 1.05, 26), 2.2); beam((2.2, 1.05, 19), (2.7, 1.05, 19), 1.8)
    box(2.37, 1.01, 2.53, 1.09, 11, 21, 'team'); cyl(2.45, 1.05, .06, 22, 28, 'sack', 8); cone(2.45, 1.05, .13, 27, 33, 'thatch', 10)
    flag(.22, 1.02, 0, 30)
    fence(.08, 2.92, 2.92, 2.92); fence(2.92, 1.1, 2.92, 2.92); fence(.08, 1.1, .08, 2.92)


SITES = dict(ENFM=(ENFM, 3, 3, 64), ENTC=(ENTC, 3, 3, 144), ENLM=(ENLM, 2, 2, 68), ENWH=(ENWH, 3, 3, 76), ENBR=(ENBR, 3, 3, 90),
             ENST=(ENST, 3, 3, 72), ENBS=(ENBS, 2, 2, 80), ENSW=(ENSW, 3, 3, 100), ENUN=(ENUN, 3, 3, 166),
             ENGT=(ENGT, 1, 1, 102), ENSH=(ENSH, 4, 4, 158))


def canvas(n, m, top):
    half_w = 30 * max(n, m) + 16
    half_h = max(top + 8, 15 * (n + m) + 12)
    return 2 * half_w, 2 * int(half_h)


# ---------------------------------------------------------------- ket xuat
def use_gpu(sc):
    """card NVIDIA dung OptiX nhanh hon nhieu; khong co thi giu CPU"""
    try:
        pr = bpy.context.preferences.addons['cycles'].preferences
        pr.compute_device_type = 'OPTIX'; pr.get_devices()
        if not any(d.type == 'OPTIX' for d in pr.devices): return
        for d in pr.devices: d.use = d.type == 'OPTIX'
        sc.cycles.device = 'GPU'
    except (KeyError, TypeError, RuntimeError):
        pass


def setup(W, H):
    import mathutils
    bpy.ops.wm.read_factory_settings(use_empty=True); MATS.clear(); CUTS.clear(); ZS[0] = 1.
    sc = bpy.context.scene; sc.render.engine = 'CYCLES'; cy = sc.cycles
    use_gpu(sc)
    cy.samples = 24; cy.use_denoising = True; cy.max_bounces = 4; cy.transparent_max_bounces = 32
    sc.render.film_transparent = True; sc.render.resolution_x, sc.render.resolution_y = W * SS, H * SS
    sc.view_settings.view_transform = 'Standard'; sc.render.image_settings.file_format = 'PNG'
    sc.render.image_settings.color_mode = 'RGBA'; cy.pixel_filter_type = 'BOX'; cy.filter_width = 1
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam
    cam.data.type = 'ORTHO'; cam.data.ortho_scale = max(W, H); cam.data.clip_end = 4000
    c = math.cos(math.radians(30)) / math.sqrt(2)
    d = mathutils.Vector((c, c, .5)); cam.location = d * 1500; cam.rotation_euler = d.to_track_quat('Z', 'Y').to_euler()

    def sun(v, energy, angle, col):
        lamp = bpy.data.lights.new('s', 'SUN'); lamp.energy = energy; lamp.angle = math.radians(angle); lamp.color = col
        o = bpy.data.objects.new('s', lamp); sc.collection.objects.link(o)
        o.rotation_euler = mathutils.Vector(v).to_track_quat('Z', 'Y').to_euler()
    sun((.95, .12, .9), 3.6, 4, (1, .95, .86)); sun((.1, .9, .7), .7, 30, (.82, .88, 1))
    w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True
    bg = w.node_tree.nodes['Background']; bg.inputs[0].default_value = (.5, .56, .66, 1); bg.inputs[1].default_value = .5
    return sc


def shoot(sc, path):
    sc.render.filepath = path; bpy.ops.render.render(write_still=True)
    return np.array(Image.open(path).convert('RGBA'), np.float32)


def shrink(a):
    """thu SS lan, nhan alpha truoc de vien khong bi den"""
    h, w = a.shape[0] // SS, a.shape[1] // SS
    al = a[..., 3:] / 255
    rgb = (a[..., :3] * al).reshape(h, SS, w, SS, 3).sum((1, 3))
    s = al.reshape(h, SS, w, SS, 1).sum((1, 3))
    return rgb / np.maximum(s, 1e-6), (s[..., 0] / SS ** 2)


def render_state(sc, tmp):
    """-> (rgb, do phu, mat na mau phe, bong) o co game"""
    objs = [o for o in sc.collection.objects if o.type == 'MESH']
    rgb, cover = shrink(shoot(sc, tmp + '/c.png'))
    # mat na mau phe: moi vat lieu phat sang (do) hoac den, giu nguyen phan cat khi dang xay
    saved = []
    for name, m in MATS.items():
        N, K = m.node_tree.nodes, m.node_tree.links
        mix = N['cut']
        old = mix.inputs[1].links[0].from_socket
        e = N.new('ShaderNodeEmission'); e.inputs[0].default_value = (1, 0, 0, 1) if name == 'team' else (0, 0, 0, 1)
        K.new(e.outputs[0], mix.inputs[1]); saved.append((m, mix, old, e))
    sc.cycles.use_denoising = False; sc.cycles.samples = 1
    tm, _ = shrink(shoot(sc, tmp + '/m.png'))
    for m, mix, old, e in saved:
        m.node_tree.links.new(old, mix.inputs[1]); m.node_tree.nodes.remove(e)
    # bong: nha an khoi may quay, mat dat chi hung bong
    for o in objs: o.visible_camera = False
    pl = bpy.data.meshes.new('g'); pl.from_pydata([(-900, -900, 0), (900, -900, 0), (900, 900, 0), (-900, 900, 0)], [], [[0, 1, 2, 3]])
    g = bpy.data.objects.new('g', pl); sc.collection.objects.link(g); g.is_shadow_catcher = True
    sc.cycles.samples = 8
    _, sh = shrink(shoot(sc, tmp + '/s.png'))
    bpy.data.objects.remove(g)
    for o in objs: o.visible_camera = True
    sc.cycles.samples = 24; sc.cycles.use_denoising = True
    return rgb, cover, (tm[..., 0] > 110), sh


class Palette:
    def __init__(s, path):
        s.P = bang_mau(open(path, 'rb').read()).astype(float)
        r, g, b = s.P.T
        magenta = (r > 150) & (b > 150) & (g < 110)
        s.ok = np.array([i for i in range(32, 240) if not magenta[i]])

    def body(s, rgb, cover, team, scorch=None, crisp=False):
        c = rgb.copy()
        # net va tuong phan nhu hinh goc
        blur = (c + np.roll(c, 1, 0) + np.roll(c, -1, 0) + np.roll(c, 1, 1) + np.roll(c, -1, 1)) / 5
        c = c + (c - blur) * .55
        c = (c - 100) * 1.1 + 98
        c = np.clip(c, 0, 255)
        if scorch is not None: c = c * scorch[..., None]
        on = cover > .5
        if crisp:                                            # net nhu tranh: dam mau, vien toi quanh khoi
            grey = (c @ np.array([.30, .59, .11]))[..., None]
            c = np.clip(grey + (c - grey) * 1.06, 0, 255)
            pad = np.pad(on, 1)
            edge = on & ~(pad[:-2, 1:-1] & pad[2:, 1:-1] & pad[1:-1, :-2] & pad[1:-1, 2:])
            under = on & ~(pad[2:, 1:-1] & pad[1:-1, 2:])
            c = c * np.where(under, .45, np.where(edge, .68, 1.0))[..., None]
        out = np.zeros(cover.shape, np.uint8)
        px = c[on]
        d = px[:, None, :] - s.P[s.ok][None]
        out[on] = s.ok[((d ** 2) @ np.array([.30, .45, .25])).argmin(1)]
        lum = c @ np.array([.30, .59, .11])
        t = on & team
        out[t] = np.clip(np.round(31 - (lum[t] - 14) / 105 * 15), 16, 31).astype(np.uint8)
        return out


def scorch_map(cover, rng, amount):
    h, w = cover.shape; ys, xs = np.nonzero(cover > .5); yy, xx = np.mgrid[0:h, 0:w]
    m = np.ones((h, w))
    jag = np.array(Image.fromarray((rng.random((h // 3 + 1, w // 3 + 1)) * 255).astype(np.uint8)).resize((w, h), Image.BILINEAR), float) / 255
    for _ in range(amount):
        i = rng.integers(len(ys)); r = rng.uniform(7, 17)
        d = np.hypot(xx - xs[i], (yy - ys[i]) * 1.4) / r + (jag - .5) * 1.3
        m = np.minimum(m, np.where(d < .5, .45, np.where(d < 1, .7, 1)))
    return m


def rubble(n, m, rng, count):
    for _ in range(count):
        u, v = rng.uniform(.2, n - .2), rng.uniform(.2, m - .2)
        s = rng.uniform(.04, .1)
        box(u - s, v - s * .7, u + s, v + s * .7, 0, rng.uniform(3, 8), ('stone2', 'timber', 'dark')[rng.integers(3)])
    for _ in range(count // 3):
        u, v = rng.uniform(.3, n - .3), rng.uniform(.3, m - .3)
        beam((u, v, 2), (u + rng.uniform(-.4, .4), v + rng.uniform(-.4, .4), rng.uniform(4, 16)), 2.4)


def scaffold(n, m, h):
    pts = [(.2, .2), (n - .2, .2), (n - .2, m - .2), (.2, m - .2), (n / 2, m - .2), (n - .2, m / 2)]
    objs = [beam((u, v, 0), (u, v, h), 2.2, 'scaffold') for u, v in pts]
    for z in np.arange(16, h, 18):
        for a, b in ((pts[3], pts[2]), (pts[2], pts[1])):
            objs.append(beam((a[0], a[1], z), (b[0], b[1], z), 1.6, 'scaffold'))
    return objs


def shadow_frame(sh, cover):
    return ((sh > .35) & (cover < .9)).astype(np.uint8)


def build(name, pal, out, tmp, quick):
    fn, n, m, top = SITES[name]
    OCCLUDE[0] = True
    W, H = canvas(n, m, top)
    manned_states = [False, True] if name == 'ENSH' else [False]
    bodies, shadows = {}, {}
    mk, mks = [], []
    for manned in manned_states:
        sc = setup(W, H); fn(manned) if name == 'ENSH' else fn()
        rgb, cover, team, sh = render_state(sc, tmp)
        rng = np.random.default_rng(len(name) + n * 7 + top)
        bodies[manned, 0] = pal.body(rgb, cover, team, crisp=True); shadows[manned, 0] = shadow_frame(sh, cover)
        if quick: break
        if not manned:
            for k in range(BUILD - 1):
                t = (k + 1) / BUILD
                z = 3 + max(0, t - .08) / .92 * (top + 6)
                poles = scaffold(n, m, min(z + 14, top * .7)) if t < .86 else []
                for c in CUTS: c.outputs[0].default_value = z * ZK
                if poles:                                  # gian giao khong bi cat theo do cao cua nha
                    MATS['scaffold'].node_tree.nodes['cut_at'].outputs[0].default_value = 1e6
                r2, c2, t2, s2 = render_state(sc, tmp)
                for o in poles: bpy.data.objects.remove(o)
                mk.append(pal.body(r2, c2, t2, crisp=True)); mks.append(shadow_frame(s2, c2))
            for c in CUTS: c.outputs[0].default_value = 1e6
        for state, amount, debris in ((1, 6, 14), (2, 13, 36)):
            if state == 2 and name == 'ENSH': continue
            sc = setup(W, H); fn(manned) if name == 'ENSH' else fn()
            rubble(n, m, np.random.default_rng(top + state), debris)
            r2, c2, t2, s2 = render_state(sc, tmp)
            sm = scorch_map(c2, np.random.default_rng(top + state), amount)
            bodies[manned, state] = pal.body(r2, c2, t2, sm, crisp=True); shadows[manned, state] = shadow_frame(s2, c2)
    order = [(False, 0)] if quick else ([(False, 0), (False, 1), (True, 0), (True, 1)] if name == 'ENSH' else [(False, 0), (False, 1), (False, 2)])
    frames = [bodies[k] for k in order] + [shadows[k] for k in order]
    open(f'{out}/{name.lower()}.shp', 'wb').write(ghi_shp(frames))
    if not quick:
        mk.append(bodies[False, 0]); mks.append(shadows[False, 0])
        open(f'{out}/{name.lower()}mk.shp', 'wb').write(ghi_shp(mk + mks))
    ys, xs = np.nonzero(bodies[False, 0])
    print(f'{name}: khung {W}x{H}, hinh x {xs.min() - W // 2}..{xs.max() - W // 2}, y {ys.min() - H // 2}..{ys.max() - H // 2} (day nen +{15 * (n + m)})', flush=True)


def main(argv):
    quick = '--quick' in argv; argv = [a for a in argv if a != '--quick']
    if len(argv) < 2: raise SystemExit(__doc__)
    pal, out = Palette(argv[0]), argv[1]; os.makedirs(out, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        for name in argv[2:] or SITES:
            build(name, pal, out, tmp, quick)


if __name__ == '__main__': main(sys.argv[1:])
