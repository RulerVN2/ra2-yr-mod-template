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
    stone=((186, 174, 150), (58, 50, 40), (8, 5), .55), stone2=((142, 132, 114), (46, 40, 32), (10, 6), .55),
    plaster=((226, 204, 150), None, None, .2), timber=((62, 36, 20), None, None, .35),
    pave=((128, 122, 108), None, None, .55), pave2=((104, 98, 86), None, None, .55), pave3=((150, 142, 124), None, None, .4),
    slate2=((38, 62, 104), None, None, .45), slate3=((88, 118, 160), None, None, .35), moss=((86, 100, 50), None, None, .6),
    wood=((148, 104, 60), (86, 56, 32), (14, 3.4), .18), plank=((166, 124, 76), (100, 70, 42), (3.6, 30), .15),
    slate=((58, 90, 140), None, None, .45), thatch=((190, 146, 70), (90, 62, 28), (2, 9), .6),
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


TILES = dict(slate=('slate', 'slate', 'slate', 'slate2', 'slate3'))     # mai co nhieu sac ngoi


def gable(u0, v0, u1, v1, z0, z1, axis='u', roof='slate', wall='plaster', over=.09, timbered=True):
    """mai hai doc; axis = huong cua noc"""
    T = lambda a, b, z: (a, b, z) if axis == 'u' else (b, a, z)
    a0, a1, b0, b1 = (u0, u1, v0, v1) if axis == 'u' else (v0, v1, u0, u1)
    bm = (b0 + b1) / 2
    for a in (a0, a1):
        tri = [(b0, z0 + .06), (b1, z0 + .06), (bm, z1 - 1.5)]
        d = -.02 if a == a1 else .02
        prism([T(a, b, z) for b, z in tri], [T(a + d, b, z) for b, z in tri], wall)
    rng = random.Random(int(u0 * 97 + v0 * 53 + z0))
    tiles = TILES.get(roof, (roof,))
    for b, s in ((b0, -1), (b1, 1)):
        e = b + s * over; drop = z0 - (z1 - z0) * over / max(abs(bm - b), 1e-3)
        lo = [T(a0 - over, e, drop), T(a1 + over, e, drop)]; hi = [T(a1 + over, bm, z1), T(a0 - over, bm, z1)]
        prism(lo + hi, [(u, v, z + 2.6) for u, v, z in lo + hi], 'timber')
        rows = max(4, int((z1 - drop) / 4.6))
        for r in range(rows):                                  # hang ngoi chong len nhau, mau lech tung vien
            t0, t1 = r / rows, min((r + 1.18) / rows, 1)
            y0, y1 = e + (bm - e) * t0, e + (bm - e) * t1
            h0, h1 = drop + (z1 - drop) * t0, drop + (z1 - drop) * t1
            a = a0 - over - (.05 if r % 2 else 0)
            while a < a1 + over - .01:
                w = .11 + rng.uniform(-.015, .02); hiA, loA = min(a + w, a1 + over), max(a, a0 - over)
                q = [T(loA + .008, y0, h0 + 3.6), T(hiA - .008, y0, h0 + 3.6), T(hiA - .008, y1, h1 + 2.8), T(loA + .008, y1, h1 + 2.8)]
                prism(q, [(u, v, z + 1.5) for u, v, z in q], rng.choice(tiles)); a += w
    for k in range(int((a1 - a0 + 2 * over) / .12)):            # ngoi up noc
        a = a0 - over + k * .12
        beam(T(a, bm, z1 + 4.6), T(a + .1, bm, z1 + 4.6), 3.6, 'slate2' if roof == 'slate' else 'timber')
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


def yard(n, m, mat='pave'):
    """san: vien lom chom; 'pave' them gach lat va go da quanh mong"""
    rng = random.Random(n * 31 + m)
    pts = []
    for (a0, b0), (a1, b1) in (((0, 0), (n, 0)), ((n, 0), (n, m)), ((n, m), (0, m)), ((0, m), (0, 0))):
        k = int(math.hypot(a1 - a0, b1 - b0) * 5)
        for i in range(k):
            u, v = a0 + (a1 - a0) * i / k, b0 + (b1 - b0) * i / k
            ins = rng.uniform(.03, .13)
            pts.append((min(max(u, ins), n - ins), min(max(v, ins), m - ins)))
    prism([(u, v, 0) for u, v in pts], [(u, v, 1.5) for u, v in pts], 'dirt')
    if mat != 'pave': return
    y, row = .1, 0
    while y < m - .12:
        x = .1 + (.09 if row % 2 else 0)
        while x < n - .12:
            w = rng.uniform(.16, .27)
            if rng.random() > .07:
                box(x, y, min(x + w - .022, n - .1), y + .17, 1.5, 2.6 + rng.random(), rng.choice(('pave', 'pave', 'pave2', 'pave3')))
            x += w
        y += .2; row += 1
    for a, b, c, d in ((.03, .03, n - .03, .09), (.03, m - .09, n - .03, m - .03), (.03, .09, .09, m - .09), (n - .09, .09, n - .03, m - .09)):
        box(a, b, c, d, 0, 6, 'stone2')
    for _ in range(5 * n * m // 3):
        u, v = rng.uniform(.12, n - .12), rng.uniform(.12, m - .12)
        cone(u, v, rng.uniform(.03, .055), 2.5, rng.uniform(5, 8), 'moss', 6)


# ---------------------------------------------------------------- tung cong trinh
def house(u0, v0, u1, v1, base, wall, ridge, axis='u', roof='slate', stone='stone', body='plaster'):
    box(u0, v0, u1, v1, 0, base, stone)
    box(u0, v0, u1, v1, base, wall, body)
    for u, v in ((u0, v1), (u1, v1), (u1, v0)):                  # da goc so le
        for k in range(int(base // 5)):
            s = .07 if k % 2 else .045
            box(u - s, v - s, u + .018, v + .018, k * 5 + .3, k * 5 + 4.4, 'pave3')
    box(u0 - .03, v0 - .03, u1 + .03, v1 + .03, base - .5, base + 1.8, 'stone')
    if body == 'plaster':
        timbers('v', v1, u0, u1, base, wall, max(2, int((u1 - u0) / .36)))
        timbers('u', u1, v0, v1, base, wall, max(2, int((v1 - v0) / .36)))
    box(u0 + .01, v0 + .01, u1 - .01, v1 - .01, wall, wall + .3, 'plank')
    gable(u0, v0, u1, v1, wall, ridge, axis, roof, body, timbered=body == 'plaster')


def turret(u, v, r, h, rh, arrows=True, banner_flag=True):
    """thap tron: chan loe, hai dai da, dien mai, mai non nhieu lop"""
    cyl(u, v, r + .06, 0, 7, 'stone2'); cyl(u, v, r, 7, h, 'stone')
    for z in (h * .36, h * .68): cyl(u, v, r + .022, z, z + 2.6, 'pave3')
    cyl(u, v, r + .085, h, h + 4, 'stone2')
    for i in range(12):
        a = 2 * math.pi * i / 12
        beam((u + (r - .01) * math.cos(a), v + (r - .01) * math.sin(a), h - 7), (u + (r + .08) * math.cos(a), v + (r + .08) * math.sin(a), h), 3)
    for k in range(5):
        s = k / 5
        cone(u, v, (r + .15) * (1 - s), h + 4 + rh * s * .78, h + 4 + rh * (s * .78 + .34 if k < 4 else 1.04), 'slate' if k % 2 else 'slate2', 16, k * .2)
    if banner_flag: flag(u, v, h + rh + 2, 20)
    if arrows:
        for a, z in ((1.57, h * .5), (.15, h * .5), (1.0, h * .82), (1.57, h * .18)):
            cu, cv = u + (r + .004) * math.cos(a), v + (r + .004) * math.sin(a)
            box(cu - .028, cv - .028, cu + .028, cv + .028, z, z + 11, 'dark')


def spire(u0, v0, u1, v1, z, h, roof='slate'):
    """mai chop bon canh va bon chop goc"""
    cu, cv, r = (u0 + u1) / 2, (v0 + v1) / 2, (u1 - u0) / 2
    cone(cu, cv, r * 1.5, z, z + h, roof, 4, math.pi / 4); cone(cu, cv, r * .8, z + h * .45, z + h * 1.08, 'slate2', 4, math.pi / 4)
    for u, v in ((u0, v0), (u1, v0), (u1, v1), (u0, v1)):
        box(u - .06, v - .06, u + .06, v + .06, z - 9, z + 6, 'stone2'); cone(u, v, .09, z + 6, z + 22, 'slate2', 4, math.pi / 4)


def wall_run(a, b, c, d, h=8):
    box(a, b, c, d, 0, h, 'stone'); box(a - .012, b - .012, c + .012, d + .012, h, h + 2, 'pave3')


def post(u, v, h=19):
    box(u - .08, v - .08, u + .08, v + .08, 0, h, 'stone2'); box(u - .095, v - .095, u + .095, v + .095, h, h + 3, 'pave3')
    cone(u, v, .09, h + 3, h + 11, 'slate2', 4, math.pi / 4)


def steps(u0, u1, v, n=3):
    for k in range(n): box(u0 - k * .03, v + k * .07, u1 + k * .03, v + (k + 1) * .07, 1.5, n * 2.5 - k * 2, 'pave3')


def ENTC():
    yard(3, 3)
    # thap dong ho cao phia sau
    box(1.14, .2, 1.9, .96, 0, 112, 'stone')
    for z in (40, 78, 108): box(1.11, .17, 1.93, .99, z, z + 3.5, 'pave3')
    for face, plane, s in (('v', .96, 1.52), ('u', 1.9, .58)):
        arch(face, plane, s, 82, .22, 22, 'pave3', 'glass')
        panel(face, plane, s - .13, s + .13, 60, 74, 'canvas', .04)
        beam(F(face, plane, s, .06) + (67,), F(face, plane, s, .06) + (73,), 1.4, 'dark')
        beam(F(face, plane, s, .06) + (67,), F(face, plane, s + .07, .06) + (67,), 1.4, 'dark')
    spire(1.16, .22, 1.88, .94, 112, 48); flag(1.52, .58, 158, 16)
    # dai sanh va hai chai dau hoi
    house(.34, .72, 2.72, 1.66, 20, 46, 82, 'u')
    for u in (.62, .98, 2.08, 2.44): window('v', 1.66, u, 27, .13, 12)
    house(.28, 1.5, 1.06, 2.36, 18, 40, 68, 'v'); house(2.0, 1.5, 2.78, 2.36, 18, 40, 68, 'v')
    for u0 in (.28, 2.0):
        window('v', 2.36, u0 + .2, 23); window('v', 2.36, u0 + .58, 23); window('v', 2.36, u0 + .39, 47, .12, 8)
        banner('v', 2.36, u0 + .39, 2, .15, 17)
    for s in (1.75, 2.1): window('u', 2.78, s, 23)
    # sanh vao giua hai chai
    box(1.22, 1.66, 1.84, 1.98, 0, 34, 'stone'); gable(1.18, 1.6, 1.88, 2.0, 34, 56, 'v', 'slate', 'plaster')
    arch('v', 1.98, 1.53, 0, .34, 26, fill='timber'); steps(1.32, 1.74, 2.0)
    chimney(.5, .9, 50, 96, .08); chimney(2.6, .9, 50, 92, .08)
    turret(2.72, .42, .2, 62, 30, False); turret(.34, .42, .2, 62, 30, False)
    for u in (1.06, 2.0): post(u, 2.84, 12)
    barrel(.35, 2.7); barrel(.58, 2.76); crate(2.6, 2.72, .11, 0, 9); sack(2.34, 2.76)


def ENLM():
    yard(2, 2)
    # nha tho cua: tret da, lau go, ong khoi cao
    house(.14, .14, .92, .86, 20, 40, 68, 'v', 'slate', 'stone', 'plaster')
    window('v', .86, .52, 25, .13, 10); arch('v', .86, .36, 0, .22, 16, fill='timber')
    chimney(.28, .2, 40, 90, .1)
    # xuong cua mo, mai cao tren cot
    for u in (.95, 1.45):
        for v in (.18, .92): beam((u, v, 0), (u, v, 34), 4)
    for v in (.18, .92): beam((.92, v, 33), (1.48, v, 33), 3.4)
    gable(.92, .14, 1.48, .96, 34, 58, 'v', 'slate', 'timber', timbered=False)
    box(1.05, .3, 1.35, .82, 8, 11, 'plank'); log(1.02, .55, 1.42, 15, 4)
    box(1.2, .42, 1.23, .7, 11, 30, 'iron')
    # banh xe nuoc lon ben phai
    for s in (1.6, 1.74): wheel('u', s, .62, 27, 26, 8, 3.4)
    for i in range(12):
        a = 2 * math.pi * i / 12; s = .62 + 26 / L * math.cos(a); z = 27 + 26 * math.sin(a)
        beam((1.57, s, z), (1.79, s, z), 4, 'wood')
    beam((1.45, .62, 27), (1.84, .62, 27), 3.4, 'iron')
    box(1.54, .12, 1.9, 1.45, 1.5, 4, 'water'); wall_run(1.88, .12, 1.96, 1.45, 8); wall_run(1.52, .12, 1.56, 1.45, 6)
    # bai go
    for i in range(3): log(.18, 1.24 + i * .17, 1.05, 5)
    for i in range(2): log(.18, 1.33 + i * .17, 1.05, 11)
    log(.18, 1.41, 1.05, 17)
    # can truc
    beam((1.4, 1.5, 0), (1.4, 1.5, 58), 4, 'wood'); beam((1.4, 1.5, 58), (.9, 1.72, 50), 3, 'wood'); beam((1.4, 1.5, 34), (1.12, 1.62, 52), 2)
    beam((.9, 1.72, 50), (.9, 1.72, 22), 1.2, 'sack'); log(.7, 1.72, 1.12, 20, 3)
    crate(1.7, 1.75, .11, 0, 9); barrel(1.76, 1.52)
    flag(.9, .2, 60, 14)


def ENWH():
    yard(3, 3)
    # kho lon dau hoi cao, co can keo hang
    box(.34, .34, 1.98, 1.96, 0, 36, 'stone')
    for u in (.34, .88, 1.44, 1.98): box(u - .05, 1.93, u + .05, 2.04, 0, 30, 'stone2')
    gable(.34, .34, 1.98, 1.96, 36, 92, 'v', 'slate', 'plaster')
    arch('v', 1.96, 1.16, 0, .7, 34)
    for d in (-.18, 0, .18): beam((1.16 + d, 2.02, 0), (1.16 + d, 2.02, 27), 2.4, 'wood')
    beam((.84, 2.03, 14), (1.48, 2.03, 14), 2.2, 'iron')
    window('v', 1.975, 1.16, 45, .22, 16, 'timber')
    beam((1.16, 1.9, 76), (1.16, 2.38, 76), 3.6); beam((1.16, 2.34, 76), (1.16, 2.34, 46), 1.2, 'sack'); crate(1.16, 2.34, .09, 36, 10)
    for u in (.6, 1.72): banner('v', 1.975, u, 12, .16, 20)
    # thap luong tron mai rom
    cyl(2.42, .76, .42, 0, 8, 'stone2'); cyl(2.42, .76, .38, 8, 62, 'stone')
    for z in (26, 46): cyl(2.42, .76, .39, z, z + 2.4, 'timber')
    cone(2.42, .76, .52, 60, 96, 'thatch', 16); cone(2.42, .76, .24, 84, 106, 'thatch', 12)
    arch('v', 1.13, 2.42, 0, .26, 19, fill='timber')
    # mai che hang ben phai
    for s in (1.4, 2.2): beam((2.72, s, 0), (2.72, s, 24), 3)
    q = [(2.0, 1.3, 38), (2.84, 1.3, 24), (2.84, 2.28, 24), (2.0, 2.28, 38)]
    prism(q, [(u, v, z + 3) for u, v, z in q], 'plank')
    for k in range(6): beam((2.0, 1.36 + k * .17, 41.5), (2.84, 1.36 + k * .17, 27.5), 1.6)
    crate(2.38, 1.62, .15, 0, 12); crate(2.38, 1.62, .1, 12, 8); sack(2.5, 1.98); sack(2.34, 2.12)
    for u, v in ((.35, 2.35), (.6, 2.4), (.47, 2.6), (.47, 2.47)): barrel(u, v, 10 if (u, v) == (.47, 2.47) else 0)
    for u, v in ((1.7, 2.55), (1.95, 2.62), (1.82, 2.42)): sack(u, v)
    crate(2.5, 2.6, .13, 0, 11); crate(2.22, 2.68, .09, 0, 8)
    flag(2.42, .76, 104, 16)


def dummy(u, v):
    beam((u, v, 0), (u, v, 19), 2.6); beam((u - .13, v + .04, 14), (u + .13, v - .04, 14), 2)
    cyl(u, v, .07, 7, 16, 'sack', 8); sack(u, v, 17)


def target(u, v):
    for a in (-.13, .13): beam((u + a, v + .1, 0), (u, v, 22), 2)
    wheel('v', v + .02, u, 16, 9, 8, 3.4, 'canvas'); wheel('v', v + .05, u, 16, 5, 4, 2.6, 'team')
    box(u - .025, v + .05, u + .025, v + .09, 14, 18, 'gold')


def ENBR():
    yard(3, 3)
    # dai sanh hai tang, tang tren do ra
    box(.62, .28, 2.74, 1.28, 0, 30, 'stone'); box(.58, .24, 2.78, 1.34, 30, 56, 'plaster')
    timbers('v', 1.34, .58, 2.78, 30, 56, 7); timbers('u', 2.78, .24, 1.34, 30, 56, 3)
    box(.56, .22, 2.80, 1.36, 28, 31, 'timber')
    for k in range(9): beam((.66 + k * .26, 1.28, 22), (.66 + k * .26, 1.37, 29), 2.4)
    gable(.58, .24, 2.78, 1.34, 56, 98, 'u', 'slate', 'plaster', .1)
    for u in (1.22, 1.9, 2.46):
        box(u - .14, 1.0, u + .14, 1.28, 56, 70, 'plaster'); window('v', 1.28, u, 59, .12, 9)
        gable(u - .14, .74, u + .14, 1.28, 70, 86, 'v', 'slate', 'plaster', .04)
    for u in (1.0, 1.52, 2.18, 2.56): window('v', 1.34, u, 37, .13, 12)
    window('v', 1.28, 1.15, 9, .1, 11)
    for s in (.5, 1.02): window('u', 2.78, s, 37, .13, 12)
    chimney(.98, .34, 60, 108, .09); chimney(2.52, .34, 60, 104, .09)
    turret(.52, 1.42, .36, 84, 42)
    # chai thap ben phai
    box(2.2, 1.28, 2.78, 1.96, 0, 18, 'stone'); box(2.2, 1.28, 2.78, 1.96, 18, 31, 'plaster')
    timbers('v', 1.96, 2.2, 2.78, 18, 31, 2); timbers('u', 2.78, 1.28, 1.96, 18, 31, 3)
    gable(2.2, 1.2, 2.78, 1.96, 31, 53, 'v', 'slate', 'plaster', .07)
    arch('v', 1.96, 2.49, 0, .26, 17, fill='timber')
    # cong vom co lo chau mai, nam truoc dai sanh
    box(1.38, 1.28, 2.02, 1.86, 0, 40, 'stone'); merlons_box(1.4, 1.3, 2.0, 1.84, 40)
    arch('v', 1.86, 1.70, 0, .36, 29, 'pave3', 'dark')
    banner('v', 1.86, 1.45, 12, .09, 21); banner('v', 1.86, 1.95, 12, .09, 21); steps(1.5, 1.9, 1.88)
    # san tap
    dummy(.9, 2.05); dummy(1.14, 2.42); target(.42, 2.4)
    for u0 in (.93, 1.01, 1.09): beam((u0, 1.44, 0), (u0 + .03, 1.36, 27), 1.8, 'iron'); cone(u0 + .03, 1.36, .028, 27, 33, 'canvas', 5)
    beam((.9, 1.41, 13), (1.14, 1.41, 13), 2.2)
    tent(2.5, 2.4, .18); barrel(2.76, 2.18); crate(2.12, 2.6, .09, 0, 8)
    wall_run(.08, 2.82, 1.4, 2.92); wall_run(2.14, 2.82, 2.92, 2.92); wall_run(2.82, 2.1, 2.92, 2.82); wall_run(.08, 1.85, .18, 2.82)
    for u, v in ((1.44, 2.87), (2.1, 2.87), (.13, 2.87), (2.87, 2.87)): post(u, v)


def cottage(u0, v0, u1, v1, axis, base=9, wall=26, ridge=56):
    house(u0, v0, u1, v1, base, wall, ridge, axis, 'thatch')


def ENST():
    yard(3, 3, 'dirt')
    cottage(.2, .24, 1.3, 1.5, 'v', 11, 31, 70)
    arch('v', 1.5, .75, 0, .3, 18, 'timber', 'wood'); window('v', 1.5, .42, 13, .12, 9); window('v', 1.5, 1.08, 13, .12, 9)
    window('v', 1.5, .75, 36, .14, 9)
    cottage(1.62, .16, 2.78, .98, 'u', 9, 24, 50)
    for u in (1.86, 2.5): window('v', .98, u, 11)
    arch('v', .98, 2.18, 0, .24, 16, 'timber', 'wood')
    cottage(2.04, 1.38, 2.78, 2.3, 'v', 8, 21, 44)
    arch('v', 2.3, 2.41, 0, .24, 15, 'timber', 'wood'); window('u', 2.78, 1.84, 10)
    chimney(.4, .44, 36, 78, .09); chimney(2.5, .34, 30, 60, .07)
    # gieng co mai
    cyl(1.52, 1.72, .22, 0, 10, 'stone', 12); cyl(1.52, 1.72, .15, 10, 10.6, 'water', 12)
    for u in (1.32, 1.72): beam((u, 1.72, 0), (u, 1.72, 30), 2.6)
    beam((1.32, 1.72, 22), (1.72, 1.72, 22), 2); beam((1.52, 1.72, 22), (1.52, 1.72, 13), .9, 'sack')
    gable(1.28, 1.56, 1.76, 1.9, 30, 42, 'u', 'slate', 'timber', .05, False)
    # xe cho bao
    box(.95, 2.3, 1.75, 2.66, 8, 13, 'wood')
    for u, z in ((1.08, 13), (1.34, 13), (1.6, 13), (1.2, 19), (1.46, 19)): sack(u, 2.48, z)
    wheel('v', 2.71, 1.12, 9, 9); wheel('v', 2.71, 1.62, 9, 9)
    beam((1.75, 2.4, 10), (2.1, 2.4, 2), 2); beam((1.75, 2.58, 10), (2.1, 2.58, 2), 2)
    barrel(.35, 1.85); barrel(.55, 1.95); sack(.4, 2.2); crate(2.55, 2.62, .1, 0, 8)
    for u, v in ((.5, 2.55), (.72, 2.62), (.4, 2.72)): cone(u, v, .09, 1.5, 12, 'moss', 7)
    fence(.1, 1.7, .1, 2.9); fence(.1, 2.9, 1.3, 2.9); fence(2.2, 2.9, 2.9, 2.9); fence(2.9, .3, 2.9, 2.9)


def ENBS():
    yard(2, 2)
    # xuong da mai thap ben trai, lo ren va ong khoi khong lo ben phai
    box(.16, .16, 1.0, .46, 0, 30, 'stone'); box(.16, .16, .4, 1.16, 0, 30, 'stone')
    for u in (.42, 1.0): beam((u, 1.16, 0), (u, 1.16, 30), 3.8)
    gable(.16, .16, 1.04, 1.18, 30, 60, 'v', 'slate', 'plaster')
    box(1.1, .2, 1.84, .9, 0, 40, 'stone2'); box(1.06, .16, 1.88, .94, 40, 44, 'pave3')
    prism([(1.12, .22, 44), (1.82, .22, 44), (1.82, .88, 44), (1.12, .88, 44)],
          [(1.3, .34, 66), (1.66, .34, 66), (1.66, .72, 66), (1.3, .72, 66)], 'stone')
    box(1.32, .36, 1.64, .7, 66, 106, 'stone')
    for z in (82, 103): box(1.28, .32, 1.68, .74, z, z + 4, 'pave3')
    box(1.38, .42, 1.58, .64, 107, 109, 'dark'); box(1.42, .46, 1.54, .6, 109, 110, 'fire')
    arch('v', .9, 1.47, 2, .46, 30, 'pave3', 'dark'); panel('v', .9, 1.32, 1.62, 3, 18, 'fire', .07)
    for s in (.4, .68): window('u', 1.84, s, 16, .09, 11)
    awning('v', 1.18, .42, .98, 25, .3)
    # de, thung toi, da mai, gia vu khi
    box(1.2, 1.3, 1.36, 1.42, 0, 9, 'timber'); box(1.1, 1.28, 1.48, 1.44, 9, 13, 'iron')
    cyl(1.68, 1.22, .14, 0, 9, 'wood', 12); cyl(1.68, 1.22, .11, 9, 9.6, 'water', 12)
    wheel('v', 1.62, .34, 11, 9, 8, 2.8, 'stone'); beam((.2, 1.62, 0), (.34, 1.62, 11), 2.2); beam((.48, 1.62, 0), (.34, 1.62, 11), 2.2)
    for k, u in enumerate((.72, .82, .92)): beam((u, 1.72, 0), (u + .02, 1.62, 26), 1.6, 'iron'); cone(u + .02, 1.62, .028, 26, 32, 'canvas', 5)
    beam((.68, 1.67, 12), (.96, 1.67, 12), 2.2)
    crate(1.76, 1.66, .1, 0, 8); barrel(1.5, 1.72); banner('u', 1.04, .95, 8, .15, 17)
    wall_run(.08, 1.86, .62, 1.94, 6); wall_run(1.86, 1.0, 1.94, 1.92, 6); post(1.9, 1.9, 13)


def ENSW():
    yard(3, 3)
    for k in range(9): box(.15, .9 + k * .2, 1.75, 1.08 + k * .2, 2.6, 4, 'plank')
    # xuong da va thap vuong co lo chau mai
    house(1.7, .9, 2.8, 2.0, 20, 40, 70, 'v')
    arch('v', 2.0, 2.25, 0, .56, 30)
    window('u', 2.8, 1.2, 25); window('u', 2.8, 1.68, 25); banner('v', 2.0, 1.86, 10, .13, 20)
    box(1.9, .16, 2.64, .9, 0, 92, 'stone')
    for z in (34, 66): box(1.87, .13, 2.67, .93, z, z + 3, 'pave3')
    merlons_box(1.92, .18, 2.62, .88, 92)
    for face, plane, s in (('v', .9, 2.27), ('u', 2.64, .52)): arch(face, plane, s, 70, .16, 18, 'pave3', 'dark')
    flag(2.27, .53, 95, 30)
    # can truc banh xe tren dinh xuong
    beam((2.0, .6, 92), (1.35, .6, 112), 3.6, 'wood'); beam((1.35, .6, 112), (1.35, .6, 74), 1.2, 'sack'); crate(1.35, .6, .09, 66, 10)
    # may ban da khong lo
    for v in (.4, 1.3):
        beam((.22, v, 2), (.82, v, 96), 5.4, 'wood'); beam((1.42, v, 2), (.82, v, 96), 5.4, 'wood')
        beam((.16, v, 4), (1.52, v, 4), 5.4, 'wood'); beam((.46, v, 42), (1.2, v, 42), 3.6, 'wood')
        beam((.5, v, 4), (.9, v, 46), 2.6); beam((1.14, v, 4), (.74, v, 46), 2.6)
    beam((.82, .3, 96), (.82, 1.4, 96), 5.4, 'timber')
    beam((.18, .85, 132), (1.5, .85, 72), 5, 'plank')
    box(1.32, .62, 1.72, 1.08, 40, 66, 'timber'); box(1.3, .6, 1.74, 1.1, 60, 64, 'iron'); beam((1.5, .85, 72), (1.52, .85, 66), 2, 'iron')
    beam((.18, .85, 132), (.24, 1.18, 60), 1.3, 'sack'); cyl(.24, 1.18, .09, 54, 64, 'stone2', 10)
    for s in (.42, 1.12): wheel('v', 1.46, s, 12, 11, 8, 3.4)
    wheel('v', 2.6, 2.4, 14, 13, 8, 3.4); wheel('v', 2.6, 1.9, 14, 13, 8, 3.4); box(1.8, 2.26, 2.7, 2.56, 13, 18, 'wood')
    log(1.8, 2.2, 2.7, 22, 3.4)
    log(.3, 2.62, 1.4, 5); log(.3, 2.79, 1.4, 5); log(.3, 2.7, 1.4, 11)
    for u, v in ((.35, 2.1), (.52, 2.2), (.4, 2.34)): cyl(u, v, .09, 2.6, 12, 'stone2', 8)
    flag(2.85, 2.82, 0, 38)


def ENUN():
    yard(3, 3)
    # thap thu vien bat giac co vom
    cyl(2.36, .62, .46, 0, 96, 'stone', 8)
    for z in (46, 92): cyl(2.36, .62, .49, z, z + 4, 'pave3', 8)
    for i in range(6):
        s = i / 6
        cyl(2.36, .62, .46 * math.cos(s * math.pi / 2), 96 + 40 * math.sin(s * math.pi / 2), 96 + 40 * math.sin((i + 1) / 6 * math.pi / 2),
            'slate' if i % 2 else 'slate2', 8, .46 * math.cos((i + 1) / 6 * math.pi / 2))
    cyl(2.36, .62, .07, 136, 148, 'pave3', 8); cone(2.36, .62, .11, 148, 160, 'gold', 8)
    for a in (1.18, .4):
        cu, cv = 2.36 + .45 * math.cos(a), .62 + .45 * math.sin(a)
        box(cu - .035, cv - .035, cu + .035, cv + .035, 60, 80, 'glass')
    # giang duong kieu nha tho
    box(.3, .8, 2.62, 1.86, 0, 50, 'stone')
    gable(.3, .8, 2.62, 1.86, 50, 88, 'u', 'slate', 'stone', timbered=False)
    for u in (.5, .86, 2.1, 2.44): arch('v', 1.86, u, 14, .17, 30, 'pave3', 'glass')
    for s in (1.1, 1.56): arch('u', 2.62, s, 14, .18, 30, 'pave3', 'glass')
    for u in (.32, .68, 1.04, 1.96, 2.28, 2.6):                  # tru bo tuong co chop
        box(u - .06, 1.84, u + .06, 2.04, 0, 36, 'stone2'); box(u - .05, 1.84, u + .05, 1.98, 36, 54, 'stone2'); cone(u, 1.91, .09, 54, 72, 'slate2', 4, math.pi / 4)
    # cong chinh: dau hoi cao, cua so hoa hong
    box(1.14, 1.6, 1.88, 2.34, 0, 64, 'stone'); gable(1.14, 1.6, 1.88, 2.34, 64, 100, 'v', 'slate', 'stone', timbered=False)
    wheel('v', 2.36, 1.51, 50, 13, 8, 3, 'pave3'); panel('v', 2.34, 1.43, 1.59, 42, 58, 'glass', .02)
    arch('v', 2.34, 1.51, 0, .38, 27, 'pave3', 'timber'); steps(1.3, 1.72, 2.37)
    for u in (1.14, 1.88):
        box(u - .08, 2.28, u + .08, 2.42, 0, 72, 'stone2'); cone(u, 2.35, .12, 72, 102, 'slate2', 4, math.pi / 4)
        banner('v', 2.42, u, 30, .1, 26)
    # thap chuong ben trai
    box(.24, .2, .86, .82, 0, 114, 'stone')
    for z in (44, 82, 110): box(.21, .17, .89, .85, z, z + 3.5, 'pave3')
    for face, plane, s in (('v', .82, .55), ('u', .86, .51)): arch(face, plane, s, 88, .2, 21, 'pave3', 'dark')
    spire(.26, .22, .84, .8, 114, 46); flag(.55, .51, 158, 16)
    for u, v in ((.45, 2.5), (2.5, 2.5)): cyl(u, v, .16, 1.5, 6, 'stone2', 10); cone(u, v, .13, 6, 26, 'moss', 8)
    wall_run(.1, 2.82, 1.1, 2.9, 6); wall_run(1.94, 2.82, 2.9, 2.9, 6); post(.14, 2.86, 12); post(2.86, 2.86, 12)


def ENGT():
    ZS[0] = .72
    yard(1, 1)
    cyl(.5, .5, .42, 0, 16, 'stone2', 16, .35); cyl(.5, .5, .32, 16, 64, 'stone', 16, .29)
    for z in (16, 40): cyl(.5, .5, .345 if z == 16 else .325, z, z + 3, 'pave3', 16)
    arch('v', .83, .5, 0, .24, 18, 'pave3', 'timber')
    banner('v', .8, .5, 30, .2, 24)
    window('u', .8, .5, 38, .07, 10, 'pave3')
    for i in range(12):                                        # dam do san go
        a = 2 * math.pi * i / 12
        beam((.5 + .29 * math.cos(a), .5 + .29 * math.sin(a), 56), (.5 + .45 * math.cos(a), .5 + .45 * math.sin(a), 68), 3)
    cyl(.5, .5, .44, 66, 82, 'wood', 16); cyl(.5, .5, .47, 66, 69, 'timber', 16); cyl(.5, .5, .47, 80, 83, 'timber', 16)
    for i in range(16):
        a = 2 * math.pi * i / 16
        beam((.5 + .445 * math.cos(a), .5 + .445 * math.sin(a), 66), (.5 + .445 * math.cos(a), .5 + .445 * math.sin(a), 82), 2)
        if i % 2: box(.5 + .45 * math.cos(a) - .022, .5 + .45 * math.sin(a) - .022, .5 + .45 * math.cos(a) + .022, .5 + .45 * math.sin(a) + .022, 71, 77, 'dark')
    for k in range(5):
        s = k / 5
        cone(.5, .5, .54 * (1 - s), 83 + 40 * s * .78, 83 + 40 * (s * .78 + .34 if k < 4 else 1.04), 'slate' if k % 2 else 'slate2', 16, k * .2)
    flag(.5, .5, 122, 20)


def tower(u, v, h, r=.36):
    cyl(u, v, r + .08, 0, 16, 'stone2', 16, r); cyl(u, v, r, 16, h, 'stone', 16, r - .02)
    for z in (16, h * .55): cyl(u, v, r + .025, z, z + 3, 'pave3', 16)
    cyl(u, v, r - .02, h - 6, h, 'stone', 16, r + .06); merlons_ring(u, v, r + .07, h, 9)
    for z in (h * .42, h * .68):
        panel('v', v + r - .025, u - .03, u + .03, z, z + 10, 'dark'); panel('u', u + r - .025, v - .03, v + .03, z, z + 10, 'dark')


def ENSH(manned=False):
    yard(4, 4)
    tower(.65, .65, 84)
    for z in range(5):                                          # mai non thap sau
        s = z / 5
        cone(.65, .65, .36 * (1 - s), 88 + 34 * s * .78, 88 + 34 * (s * .78 + .34 if z < 4 else 1.04), 'slate' if z % 2 else 'slate2', 16, z * .2)
    tower(3.3, .65, 84)
    for z in range(5):
        s = z / 5
        cone(3.3, .65, .36 * (1 - s), 88 + 34 * s * .78, 88 + 34 * (s * .78 + .34 if z < 4 else 1.04), 'slate' if z % 2 else 'slate2', 16, z * .2)
    box(.65, .5, 3.3, .8, 0, 46, 'stone'); box(.5, .65, .8, 3.3, 0, 46, 'stone')
    merlons_box(.75, .52, 3.2, .76, 46); merlons_box(.52, .75, .76, 3.2, 46)
    # thap chinh bon chop goc, nha sanh mai ngoi tua vao
    box(1.2, 1.1, 2.4, 2.2, 0, 112, 'stone')
    for z in (40, 76, 108): box(1.17, 1.07, 2.43, 2.23, z, z + 3.5, 'pave3')
    merlons_box(1.22, 1.12, 2.38, 2.18, 112)
    spire(1.5, 1.35, 2.1, 1.95, 122, 40); box(1.52, 1.37, 2.08, 1.93, 112, 124, 'stone2')
    for u, v in ((1.2, 1.1), (2.4, 1.1), (2.4, 2.2), (1.2, 2.2)):
        cyl(u, v, .15, 84, 132, 'stone', 12); cyl(u, v, .18, 128, 132, 'pave3', 12); cone(u, v, .22, 132, 160, 'slate', 12)
    for u in (1.5, 1.9): arch('v', 2.2, u, 68, .16, 20, 'pave3', 'glass')
    arch('v', 2.2, 1.7, 88, .18, 18, 'pave3', 'glass')
    for s in (1.4, 1.85): arch('u', 2.4, s, 68, .16, 20, 'pave3', 'glass')
    house(2.34, 1.25, 2.95, 2.5, 34, 54, 82, 'v')
    flag(1.8, 1.65, 164, 20)
    box(.65, 3.15, 3.3, 3.45, 0, 46, 'stone'); box(3.15, .65, 3.45, 3.3, 0, 46, 'stone')
    merlons_box(.75, 3.18, 3.2, 3.42, 46); merlons_box(3.18, .75, 3.42, 3.2, 46)
    tower(.65, 3.3, 76); tower(3.3, 3.3, 76)
    for u, v in ((.65, 3.3), (3.3, 3.3)): flag(u, v, 79, 24)
    flag(.65, .65, 122, 18); flag(3.3, .65, 122, 18)
    # cong thanh hai thap tron
    box(1.5, 3.2, 2.45, 3.62, 0, 66, 'stone'); merlons_box(1.52, 3.24, 2.43, 3.58, 66)
    for u in (1.46, 2.49):
        cyl(u, 3.52, .2, 0, 78, 'stone', 14); cyl(u, 3.52, .23, 74, 78, 'pave3', 14); cone(u, 3.52, .28, 78, 108, 'slate', 14)
    arch('v', 3.62, 1.975, 0, .52, 36, 'pave3', 'dark')
    for k in range(5): beam((1.77 + k * .1, 3.69, 0), (1.77 + k * .1, 3.69, 31), 1.6, 'wood')
    for z in (10, 20): beam((1.73, 3.695, z), (2.22, 3.695, z), 1.4, 'iron')
    banner('v', 3.62, 1.975, 40, .18, 22); banner('u', 3.45, 1.9, 14, .2, 22); banner('v', 3.45, 1.0, 14, .14, 20); banner('v', 3.45, 2.9, 14, .14, 20)
    for i in range(8):
        face, plane, s = ('v', 3.45, (.9, 1.18, 2.72, 3.0)[i % 4]) if i < 4 else ('u', 3.45, (1.3, 1.6, 2.3, 2.7)[i % 4])
        panel(face, plane, s - .045, s + .045, 22, 35, 'dark')
        if manned:
            panel(face, plane, s - .03, s + .03, 24, 30, 'canvas', .045); panel(face, plane, s - .022, s + .022, 30, 34, 'sack', .05)
    if manned:
        for u in (1.4, 1.8, 2.2): cyl(u, 2.12, .07, 121, 128, 'team', 8); cyl(u, 2.12, .045, 128, 133, 'iron', 8)


def ENFM():
    """ruong lua: luong dat, lua chin, kho nho, bu nhin, coi rom"""
    yard(3, 3, 'dirt')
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
    cyl(2.2, .55, .38, 0, 12, 'stone2', 12, .34); cyl(2.2, .55, .33, 12, 52, 'plaster', 12, .25)   # coi xay gio
    cyl(2.2, .55, .29, 50, 54, 'timber', 12); cone(2.2, .55, .34, 54, 76, 'thatch', 12)
    arch('v', .91, 2.2, 0, .2, 16, fill='timber')
    for du, dz in ((1, 1), (-1, -1), (1, -1), (-1, 1)):                    # bon canh quat
        at = lambda d, off=0: F('v', .93, 2.2 + (du * d + off * -du * .7) / L * .72) + (52 + (dz * d + off * dz * .7) * .72,)
        beam(at(3), at(46), 2.4)
        for d in range(14, 46, 5): beam(at(d), at(d, 11), 2.2, 'canvas')
        beam(at(14, 11), at(44, 11), 1.6)
    cyl(2.2, .95, .045, 49, 55, 'iron', 8)
    cyl(1.62, .38, .18, 0, 11, 'thatch', 12); cone(1.62, .38, .21, 11, 22, 'thatch', 12)   # cot rom
    sack(2.55, .35); sack(2.62, .6); barrel(1.55, .75)
    beam((2.45, 1.05, 0), (2.45, 1.05, 26), 2.2); beam((2.2, 1.05, 19), (2.7, 1.05, 19), 1.8)
    box(2.37, 1.01, 2.53, 1.09, 11, 21, 'team'); cyl(2.45, 1.05, .06, 22, 28, 'sack', 8); cone(2.45, 1.05, .13, 27, 33, 'thatch', 10)
    flag(.22, 1.02, 0, 30)
    fence(.08, 2.92, 2.92, 2.92); fence(2.92, 1.1, 2.92, 2.92); fence(.08, 1.1, .08, 2.92)


SITES = dict(ENFM=(ENFM, 3, 3, 96), ENTC=(ENTC, 3, 3, 176), ENLM=(ENLM, 2, 2, 92), ENWH=(ENWH, 3, 3, 116), ENBR=(ENBR, 3, 3, 150),
             ENST=(ENST, 3, 3, 84), ENBS=(ENBS, 2, 2, 122), ENSW=(ENSW, 3, 3, 136), ENUN=(ENUN, 3, 3, 182),
             ENGT=(ENGT, 1, 1, 110), ENSH=(ENSH, 4, 4, 180))


def canvas(n, m, top):
    half_w = 30 * max(n, m) + 16 + top // 2                    # chua ca bong cua nha cao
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
    if OCCLUDE[0]:                                           # cong trinh: nang gat, bong sau
        key, fill = [o.data for o in sc.collection.objects if o.type == 'LIGHT'][:2]
        key.energy, key.angle, key.color = 4.6, math.radians(1.5), (1, .91, .76)
        fill.energy, fill.color = .45, (.66, .76, 1); bg.inputs[1].default_value = .3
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


GARRISON = {'ENSH'}                    # co trang thai co linh: (trong, hong, co linh, co linh va hong)


def build(name, pal, out, tmp, quick):
    fn, n, m, top = SITES[name]
    OCCLUDE[0] = True
    W, H = canvas(n, m, top)
    held = name in GARRISON
    manned_states = [False, True] if held else [False]
    bodies, shadows = {}, {}
    mk, mks = [], []
    for manned in manned_states:
        sc = setup(W, H); fn(manned) if held else fn()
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
            if state == 2 and held: continue
            sc = setup(W, H); fn(manned) if held else fn()
            rubble(n, m, np.random.default_rng(top + state), debris)
            r2, c2, t2, s2 = render_state(sc, tmp)
            sm = scorch_map(c2, np.random.default_rng(top + state), amount)
            bodies[manned, state] = pal.body(r2, c2, t2, sm, crisp=True); shadows[manned, state] = shadow_frame(s2, c2)
    order = [(False, 0)] if quick else ([(False, 0), (False, 1), (True, 0), (True, 1)] if held else [(False, 0), (False, 1), (False, 2)])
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
