"""Don vi Anh dung bang Blender: 7 bo binh, 4 xe va thuyen.

Chay: python tools/england/units.py <unittem.pal> <thu muc ra> [MA ...] [--quick]
--quick chi ket xuat vai khung tieu bieu ra <ma>.shp de xem thu.

Don vi do dai: 1 = 1 diem anh man hinh. Toa do cuc bo (truoc, trai, cao).
Huong 0 quay len man hinh. Bo binh 8 huong dem nguoc chieu kim dong ho; xe 32 huong dem THEO chieu kim dong ho.
Bo binh: xem SEQ ben duoi. Xe: dung 0-31, chay 32-159 (4 khung/huong), ban 160-351 (6 khung/huong).
"""
import math, os, sys, tempfile
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.dirname(HERE)]
import build as B
import bpy, mathutils
from mathutils import Vector, Matrix
from make_hud_xoviet import ghi_shp

B.STYLE.update(
    steel=((176, 186, 204), None, None, .1), mail=((92, 98, 112), None, None, .6),
    skin=((226, 168, 124), None, None, .05), leather=((88, 52, 28), None, None, .35), hose=((66, 58, 62), None, None, .15),
    boot=((46, 34, 26), None, None, .1), green=((86, 112, 56), None, None, .2), tan=((176, 126, 70), None, None, .35),
    horse=((132, 82, 44), None, None, .22), mane=((40, 28, 22), None, None, .15), black=((34, 32, 36), None, None, .08),
    white=((232, 226, 208), None, None, .08), shaft=((170, 118, 64), None, None, .3), blade=((214, 222, 232), None, None, .05),
    brass=((238, 188, 60), None, None, .06), xbwood=((132, 66, 36), None, None, .3), plume=((240, 196, 52), None, None, .15), hat=((74, 44, 30), None, None, .2), flash=((255, 190, 60), None, None, .5),
    smoke=((168, 164, 158), None, None, .4), sail=((226, 214, 184), None, None, .12), hull=((140, 92, 50), (84, 54, 30), (30, 3), .2),
    deck=((182, 140, 88), (120, 90, 56), (4, 30), .15), rope=((96, 78, 54), None, None, 0))
SHINY = dict(steel=(.55, .38), blade=(.7, .28), brass=(.6, .35), mail=(.4, .5))

ZK = B.ZK
SX, SZ = 1.14, .91                      # nguoi dam va thap hon cho giong linh goc
THICK = dict(blade=1.45, shaft=1.4, brass=1.25, black=1.2, white=1.2)
UP = Vector((-1, -1, 0)).normalized()
RIGHT = Vector((-1, 1, 0)).normalized()


def mat(name):
    new = name not in B.MATS
    m = B.material(name)
    if new:                                                  # don vi: hai mat nhu nhau (buom, vo thuyen la tam mong)
        N, K = m.node_tree.nodes, m.node_tree.links
        K.new(next(n for n in N if n.type == 'BSDF_PRINCIPLED').outputs[0], N['cut'].inputs[1])
    if new and name in SHINY:
        bsdf = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
        bsdf.inputs['Metallic'].default_value, bsdf.inputs['Roughness'].default_value = SHINY[name]
    if new and name == 'flash':
        bsdf = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
        bsdf.inputs['Emission Color'].default_value = B.lin((255, 170, 40)); bsdf.inputs['Emission Strength'].default_value = 2
    return m


# ---------------------------------------------------------------- hinh khoi trong toa do cuc bo
class Body:
    """dat cac khoi theo huong quay; warp = bien doi (truoc, trai, cao) truoc khi quay"""

    size = 1.0
    fat = 1.0                                                # nhan ban kinh khoi (linh bo map hon)

    def __init__(s, angle, warp=None):
        s.f = UP * math.cos(angle) - RIGHT * math.sin(angle)
        s.l = -UP * math.sin(angle) - RIGHT * math.cos(angle)
        s.warp = warp

    def w(s, p):
        if s.warp: p = s.warp(p)
        v = s.f * p[0] + s.l * p[1]
        return Vector((v.x * SX, v.y * SX, p[2] * SZ * ZK)) * s.size

    def add(s, verts, faces, m, smooth=False):
        me = bpy.data.meshes.new('m'); me.from_pydata([tuple(v) for v in verts], [], faces); me.update()
        import bmesh
        bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
        if smooth:
            for p in me.polygons: p.use_smooth = True
        me.materials.append(mat(m))
        bpy.context.scene.collection.objects.link(bpy.data.objects.new('o', me))

    def ball(s, c, rx, ry, rz, m, smooth=True, n=10):
        c = s.w(c); verts = []
        rx, ry, rz = rx * s.fat, ry * s.fat, rz * s.fat
        for i in range(1, n // 2 + 2):
            a = math.pi * i / (n // 2 + 2) - math.pi / 2
            for j in range(n):
                b = 2 * math.pi * j / n
                off = s.f * (rx * math.cos(a) * math.cos(b)) + s.l * (ry * math.cos(a) * math.sin(b))
                verts.append(c + off + Vector((0, 0, rz * math.sin(a) * ZK)))
        rows = n // 2 + 1
        faces = [[i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j] for i in range(rows - 1) for j in range(n)]
        bottom, top = len(verts), len(verts) + 1
        verts += [c + Vector((0, 0, -rz * ZK)), c + Vector((0, 0, rz * ZK))]
        faces += [[bottom, (j + 1) % n, j] for j in range(n)] + [[top, (rows - 1) * n + j, (rows - 1) * n + (j + 1) % n] for j in range(n)]
        s.add(verts, faces, m, smooth)

    def tube(s, a, b, r1, r2, m, n=8, caps=True, smooth=True):
        r1, r2 = r1 * THICK.get(m, 1) * s.fat, r2 * THICK.get(m, 1) * s.fat
        A, Bb = s.w(a), s.w(b); d = Bb - A
        if d.length < 1e-4: return
        d.normalize()
        side = d.orthogonal().normalized(); other = d.cross(side)
        ring = lambda c, r: [c + (side * math.cos(2 * math.pi * i / n) + other * math.sin(2 * math.pi * i / n)) * r for i in range(n)]
        faces = [[i, (i + 1) % n, n + (i + 1) % n, n + i] for i in range(n)]
        if caps: faces += [list(range(n))[::-1], [n + i for i in range(n)]]
        s.add(ring(A, r1) + ring(Bb, r2), faces, m, smooth and not caps)

    def limb(s, a, b, r1, r2, m):
        s.tube(a, b, r1, r2, m, caps=False); s.ball(a, r1, r1, r1, m, n=8); s.ball(b, r2, r2, r2, m, n=8)

    def slab(s, pts, offset, m):
        """tam phang day: pts la da giac, offset la vec-to be day"""
        n = len(pts)
        top = [tuple(p[i] + offset[i] for i in range(3)) for p in pts]
        verts = [s.w(p) for p in pts] + [s.w(p) for p in top]
        faces = [list(range(n))[::-1], [n + i for i in range(n)]] + [[i, (i + 1) % n, n + (i + 1) % n, n + i] for i in range(n)]
        s.add(verts, faces, m)

    def box(s, c, lf, ll, lz, m):
        f, l, z = c
        s.slab([(f - lf / 2, l - ll / 2, z - lz / 2), (f + lf / 2, l - ll / 2, z - lz / 2),
                (f + lf / 2, l + ll / 2, z - lz / 2), (f - lf / 2, l + ll / 2, z - lz / 2)], (0, 0, lz), m)


def V(*a): return Vector(a)
def lerp(a, b, t): return a + (b - a) * t
def polar(pitch): return V(math.cos(math.radians(pitch)), 0, math.sin(math.radians(pitch)))


# ---------------------------------------------------------------- tu the
def legs(hip_z, phase=None, stride=1.0):
    """tra ve dau goi va ban chan hai ben; phase = goc buoc (None: dung)"""
    out = {}
    for k, side in ((1, 'L'), (-1, 'R')):
        hip = V(0, k * 2.5, hip_z)
        if phase is None:
            knee, foot = V(.5, k * 2.6, hip_z * .52), V(.2 + k * .7, k * 3.0, 1)
        else:
            t = phase + (0 if k == 1 else math.pi)
            thigh = math.radians(34 * math.sin(t) * stride)
            bend = math.radians(8 + 58 * max(0, math.cos(t)) * stride)
            knee = hip + V(math.sin(thigh), 0, -math.cos(thigh)) * 7.1
            foot = knee + V(math.sin(thigh - bend), 0, -math.cos(thigh - bend)) * 6.9
            foot.z = max(foot.z, 1)
        out['hip' + side], out['knee' + side], out['foot' + side] = hip, knee, foot
    return out


def skeleton(phase=None, lean=0.0, crouch=0.0, turn=0.0):
    hz = 13.8 - crouch + (0 if phase is None else .9 * abs(math.cos(phase)))
    j = legs(hz, phase)
    j['pelvis'] = V(0, 0, hz)
    j['chest'] = V(math.sin(lean) * 8, 0, hz + math.cos(lean) * 8)
    j['neck'] = j['chest'] + V(math.sin(lean) * 2, 0, 1.6)
    j['head'] = j['neck'] + V(.4, 0, 3.0)
    for k, side in ((1, 'L'), (-1, 'R')):
        j['sh' + side] = j['chest'] + V(-k * math.sin(turn) * 4.4, k * math.cos(turn) * 4.6, .2)
    j['prone'] = 0.0
    return j


def prone(crawl=None):
    s = 0 if crawl is None else math.sin(crawl + math.pi / 12)      # lech pha de 6 khung khac nhau
    j = dict(pelvis=V(-4, 0, 2.6), chest=V(3, 0, 3.8), neck=V(5.6, 0, 4.6), head=V(8, 0, 6.4), prone=1.0)
    for k, side in ((1, 'L'), (-1, 'R')):
        j['hip' + side] = V(-4, k * 2.3, 2.4)
        j['knee' + side] = V(-10 + 2.6 * s * k, k * (3.4 + 1.2 * max(0, s * k)), 1.6)
        j['foot' + side] = V(-15.5 + 2.2 * s * k, k * 3.4, 1.4)
        j['sh' + side] = V(3.4, k * 4.4, 4.2)
    return j


def mix(a, b, t):
    return {k: (lerp(a[k], b[k], t) if k != 'prone' else a[k] + (b[k] - a[k]) * t) for k in a}


def elbow(sh, hand, out):
    mid = (sh + hand) * .5; reach = (hand - sh).length
    bulge = math.sqrt(max(1.0, 5.2 ** 2 - (reach / 2) ** 2))
    return mid + V(-.35, out, -.75).normalized() * bulge * .8


def arm(b, j, side, hand, sleeve='mail', glove='leather'):
    k = 1 if side == 'L' else -1
    sh = j['sh' + side]; e = elbow(sh, hand, k)
    b.limb(sh, e, 1.75, 1.4, sleeve)
    b.limb(e, hand, 1.4, 1.1, sleeve)
    b.ball(hand, 1.25, 1.25, 1.25, glove, n=8)


def legs_mesh(b, j, hose='hose', boots='boot', armour=False):
    for side in 'LR':
        h, k, f = j['hip' + side], j['knee' + side], j['foot' + side]
        b.limb(h, k, 2.0, 1.5, hose)
        shin = lerp(k, f, .5)
        b.limb(k, shin, 1.55, 1.3, 'steel' if armour else hose)
        b.limb(shin, f, 1.45, 1.25, boots)
        b.ball(f + V(1.1, 0, -.1), 2.0, 1.25, 1.0, boots, n=8)
        if armour: b.ball(k + V(.7, 0, 0), 1.2, 1.3, 1.3, 'steel', n=8)


def torso(b, j, body, skirt=None, belt='leather', shoulders=None):
    p, c = j['pelvis'], j['chest']
    b.limb(p, lerp(p, c, .5), 2.9, 3.0, body)
    b.limb(lerp(p, c, .5), c + V(0, 0, -.4), 3.0, 3.7, body)
    for side in 'LR': b.limb(c, j['sh' + side], 2.6, 2.0, body)
    b.ball(lerp(p, c, .2), 3.3, 3.4, 1.0, belt, n=10)
    if skirt:
        down = (p - c).normalized()
        b.tube(lerp(p, c, .15), p + down * 4.6, 3.2, 4.4, skirt, n=10, caps=False, smooth=False)
    if shoulders:
        for side, k in (('L', 1), ('R', -1)):
            b.ball(j['sh' + side] + V(0, k * .4, .7), 2.9, 2.9, 2.2, shoulders)
            if shoulders == 'steel': b.ball(j['sh' + side] + V(0, k * .5, 2.6), .9, .9, .9, 'brass', n=6)
    b.limb(j['chest'], j['neck'], 1.6, 1.4, 'skin')


def face(b, j):
    h = j['head']
    b.ball(h, 2.7, 2.6, 3.0, 'skin')
    b.ball(h + V(2.3, 0, -.4), .8, .7, .8, 'skin', n=6)
    for k in (-1, 1): b.ball(h + V(2.35, k * .95, .35), .5, .5, .45, 'black', n=6)


def helm(b, j, kind):
    h = j['head']
    if kind == 'kettle':                                   # mu vanh rong
        face(b, j)
        b.ball(h + V(-.2, 0, 1.7), 3.2, 3.2, 2.8, 'steel')
        b.tube(h + V(-.2, 0, 1.1), h + V(-.2, 0, 2.1), 5.4, 3.2, 'steel', n=12, caps=False, smooth=False)
        b.tube(h + V(-.2, 0, 2.1), h + V(-.2, 0, 2.9), 3.3, 3.2, 'brass', n=10, caps=False, smooth=False)
    elif kind == 'great':                                  # mu kin co khe nhin
        b.tube(h + V(0, 0, -2.4), h + V(0, 0, 3.0), 3.4, 3.2, 'steel', n=10)
        b.ball(h + V(0, 0, 3.0), 3.2, 3.2, 1.8, 'steel')
        b.box(h + V(3.2, 0, .5), .7, 4.2, .9, 'black'); b.box(h + V(3.3, 0, 1.2), .6, .9, 3.8, 'brass')
        b.tube(h + V(0, 0, 2.4), h + V(0, 0, 3.3), 3.4, 3.4, 'brass', n=10, caps=False, smooth=False)
    elif kind == 'sallet':
        face(b, j)
        b.ball(h + V(-.7, 0, 1.3), 3.5, 3.1, 2.6, 'steel'); b.ball(h + V(-3, 0, -.2), 1.8, 2.6, 1.3, 'steel', n=8)
    elif kind == 'armet':                                  # sallet hech kinh, gay loe, long vang cong
        face(b, j)
        b.ball(h + V(-.7, 0, 1.6), 3.5, 3.2, 2.7, 'steel')
        b.tube(h + V(-.8, 0, .2), h + V(-1.2, 0, 1.4), 4.6, 3.4, 'steel', n=12, caps=False, smooth=False)
        b.ball(h + V(-3.6, 0, -.4), 2.2, 2.8, 1.2, 'steel', n=8)
        b.ball(h + V(2.0, 0, 3.6), 2.0, 3.0, 1.1, 'steel', n=8)                      # kinh hech len tran
        pts = [h + V(-.4, 0, 3.8), h + V(-2.0, .4, 7.4), h + V(-4.6, .8, 8.6), h + V(-7.0, 1.0, 7.2), h + V(-8.0, 1.1, 4.8)]
        for i, (a, z) in enumerate(zip(pts, pts[1:])): b.limb(a, z, (.7, 1.5, 1.6, 1.1)[i], (1.5, 1.6, 1.1, .4)[i], 'plume')
    elif kind == 'hood':
        face(b, j)
        b.ball(h + V(-1.0, 0, 1.1), 3.7, 3.7, 3.3, 'team'); b.limb(h + V(-2.8, 0, 1.0), h + V(-5.6, 0, -2.6), 2.3, .4, 'team')
        b.limb(h + V(-.4, 2.6, 3.2), h + V(-5.4, 3.6, 8.6), 1.1, .2, 'white')
    elif kind == 'hat':
        face(b, j)
        b.tube(h + V(0, 0, 1.7), h + V(0, 0, 2.5), 5.0, 4.7, 'hat', n=12)
        b.ball(h + V(0, 0, 3.1), 3.1, 3.1, 2.4, 'hat')
        b.tube(h + V(0, 0, 2.5), h + V(0, 0, 3.4), 3.2, 3.2, 'team', n=10, caps=False)
        b.limb(h + V(-1, 2.6, 3.6), h + V(-4.6, 3.6, 8.4), 1.5, 1.2, 'white'); b.limb(h + V(-4.6, 3.6, 8.4), h + V(-8, 4, 6.6), 1.2, .2, 'white')
    elif kind == 'cap':
        face(b, j)
        b.ball(h + V(-.2, 0, 1.7), 3.1, 3.0, 2.0, 'team'); b.box(h + V(2.7, 0, 1.5), 1.8, 3.6, .7, 'team')


def lions(b, c, normal_f, size=1.0):
    """ba vach vang nho gia lam ba con su tu"""
    for k in (-1, 0, 1):
        b.box(c + V(normal_f, k * .15, k * 1.35 * size), .35, 2.2 * size, .75 * size, 'brass')


def cape(b, j, wave, m='team'):
    """ao choang sau lung: lam ro mau phe va hinh dang"""
    if j['prone']: return
    c, p = j['chest'], j['pelvis']
    top = c + V(-3.4, 0, 1.6); mid = p + V(-4.8 - wave * .4, wave * .5, 1.0); low = p + V(-6.4 - wave, wave, -6.5)
    for a, z, wa, wz in ((top, mid, 4.0, 4.8), (mid, low, 4.8, 5.6)):
        b.slab([a + V(0, -wa, 0), a + V(0, wa, 0), z + V(0, wz, 0), z + V(0, -wz, 0)], (-.7, 0, 0), m)


def plume(b, j, m='team'):
    h = j['head']
    b.limb(h + V(0, 0, 3.6), h + V(-2.4, 0, 6.8), 1.5, 1.2, m); b.limb(h + V(-2.4, 0, 6.8), h + V(-5.4, 0, 5.2), 1.2, .4, m)


def pickaxe(b, R, pitch):
    d = polar(pitch)
    head = R + d * 11
    b.tube(R - d * 3, head, .9, .9, 'shaft', n=6)
    side = V(-d.z, 0, d.x)
    b.tube(head - side * 6.8 - d * 2, head, .4, 2.0, 'steel', n=6); b.tube(head, head + side * 6.8 - d * 2, 2.0, .4, 'steel', n=6)
    b.ball(head, 1.4, 1.6, 1.4, 'brass', n=6)


def kite_shield(b, c, face_dir='front'):
    f, l, z = c
    def rim(pts, off):
        for i in range(len(pts)): b.tube(pts[i] + off, pts[(i + 1) % len(pts)] + off, .5, .5, 'brass', n=4)
    if face_dir == 'side':
        pts = [V(f - 3, l, z + 4), V(f + 3, l, z + 4), V(f + 2.6, l, z - .5), V(f, l, z - 5), V(f - 2.6, l, z - .5)]
        b.slab(pts, (0, 1.0, 0), 'team'); rim(pts, V(0, 1.1, 0))
        b.box(V(f, l + 1.2, z - .2), 1.0, .4, 7.6, 'white'); b.box(V(f, l + 1.2, z + 1.4), 5.2, .4, 1.0, 'white')
    else:
        pts = [V(f, l - 4.3, z + 5.2), V(f, l, z + 6.4), V(f, l + 4.3, z + 5.2), V(f, l + 3.8, z - 1.4), V(f, l, z - 7.8), V(f, l - 3.8, z - 1.4)]
        b.slab(pts, (1.0, 0, 0), 'team'); rim(pts, V(1.1, 0, 0))
        b.box(V(f + 1.2, l, z - .4), .4, 1.1, 10.2, 'white'); b.box(V(f + 1.2, l, z + 1.6), .4, 6.4, 1.1, 'white')
        b.ball(V(f + 1.6, l, z + 1.6), .9, 1.0, 1.0, 'brass', n=8)


# ---------------------------------------------------------------- tung linh
# act: (ten, pha 0..1 hoac goc buoc)
def keys(t, *values):
    """noi suy tuyen tinh qua cac moc deu nhau, t trong 0..1"""
    n = len(values) - 1; i = min(int(t * n), n - 1); u = t * n - i
    return values[i] + (values[i + 1] - values[i]) * u


def hands(code, j, act, t):
    """-> tay trai, tay phai, thong tin vu khi"""
    c = j['chest']; low = j['prone']
    fire = act == 'fire'; cheer = act == 'cheer'
    sway = math.sin(t) * 1.6 if act == 'walk' else 0
    if code == 'envil':
        L, R = c + V(2.4, 4.4, -4.4), c + V(2.4 - sway, -4.6, -4.4); pitch = 62
        if fire:                                             # vung cuoc qua dau roi bo xuong
            R = c + V(keys(t, 2, -1, 0, 5, 6, 4), -2.4, keys(t, 0, 6, 8, 1, -6, -2)); L = R + V(.8, 4.2, -.6)
            pitch = keys(t, 60, 125, 110, 10, -45, 20)
        if cheer: R = c + V(1, -5, 7); pitch = 85
        if low: L, R = V(9, 3.5, 3), V(9, -4, 3); pitch = 15
        return L, R, dict(pitch=pitch)
    if code == 'enls':
        L, R = c + V(3.6, 4.2, -3.4), c + V(2.6 - sway, -5.2, -4.2); pitch = 68
        if fire:
            R = c + V(keys(t, 1, -2.5, 1, 6.5, 6, 3), -4.6, keys(t, -1, 5.5, 7, 0, -5, -4))
            pitch = keys(t, 70, 130, 100, 10, -40, 40)
        if cheer: R = c + V(1, -5, 7 + 1.5 * math.sin(t * 6.3)); pitch = 88
        if low: L, R = V(9, 3.5, 3), V(9, -4, 3); pitch = keys(t, 20, 80, -5, 20) if fire else 12
        return L, R, dict(pitch=pitch)
    if code == 'enlb':
        L, R = c + V(2.4 + sway, 5.4, -3.8), c + V(1 - sway, -5, -4.6); draw = None
        if fire:
            up = keys(t, 0, 1, 1, 1, .9, .4)
            L = lerp(L, c + V(8, 1.4, .8), up)
            R = lerp(R, c + V(keys(t, 6, 4, -1.5, -3, -2, 1), -1.2, 1.2), up)
            draw = t < .55
        if cheer: L = c + V(1, 5, 7 + 1.5 * math.sin(t * 6.3))
        if low: L, R, draw = V(12, 1.5, 5), V(keys(t, 9, 5, 9, 9) if fire else 9, -2, 4), (t < .55 if fire else None)
        return L, R, dict(draw=draw, fire=fire)
    if code in ('enxb', 'enab', 'enaq'):
        butt, tip = c + V(1.0, -2.8, -3.6), c + V(8.5, 1.4, -1.0)
        if code == 'enab': butt, tip = c + V(4.8, -4.8, -7.0), c + V(9.4, -.4, 4.6)
        if act == 'walk': butt, tip = butt + V(0, 0, sway * .4), tip + V(0, 0, sway * .4)
        aim = keys(t, .4, 1, 1, 1, 1, .5) if fire else 0
        kick = keys(t, 0, 0, 0, 1.8, .9, 0) if fire else 0
        butt = lerp(butt, c + V(.5 - kick, -2.4, .4), aim); tip = lerp(tip, c + V(11.5 - kick, -.6, .8), aim)
        if cheer: butt, tip = c + V(1, -5, 2), c + V(3, -6, 12 + math.sin(t * 6.3))
        if low: butt, tip = V(5.5 - kick, -2, 3.6), V(16 - kick, -.6, 4.2)
        return lerp(butt, tip, .55) + V(0, 1.2, -.6), lerp(butt, tip, .16), dict(butt=butt, tip=tip, flash=fire and .45 < t < .65,
                                                                               smoke=fire and t > .55)
    if code == 'enbm':
        base, pitch = c + V(2.6 + sway * .3, -5.0, -3.6), 84
        if fire:
            base = c + V(keys(t, 1, -1.5, 0, 5, 6, 3), -4.2, keys(t, -2, 1, 2.5, -1, -3, -3))
            pitch = keys(t, 70, 95, 80, 20, -12, 35)
        if cheer: base = c + V(1.5, -5, 2 + 2 * math.sin(t * 6.3))
        if low: base, pitch = V(7, -3, 3.4), (keys(t, 10, 25, -5, 10) if fire else 6)
        d = polar(pitch)
        return base + d * 4.2 + V(0, .8, 0), base - d * 1.6, dict(base=base, d=d)
    if code == 'eneg':
        L, R = c + V(1.2 + sway, 5.2, -5.6), c + V(1.8 - sway, -5.2, -4.6); pitch = 75
        if fire or cheer:
            R = c + V(keys(t, 2, 0, 2, 6, 6, 4), -4.6, keys(t, 0, 5, 6, 0, -3, -2))
            pitch = keys(t, 80, 135, 110, 20, -20, 30)
        if low: L, R, pitch = V(9, 4.5, 2), V(9, -4, 3), 30
        return L, R, dict(pitch=pitch)
    raise KeyError(code)


def arbalest(b, butt, tip, d):
    """no nang: bang go do to ban, canh no bang thep sang cong rong, ban dap o dau"""
    b.tube(butt - d * 2.6, butt + d * 4, 2.2, 1.5, 'xbwood', n=8)
    b.tube(butt + d * 3, tip + d * 1.5, 1.55, 1.3, 'xbwood', n=8)
    for k in (-1, 1):
        mid, end = tip + V(-1.0, k * 5.6, .2), tip + V(-4.4, k * 9.8, .2)
        b.tube(tip, mid, 1.25, 1.0, 'steel', n=6); b.tube(mid, end, 1.0, .6, 'steel', n=6); b.ball(end, .8, .8, .8, 'blade', n=6)
        b.tube(end, butt + d * 5, .28, .28, 'white', n=4)
        b.tube(tip + d * 1.4, tip + d * 4.2 + V(0, k * 2.0, 0), .6, .6, 'xbwood', n=5)
    b.tube(tip + d * 4.2 + V(0, -2.0, 0), tip + d * 4.2 + V(0, 2.0, 0), .6, .6, 'steel', n=5)
    b.tube(butt + d * 5, tip + d * 2.4, .35, .35, 'blade', n=4)
    b.tube(butt + d * 2.4 + V(0, -2.2, .4), butt + d * 2.4 + V(0, 2.2, .4), 1.2, 1.2, 'brass', n=8)


def weapon(b, code, j, L, R, info):
    c = j['chest']
    if code == 'envil':
        pickaxe(b, R, info['pitch'])
    elif code == 'enls':
        d = polar(info['pitch'])
        side = V(-d.z, 0, d.x)
        b.tube(R - d * 2.6, R + d * .8, .8, .8, 'leather'); b.ball(R - d * 3.0, 1.2, 1.2, 1.2, 'brass', n=6)
        b.tube(R + d * 1.0 - side * 3.4, R + d * 1.0 + side * 3.4, .75, .75, 'brass')
        b.slab([R + d * 1.6 - side * 1.25, R + d * 14.5 - side * 1.05, R + d * 18, R + d * 14.5 + side * 1.05, R + d * 1.6 + side * 1.25], (0, 1.1, 0), 'blade')
        kite_shield(b, L + V(1.6, .2, .2) if not j['prone'] else V(10.5, 3.5, 4.5))
    elif code == 'enlb':
        f, l, z = L
        def limbpt(k):                                      # than cung cong
            bend = 3.6 if info['draw'] else 2.8
            return V(f - bend * 1.4 * k * k + 1.4 * abs(k) ** 6, l, z + 14 * k)
        for i in range(-7, 7):
            b.tube(limbpt(i / 7), limbpt((i + 1) / 7), 1.15 - abs(i + .5) / 7 * .45, 1.15 - abs(i + 1.5) / 8 * .45, 'shaft', n=6)
        for k in (-1, 1): b.ball(limbpt(k), .9, .9, 1.2, 'brass', n=6)
        mid = R if info['draw'] else V(f - 4.6, l, z)
        b.tube(limbpt(1), mid, .28, .28, 'white', n=4); b.tube(mid, limbpt(-1), .28, .28, 'white', n=4)
        if info['draw']:
            tip = V(f + 2.5, l, z + .1)
            b.tube(R, tip, .38, .38, 'shaft', n=5); b.tube(tip, tip + V(1.8, 0, 0), .8, .05, 'blade', n=4)
            b.box(R + V(.8, 0, 0), 1.6, .3, 1.5, 'white')
        q = c + V(-3.6, -2.2, -1)                           # ong ten sau lung
        b.tube(q + V(0, 1, -4.5), q + V(-.8, -1.2, 3.5), 1.9, 2.3, 'leather', n=8)
        b.tube(q + V(-.7, -1.0, 2.7), q + V(-.8, -1.2, 3.7), 2.4, 2.4, 'brass', n=8)
        for k in (-1, 0, 1):
            b.tube(q + V(-.8, -1.2 + k * .8, 3.5), q + V(-1.1, -1.7 + k, 6.2), .3, .3, 'shaft', n=4)
            b.box(q + V(-1.1, -1.7 + k, 6.0), 1.0, .5, 1.3, 'white')
    elif code in ('enxb', 'enab', 'enaq'):
        butt, tip = info['butt'], info['tip']; d = (tip - butt).normalized()
        if code == 'enab':
            arbalest(b, butt, tip, d)
        elif code == 'enxb':
            b.tube(butt, tip, 1.0, .75, 'shaft', n=6)
            for k in (-1, 1):
                mid, end = tip + V(-.6, k * 4.6, .2), tip + V(-3.0, k * 8.2, .2)
                b.tube(tip, mid, 1.05, .9, 'steel', n=6); b.tube(mid, end, .9, .5, 'steel', n=6); b.ball(end, .8, .8, .8, 'brass', n=6)
                b.tube(end, butt + d * 5, .25, .25, 'white', n=4)
            b.tube(butt + d * 5, tip + d * 2.2, .35, .35, 'blade', n=4)
        else:
            b.tube(butt, butt + d * 5, 1.35, .9, 'shaft', n=6); b.tube(butt + d * 4, tip, .85, .8, 'shaft', n=6)
            b.tube(butt + d * 4 + V(0, 0, .7), tip + d * 3 + V(0, 0, .7), .65, .65, 'black', n=8)
            b.tube(tip + d * 2.4 + V(0, 0, .7), tip + d * 3.2 + V(0, 0, .7), .95, .95, 'brass', n=8)
            b.tube(tip + d * 3 + V(0, 0, .7), tip + d * 6.5 + V(0, 0, .7), .7, .75, 'black', n=8)
            for s in (6, 10): b.tube(butt + d * s + V(0, 0, .5), butt + d * (s + 1) + V(0, 0, .5), 1.15, 1.15, 'brass', n=8)
            muzzle = tip + d * 6.8 + V(0, 0, .7)
            if info['flash']:
                b.ball(muzzle + d * 2, 2.8, 1.7, 1.7, 'flash', smooth=False, n=7); b.ball(muzzle + d * 4.6, 1.8, .7, .7, 'flash', n=6)
            if info['smoke']:
                for k, (df, dz, r) in enumerate(((2, .6, 1.6), (4, 2, 2.0), (3, 3.8, 1.4))):
                    b.ball(muzzle + V(df, (k - 1) * 1.4, dz), r, r, r, 'smoke', smooth=False, n=7)
            b.box(c + V(2.6, 2.4, -5), 1.2, 1.6, 2.0, 'leather')
    elif code == 'enbm':
        base, d = info['base'], info['d']
        b.tube(base - d * 9, base + d * 15, .75, .75, 'shaft', n=6)
        head = base + d * 15; side = V(d.z, 0, -d.x)         # luoi cau liem quay ve truoc
        b.slab([head + side * .6, head + d * 2.4 + side * 4.8, head + d * 6.6 + side * 3.8, head + d * 5 + side * .5], (0, .9, 0), 'blade')
        b.slab([head - side * .6, head + d * 1.6 - side * 4.0, head + d * 2.8 - side * .6], (0, .9, 0), 'blade')
        b.tube(head + d * 4, head + d * 10, .85, .05, 'blade', n=4)
        b.tube(head - d * 1.4, head + d * .4, 1.3, 1.3, 'brass', n=6)
        b.limb(head - d * 1.8, head - d * 4.2 - side * 1.2, 1.4, .3, 'team')
    elif code == 'eneg':
        d = polar(info['pitch']); head = R + d * 7
        b.tube(R - d * 2, head, .7, .7, 'shaft', n=6)
        side = V(-d.z, 0, d.x); b.tube(head - side * 3.2, head + side * 3.2, 1.9, 1.9, 'steel', n=8)
        b.tube(head - side * .7, head + side * .7, 2.1, 2.1, 'brass', n=8)
        box = L + V(.3, .4, -2.4)                            # hop do nghe
        b.box(box, 4.6, 2.6, 3.0, 'tan'); b.box(box + V(0, 0, 1.7), 4.9, 2.9, .6, 'team'); b.box(box + V(0, 0, 2.7), 2.4, .5, .5, 'black')


def soldier(code, j, act, t, b):
    L, R, info = hands(code, j, act, t)
    c, p = j['chest'], j['pelvis']
    legs_mesh(b, j, hose='hose', armour=code in ('enls', 'enbm'))
    if code == 'envil':
        torso(b, j, 'tan', skirt='leather', belt='team'); b.limb(j['sh' + 'L'], j['sh' + 'R'], 1.5, 1.5, 'team')
        face(b, j); h = j['head']
        b.tube(h + V(0, 0, 1.6), h + V(0, 0, 2.4), 4.8, 4.4, 'shaft', n=12); b.ball(h + V(0, 0, 3.0), 2.9, 2.9, 2.2, 'shaft')
        b.tube(h + V(0, 0, 2.4), h + V(0, 0, 3.2), 3.0, 3.0, 'team', n=10, caps=False)
        b.tube(c + V(-3.8, -3.6, -1), c + V(-3.8, 3.6, -1), 1.8, 1.8, 'white', n=8)
        sleeve = 'white'; glove = 'skin'
    elif code == 'enls':
        cape(b, j, math.sin(t) if act == 'walk' else 0)
        torso(b, j, 'team', skirt='mail', shoulders='steel'); lions(b, c + V(0, 0, -2), 3.8, 1.15)
        helm(b, j, 'great'); plume(b, j)
        sleeve = 'mail'; glove = 'steel'
    elif code == 'enlb':
        torso(b, j, 'green', skirt='green', shoulders='leather'); b.tube(c + V(3.4, 3.6, 1.6), p + V(2.8, -3.2, 1.2), 1.1, 1.1, 'team', n=6)
        b.tube(p + V(0, 0, .6), p + V(0, 0, 2.0), 3.8, 3.8, 'brass', n=10, caps=False, smooth=False)
        helm(b, j, 'hood'); sleeve = 'white'; glove = 'leather'
    elif code == 'enab':                                     # theo AoE2: giap nguc, ao choang vai xanh vien vang
        torso(b, j, 'steel', skirt='team', shoulders='steel', belt='leather')
        b.tube(c + V(0, 0, 3.8), c + V(0, 0, 6.2), 4.5, 2.7, 'team', n=12, caps=False)      # ao choang phu vai
        b.tube(c + V(0, 0, 3.4), c + V(0, 0, 4.0), 4.6, 4.5, 'brass', n=12, caps=False, smooth=False)
        if not j['prone']:                                    # ta ao sau lung
            b.slab([c + V(-3.4, -3.8, 4.4), c + V(-3.4, 3.8, 4.4), p + V(-4.8, 3.0, -.5), p + V(-5.4, .8, -2.6), p + V(-4.8, -2.4, -.8)], (-.7, 0, 0), 'team')
        for s in ('shL', 'shR'):
            b.ball(j[s] + V(0, 0, .5), 1.9, 1.9, 1.5, 'steel', n=8); b.ball(j[s] + V(0, 0, -.6), 1.95, 1.95, .5, 'brass', n=8)
        helm(b, j, 'armet')
        b.tube(j['neck'] + V(0, 0, -.6), j['head'] + V(0, 0, -1.4), 3.6, 3.0, 'steel', n=12, caps=False)    # giap co
        b.tube(p + V(-3.4, 2.0, .4), p + V(-5.4, 7.0, -2.2), 1.9, 1.5, 'leather', n=8)        # ong ten deo ngang hong
        for k in (-.7, .7): b.tube(p + V(-5.4, 7.0 + k, -2.2), p + V(-6.4, 9.4 + k, -3.6), .45, .45, 'white', n=4)
        sleeve = 'mail'; glove = 'leather'
    elif code == 'enxb':
        torso(b, j, 'team', skirt='team', shoulders='steel'); lions(b, c + V(0, 0, -2), 3.7, .75)
        helm(b, j, 'sallet'); h = j['head']; b.limb(h + V(-.6, 0, 3.6), h + V(-4.4, 0, 6.4), 1.4, .6, 'team')
        if not j['prone']:                                    # khien pavise deo lung
            q = c + V(-4.6, 0, -1.6)
            pts = [q + V(0, -4.6, 5.4), q + V(0, 0, 7.4), q + V(0, 4.6, 5.4), q + V(0, 4.6, -7), q + V(0, -4.6, -7)]
            b.slab(pts, (-1.2, 0, 0), 'team')
            for i in range(len(pts)): b.tube(pts[i] + V(-1.3, 0, 0), pts[(i + 1) % len(pts)] + V(-1.3, 0, 0), .55, .55, 'brass', n=4)
            b.box(q + V(-1.6, 0, -.4), .4, 1.4, 10, 'white')
        sleeve = 'mail'; glove = 'leather'
    elif code == 'enaq':
        torso(b, j, 'leather', skirt='team', shoulders='steel'); b.ball(c + V(1.2, 0, -.6), 2.9, 3.6, 3.4, 'steel')
        b.tube(c + V(3.6, 3.4, 1.4), p + V(2.8, -3.2, 1.6), .8, .8, 'team', n=6)
        helm(b, j, 'hat')
        for i in range(5):                                   # day dan cheo nguc
            u = i / 4; q = lerp(c + V(3.8, -3.2, 2.2), p + V(3.0, 3.0, 2.4), u); b.ball(q, .8, .8, 1.3, 'white', n=6)
        sleeve = 'team'; glove = 'leather'
    elif code == 'enbm':
        torso(b, j, 'team', skirt='team', shoulders='steel'); b.box(c + V(3.5, 0, -2.2), .5, 1.2, 6.5, 'white')
        b.box(c + V(3.5, 0, -1), .5, 4.4, 1.2, 'white'); helm(b, j, 'kettle'); sleeve = 'mail'; glove = 'leather'
    elif code == 'eneg':
        torso(b, j, 'tan', skirt='leather', belt='team'); b.ball(c + V(-3.4, 0, -1.6), 2.6, 3.4, 3.8, 'leather')
        b.tube(c + V(-3.6, -3.6, 2.4), c + V(-3.6, 3.6, 2.4), 1.4, 1.4, 'white', n=8)
        b.box(c + V(3.2, 0, -3), .8, 4.2, 5.2, 'leather'); b.tube(p + V(0, 0, 3.4), p + V(0, 0, 4.6), 3.6, 3.6, 'team', n=10)
        for k in (-2.4, .2, 2.8):                             # bo van va thuoc tho sau lung
            b.tube(c + V(-5.0, k, -6), c + V(-5.0, k * 1.15, 8.5), .8, .8, 'shaft', n=5)
        b.box(c + V(-5.2, 0, 1), 1.4, 8.4, 1.6, 'leather')
        helm(b, j, 'cap'); sleeve = 'team'; glove = 'leather'
    arm(b, j, 'L', L, sleeve, glove); arm(b, j, 'R', R, sleeve, glove)
    weapon(b, code, j, L, R, info)


# ---------------------------------------------------------------- hiep si
def horse(b, gait, t, act, coat='horse', mane='mane', emblem='cross'):
    """gait = goc buoc phi (None: dung)"""
    bob = 0 if gait is None else 1.4 * math.sin(gait * 2)
    body = V(0, 0, 14 + bob)
    b.ball(body + V(5.5, 0, .6), 6.0, 4.6, 5.0, coat); b.ball(body + V(-6, 0, 1), 6.2, 4.9, 5.2, coat)
    b.limb(body + V(-4, 0, .4), body + V(4, 0, 0), 4.6, 4.5, coat)
    nod = 0 if gait is None else 1.2 * math.sin(gait)
    neck, head = body + V(8, 0, 2), body + V(13.5 + nod, 0, 10.5)
    b.limb(neck, head, 3.6, 2.0, coat); b.limb(head, head + V(5.2, 0, -3.8), 2.3, 1.3, coat)
    b.ball(head + V(5.4, 0, -4), 1.5, 1.4, 1.3, mane, n=8)
    for k in (-1, 1):
        b.tube(head + V(-.6, k * 1.3, 1.4), head + V(-.2, k * 1.7, 4.6), .9, .05, coat, n=6)
        b.ball(head + V(1.8, k * 1.9, .2), .55, .55, .55, 'black', n=6)
    for i in range(5): b.ball(lerp(neck, head, i / 5) + V(-1.8, 0, 2.2), 1.6, 1.0, 2.0, mane, n=8)
    b.limb(body + V(-11.5, 0, 3), body + V(-15.5, 0, -3 + bob), 1.7, 2.3, mane)
    # bon chan: phi nuoc kieu
    for k, ff, offset in ((1, 1, 0), (-1, 1, .9), (1, -1, math.pi), (-1, -1, math.pi + .9)):
        top = body + V(ff * 6.6, k * 3.0, -2)
        if gait is None:
            knee, hoof = top + V(.3 if ff > 0 else -.9, 0, -5.6), V(ff * 6.8, k * 3.2, 1.2)
        else:
            s, c = math.sin(gait + offset), math.cos(gait + offset)
            a = math.radians(32 * s); bend = math.radians(75 * max(0, c))
            knee = top + V(math.sin(a), 0, -math.cos(a)) * 6.0
            back = bend if ff < 0 else -bend
            hoof = knee + V(math.sin(a + back), 0, -math.cos(a + back)) * 5.8
            hoof.z = max(hoof.z, 1.2)
        b.limb(top, knee, 2.3 if ff < 0 else 1.9, 1.2, coat); b.limb(knee, hoof, 1.15, .9, coat)
        b.tube(hoof + V(0, 0, .2), hoof + V(.3, 0, -1.2), 1.1, 1.4, mane, n=8)
    # ao giap vai cua ngua
    for k in (-1, 1) if emblem else ():                     # xe keo thi ngua khong mac ao
        cloth = [body + V(-10, k * 4.9, 3), body + V(9, k * 4.6, 3), body + V(9.5, k * 5.4, -5), body + V(3, k * 5.6, -3.6),
                 body + V(-3, k * 5.8, -5.4), body + V(-10.5, k * 5.6, -4)]
        b.slab(cloth, (0, k * .6, 0), 'team')
        b.box(body + V(-.5, k * 5.55, 1.8), 19, .4, .9, 'brass')
        if emblem != 'cross': emblem(k, body); continue
        for f in (-6, 4):
            b.box(body + V(f, k * 6.0, -1.4), .9, .4, 4.4, 'white'); b.box(body + V(f, k * 6.0, -.6), 3.2, .4, .9, 'white')
    if emblem:                                               # giap mat ngua va tua
        b.limb(head + V(.6, 0, 1.2), head + V(4.8, 0, -2.4), 2.0, 1.4, 'steel'); b.ball(head + V(1.4, 0, 2.0), .9, .9, .9, 'brass', n=6)
        b.limb(head + V(.2, 0, 2.6), head + V(-2.2, 0, 6.4), 1.3, .3, 'team')
        b.limb(neck + V(1.6, 0, -1.4), neck + V(-1.0, 0, 1.0), 4.0, 3.8, 'team')
        b.ball(body + V(0, 0, 4.6), 4.6, 3.6, 1.6, 'leather')
    if emblem: b.limb(head + V(3, 0, -1.6), body + V(2, 0, 7), .4, .4, 'black')
    return body


def knight(j, act, t, b, code='enkt'):
    gait = t if act == 'walk' else None
    body = horse(b, gait, t, act)
    seat = body + V(-.5, 0, 5.4)
    lean = .22 if act == 'walk' else 0
    lance_pitch, thrust = 74, 0
    if act == 'fire':
        lean = keys(t, 0, .2, .35, .4, .2, 0); lance_pitch = keys(t, 60, 15, 0, -6, 4, 45); thrust = keys(t, -2, -3, 3, 7, 3, 0)
    chest = seat + V(math.sin(lean) * 8, 0, math.cos(lean) * 8)
    k_ = dict(pelvis=seat, chest=chest, neck=chest + V(math.sin(lean) * 2, 0, 1.6), head=chest + V(math.sin(lean) * 2 + .4, 0, 4.6), prone=0.0)
    for k, side in ((1, 'L'), (-1, 'R')):
        k_['sh' + side] = chest + V(0, k * 4.6, .2); k_['hip' + side] = seat + V(0, k * 2.6, 0)
        k_['knee' + side] = seat + V(4.6, k * 5.8, -2.6); k_['foot' + side] = seat + V(2.6, k * 6.4, -8.4)
    legs_mesh(b, k_, hose='mail', boots='steel', armour=True)
    torso(b, k_, 'team', skirt='team', shoulders='steel'); lions(b, chest + V(0, 0, -2), 3.8, 1.1); helm(b, k_, 'great')
    plume = k_['head'] + V(0, 0, 3.6)
    wave = math.sin(t * 2) if act == 'walk' else 0
    b.limb(plume, plume + V(-2.6, 0, 2.6 + wave * .5), 1.0, 1.7, 'team'); b.limb(plume + V(-2.6, 0, 2.6), plume + V(-6, 0, .6 + wave), 1.7, .5, 'team')
    d = polar(lance_pitch)
    R = seat + V(2.5 + thrust, -5.4, 4.2)
    if act == 'cheer': R = chest + V(1, -5.4, 4 + 1.5 * math.sin(t * 6.3)); d = polar(84)
    b.tube(R - d * 7, R + d * 3, 1.0, .85, 'shaft', n=8); b.tube(R + d * 3, R + d * 20, .85, .5, 'shaft', n=8)
    b.tube(R + d * 2.4, R + d * 4.6, 2.0, .9, 'steel', n=8)
    b.tube(R + d * 20, R + d * 23.5, .95, .05, 'blade', n=4)
    f0 = R + d * 18.5
    b.slab([f0, f0 - d * 5.4, f0 - d * 2.7 + V(-9.5, 0, -1.0)], (0, .8, 0), 'team')
    b.box(f0 - d * 2.7 + V(-2.6, .6, -.3), 3.2, .3, 1.1, 'brass')
    L = chest + V(3.6, 4.6, -4)
    kite_shield(b, chest + V(.6, 5.6, -2.4), 'side')
    arm(b, k_, 'L', L, 'mail', 'steel'); arm(b, k_, 'R', R, 'mail', 'steel')


# ---------------------------------------------------------------- hoat anh
# ten, khung dau, so khung moi huong, so huong
SEQ = dict(stand=(0, 1, 8), walk=(8, 6, 8), fire=(56, 6, 8), idle1=(104, 8, 1), idle2=(112, 8, 1), die1=(120, 15, 1),
           die2=(135, 15, 1), crawl=(150, 6, 8), down=(198, 2, 8), up=(214, 2, 8), fireprone=(230, 6, 8), cheer=(278, 8, 1),
           drop=(286, 1, 1))
TOTAL = 287
CARRY = dict(carry=(TOTAL, 6, 8))                            # chi dan lang: ganh quang ve


def jobs(code=None):
    for name, (start, n, faces) in (dict(SEQ, **CARRY) if code == 'envil' else SEQ).items():
        for face_ in range(faces):
            for k in range(n):
                yield start + face_ * n + k, name, face_, k, n


def pose(code, name, face_, k, n):
    """dung mot khung bo binh"""
    angle = 2 * math.pi * face_ / 8
    if name in ('idle1', 'idle2', 'die1', 'die2', 'cheer', 'drop'):
        angle = math.radians(dict(idle1=180, idle2=135, die1=225, die2=135, cheer=180, drop=180)[name])
    t = k / (n - 1) if n > 1 else 0
    mounted = code in MOUNTED
    if name in ('die1', 'die2'):
        u = min(1, k / 9); a = math.radians(90) * u * u * (1 if name == 'die1' else .96)
        sign = -1 if name == 'die1' else 1

        def fall(p):
            f, l, z = p
            if mounted:                                      # ngua do nghieng
                return (f, l * math.cos(a) + z * math.sin(a) * sign, max(.6, z * math.cos(a) - l * math.sin(a) * sign + 4 * math.sin(a)))
            return (f * math.cos(a) + sign * z * math.sin(a), l * (1 + .35 * u), max(.6, z * math.cos(a) - sign * f * math.sin(a) + 2 * math.sin(a)))
        b = Body(angle, fall)
        b.size, b.fat = INF_SIZE, INF_FAT
        if mounted:
            knight(None, 'stand', 0, b, code)
        else:
            j = skeleton(crouch=4.5 * math.sin(math.pi * min(1, k / 7)), lean=sign * .35 * math.sin(math.pi * min(1, k / 8)))
            flail = math.sin(math.pi * min(1, k / 10))
            for side, s in (('L', 1), ('R', -1)): j['foot' + side] += V(2.5 * u * s, s * 1.2 * u, 0)
            soldier_down(code, j, b, flail, u)
        return
    b = Body(angle)
    b.size, b.fat = INF_SIZE, INF_FAT
    if name == 'carry':
        phase = 2 * math.pi * k / 6
        j = skeleton(phase, lean=.34)
        soldier(code, j, 'walk', phase, b)
        c = j['chest']
        b.ball(c + V(-5.2, 0, .6), 4.4, 4.8, 5.0, 'tan'); b.ball(c + V(-5.2, 0, 5.6), 2.2, 2.4, 1.6, 'leather')
        for f, l, z in ((-5.6, 1.6, 6.4), (-4.4, -1.4, 6.8), (-6.6, -.4, 5.8)): b.ball(c + V(f, l, z), 1.4, 1.4, 1.3, 'brass', n=6)
        return
    if name == 'walk':
        phase = 2 * math.pi * k / 6
        if mounted: knight(None, 'walk', phase, b, code)
        else: soldier(code, skeleton(phase, lean=.12), 'walk', phase, b)
        return
    act = 'fire' if name in ('fire', 'fireprone') else 'cheer' if name == 'cheer' else 'stand'
    if mounted:
        if name == 'crawl': knight(None, 'walk', 2 * math.pi * k / 6, b, code)
        elif act in ('fire', 'cheer'): knight(None, act, t, b, code)
        else: knight(None, 'stand', 0, b, code)
        return
    if name == 'fire':
        lean = keys(t, .05, -.05, -.08, .22, .18, .05) if code in ('enls', 'enbm', 'eneg') else .05
        soldier(code, skeleton(lean=lean, turn=.25 if code in ('enlb', 'enxb', 'enab', 'enaq') else 0), act, t, b)
    elif name == 'fireprone': soldier(code, prone(), 'fire', t, b)
    elif name == 'crawl': soldier(code, prone(2 * math.pi * k / 6), 'stand', 0, b)
    elif name in ('down', 'up'):
        u = (k + 1) / 3; u = u if name == 'down' else 1 - u
        j = mix(skeleton(), prone(), u); j['prone'] = 1.0 if u > .5 else 0.0
        soldier(code, j, 'stand', 0, b)
    elif name == 'cheer': soldier(code, skeleton(), 'cheer', t, b)
    elif name == 'idle1':
        j = skeleton(); turn = math.sin(2 * math.pi * t) * 1.6
        j['head'] += V(0, turn, 0)
        soldier(code, j, 'stand', 0, b)
    elif name == 'idle2':
        j = skeleton(crouch=math.sin(math.pi * t) * 1.6, lean=math.sin(math.pi * t) * .1)
        soldier(code, j, 'stand', 0, b)
    elif name == 'drop':
        j = skeleton()
        for side, s in (('L', 1), ('R', -1)): j['foot' + side] += V(s * 1.5, s, 1.5)
        soldier(code, j, 'stand', 0, b)
    else: soldier(code, skeleton(), 'stand', 0, b)


def soldier_down(code, j, b, flail, u):
    c = j['chest']
    legs_mesh(b, j, armour=code in ('enls', 'enbm'))
    body = dict(enab='team', enls='team', enlb='green', enxb='team', enaq='leather', enbm='team', eneg='tan', envil='tan')[code]
    torso(b, j, body, skirt='team' if code != 'eneg' else 'leather', shoulders=None if code == 'eneg' else 'steel' if code != 'enlb' else 'green')
    helm(b, j, dict(enab='armet', enls='great', enlb='hood', enxb='sallet', enaq='hat', enbm='kettle', eneg='cap', envil='cap')[code])
    L = c + V(1 + 3 * flail, 5 + 2 * flail, -4 + 7 * flail); R = c + V(1 + 2 * flail, -5 - 2 * flail, -4 + 9 * flail)
    arm(b, j, 'L', L); arm(b, j, 'R', R)
    if u < .5:                                               # vu khi roi khoi tay
        d = polar(70)
        b.tube(R - d * 2, R + d * 11, .8, .5, 'blade' if code == 'enls' else 'shaft', n=6)
    if code == 'enls': kite_shield(b, L + V(1, 1, -1))


# ---------------------------------------------------------------- ket xuat
def clear():
    for o in [o for o in bpy.context.scene.collection.objects if o.type == 'MESH']:
        me = o.data; bpy.data.objects.remove(o); bpy.data.meshes.remove(me)


class Renderer:
    def __init__(s, W, H, pal, tmp):
        s.W, s.H, s.pal, s.tmp = W, H, B.Palette(pal), tmp
        s.sc = B.setup(W, H)
        cam = s.sc.camera
        s.sc.render.use_persistent_data = True
        B.use_gpu(s.sc)
        for o in list(s.sc.collection.objects):              # nang gat hon cong trinh cho ro khoi nho
            if o.type != 'LIGHT': continue
            if o.data.energy > 2:
                o.data.energy, o.data.angle, o.data.color = 4.1, math.radians(1.5), (1, .92, .8)
                o.rotation_euler = Vector((.62, .1, 1)).to_track_quat('Z', 'Y').to_euler()     # bong ngan
            else: o.data.energy, o.data.color = .55, (.65, .76, 1)
        rim = bpy.data.lights.new('rim', 'SUN'); rim.energy, rim.color = 1.3, (.85, .9, 1)          # vien sang tach khoi nen
        rim.use_shadow = False                                              # khong de vet bong thu hai
        o = bpy.data.objects.new('rim', rim); s.sc.collection.objects.link(o)
        o.rotation_euler = Vector((-.9, -.35, .55)).to_track_quat('Z', 'Y').to_euler()
        s.sc.world.node_tree.nodes['Background'].inputs[1].default_value = .38

    def frame(s):
        # khu nhieu ton gap 20 lan; thu anh tu co gap 3 la du min (render_state tu bat lai sau moi khung)
        s.sc.cycles.samples, s.sc.cycles.use_denoising = 12, False
        rgb, cover, team, sh = B.render_state(s.sc, s.tmp)
        solid = cover > .42
        pad = np.pad(solid, 1)
        edge = solid & ~(pad[:-2, 1:-1] & pad[2:, 1:-1] & pad[1:-1, :-2] & pad[1:-1, 2:])
        under = solid & ~(pad[2:, 1:-1] & pad[1:-1, 2:])      # vien duoi va phai dam hon
        dark = np.ones(cover.shape); dark[edge] = .72; dark[under] = .48
        cov = np.where(solid, 1.0, 0.0)
        body = s.pal.body(rgb, cov, team, dark)
        shadow = ((sh > .3) & ~solid).astype(np.uint8)
        return body, shadow


INF_SIZE, INF_FAT = .93, 1.18                              # ty le phong dai kieu bo binh RA2
INFANTRY = dict(envil=112, enls=112, enlb=112, enxb=112, enab=112, eneg=112, enkt=144, enaq=112, enbm=112)
QUICK = [(f, 'stand', f, 0, 1) for f in (2, 3, 4, 5, 6)] + [(0, 'walk', 4, 1, 6), (0, 'walk', 6, 2, 6), (0, 'fire', 6, 3, 6),
                                                             (0, 'fire', 4, 1, 6), (0, 'fireprone', 6, 3, 6), (0, 'die1', 0, 6, 15),
                                                             (0, 'die1', 0, 14, 15)]


# ---------------------------------------------------------------- xe va thuyen
def wheel(b, f, l, z, r, spin, spokes=8):
    pt = lambda a, k=1.0: V(f + r * k * math.cos(a), l, z + r * k * math.sin(a))
    for i in range(14):
        a0, a1 = 2 * math.pi * i / 14, 2 * math.pi * (i + 1) / 14
        b.tube(pt(a0), pt(a1), 1.25, 1.25, 'leather', n=6)
        b.tube(pt(a0, 1.14), pt(a1, 1.14), .55, .55, 'steel', n=5)
    for i in range(spokes):
        b.tube(V(f, l, z), pt(spin + 2 * math.pi * i / spokes, .9), .55, .55, 'shaft', n=5)
    b.ball(V(f, l, z), 1.7, 2.1, 1.7, 'brass', n=8)


def pennant(b, base, height, length, wave, m='team'):
    top = base + V(0, 0, height)
    b.tube(base, top, .7, .6, 'shaft', n=6); b.ball(top + V(0, 0, .8), 1.0, 1.0, 1.0, 'brass', n=6)
    n = 6
    for i in range(n):
        u0, u1 = i / n, (i + 1) / n
        sway = lambda u: math.sin(u * 5 - wave) * 1.4 * u
        high = lambda u: top.z - .5 - 5.0 * u * .45
        low = lambda u: top.z - 6.5 + 5.0 * u * .25
        b.slab([V(base.x - length * u0, base.y + sway(u0), low(u0)), V(base.x - length * u1, base.y + sway(u1), low(u1)),
                V(base.x - length * u1, base.y + sway(u1), high(u1)), V(base.x - length * u0, base.y + sway(u0), high(u0))], (0, .7, 0), m)
        if 0 < i < 4:
            mid = (high(u0) + low(u0)) / 2
            b.box(V(base.x - length * (u0 + u1) / 2, base.y + sway((u0 + u1) / 2) + .8, mid), length / n * .8, .3, 1.2, 'brass')


def crewman(b, at, reach, helmet='kettle', lean=.1):
    """nguoi dieu khien dung tai at, hai tay dua toi reach"""
    j = skeleton(lean=lean)
    j = {k: (v + at if k != 'prone' else v) for k, v in j.items()}
    legs_mesh(b, j); torso(b, j, 'team', skirt='leather', shoulders='steel'); helm(b, j, helmet)
    for side, k in (('L', 1), ('R', -1)): arm(b, j, side, reach + V(0, k * 2.6, 0))


def wagon(b, half_len, half_w, deck, r, spin):
    for f in (-half_len + 2.5, half_len - 2.5):
        for k in (-1, 1): wheel(b, f, k * (half_w + 1.4), r, r, spin)
        b.tube(V(f, -half_w - 1.4, r), V(f, half_w + 1.4, r), .8, .8, 'steel', n=6)
    for k in (-1, 1): b.box(V(0, k * (half_w - 1), deck), half_len * 2 + 2, 2.4, 2.6, 'leather')
    for i in range(int(half_len * 2 / 3.2)):
        b.box(V(-half_len + 1.6 + i * 3.2, 0, deck + 1.6), 2.9, half_w * 2, 1.0, 'shaft' if i % 2 else 'tan')


def hang_shield(b, f, l, z, side, s=1.0):
    """khien nho treo ngoai than xe, thuyen"""
    pts = [V(f - 3.0 * s, l, z + 2.6 * s), V(f + 3.0 * s, l, z + 2.6 * s), V(f + 2.6 * s, l, z - 1.4 * s), V(f, l, z - 4.4 * s), V(f - 2.6 * s, l, z - 1.4 * s)]
    b.slab(pts, (0, side * 1.0, 0), 'team')
    for i in range(5): b.tube(pts[i] + V(0, side * 1.1, 0), pts[(i + 1) % 5] + V(0, side * 1.1, 0), .42, .42, 'brass', n=4)
    b.box(V(f, l + side * 1.2, z - .4 * s), .8, .4, 5.4 * s, 'white'); b.box(V(f, l + side * 1.2, z + .9 * s), 3.8 * s, .4, .8, 'white')


def smithy(b, anim, k):
    spin = -math.pi / 2 / 4 * k if anim == 'walk' else 0
    jolt = (.5 if k % 2 else 0) if anim == 'walk' else 0
    t = k / 5 if anim == 'fire' else 0
    wagon(b, 15, 7.5, 9 + jolt, 6.5, spin)
    z = 11.6 + jolt
    for side in (-1, 1):
        b.box(V(-1, side * 7.8, z + 2), 22, 1.0, 4.2, 'team'); b.box(V(-1, side * 8.4, z + 3.6), 22, .5, .9, 'brass')
        for f in (-9, -1, 7): hang_shield(b, f, side * 8.6, z + 2, side, .9)
    pot = V(7, 0, z)
    tip = keys(t, 0, -.15, .5, .7, .4, 0) if anim == 'fire' else 0
    mouth = pot + V(math.sin(tip) * 7, 0, math.cos(tip) * 7)
    b.tube(pot + V(0, 0, 1), mouth, 4.0, 5.8, 'black', n=12, caps=False, smooth=False)
    b.ball(pot + V(0, 0, 1.6), 4.0, 4.0, 2.2, 'black'); b.tube(mouth + V(-.2, 0, -.6), mouth, 6.2, 6.2, 'steel', n=12, caps=False, smooth=False)
    flick = math.sin(k * 2.3)
    for i, (df, dl, h) in enumerate(((0, 0, 6), (2.2, 1.8, 4), (-2, -1.6, 4.6), (1, -2.4, 3.4), (-1.6, 2, 3.2))):
        base = mouth + V(df * .8, dl * .8, -.2)
        b.tube(base, base + V(flick * (i % 3 - 1), 0, h + flick * (-1) ** i), 1.7, .1, 'flash', n=6)
    for f, l in ((-7, -3.4), (-7, 3.4), (-12, 0)):
        b.tube(V(f, l, z), V(f, l, z + 7), 3.0, 3.0, 'leather', n=10)
        for h in (1.5, 5.5): b.tube(V(f, l, z + h - .4), V(f, l, z + h + .4), 3.2, 3.2, 'steel', n=10)
    for side in (-1, 1): b.tube(V(14, side * 5, 9), V(25, side * 4, 6.5), .8, .7, 'shaft', n=6)
    pennant(b, V(-13, 5.5, z), 17, 9, (2 * math.pi * k / 4) if anim == 'walk' else 1)
    walk = 2 * math.pi * k / 4 if anim == 'walk' else None
    crewman(b, V(-21, -1, 0), V(-13, -1, 14), 'kettle', .2)
    if anim == 'fire' and 2 <= k <= 4:                       # vet dau lua phun ra
        reach = (k - 1) * 9
        for i in range(k + 3):
            u = (i + 1) / (k + 3); r = 1.6 + 3.2 * u
            b.ball(mouth + V(reach * u + 3, math.sin(i * 2.7) * 2.2 * u, 3 * math.sin(math.pi * u) - 4 * u), r, r * .8, r * .7, 'flash', smooth=False, n=7)


TREB = 1.35                                                    # may to hon; nguoi giu co bang linh bo


def trebuchet(b, anim, k):
    before = set(bpy.context.scene.collection.objects)
    spin = -math.pi / 2 / 4 * k if anim == 'walk' else 0
    jolt = (.5 if k % 2 else 0) if anim == 'walk' else 0
    t = k / 5 if anim == 'fire' else 0
    wagon(b, 19, 9, 8 + jolt, 6, spin)
    z = 10 + jolt; pivot = V(1, 0, z + 21)
    for side in (-1, 1):
        for f in (-9, 11): b.tube(V(f, side * 8, z), pivot + V(0, side * 6, 0), 1.6, 1.3, 'shaft', n=6)
        b.tube(V(-4, side * 7.2, z + 9), V(6.5, side * 7.2, z + 9), 1.0, 1.0, 'leather', n=6)
        b.box(V(1, side * 8.6, z + 2), 24, 1.0, 3.6, 'team'); b.box(V(1, side * 9.2, z + 3.4), 24, .5, .8, 'brass')
    b.tube(pivot + V(0, -7.5, 0), pivot + V(0, 7.5, 0), 1.5, 1.5, 'steel', n=8)
    for side in (-1, 1):
        for f in (-11, -1, 9): hang_shield(b, f, side * 10.2, z + 2.4, side)
        for f in (-9, 11):                                   # dai sat om cot
            for u in (.3, .65): b.ball(V(f, side * 8, z).lerp(pivot + V(0, side * 6, 0), u), 1.9, 1.9, 1.1, 'black', n=8)
        b.tube(V(-9, side * 7.6, z + 4), V(6, side * 6.6, z + 17), .8, .8, 'shaft', n=6)
    ang = keys(t, 203, 185, 135, 88, 58, 120) if anim == 'fire' else 203
    d = polar(ang)
    long_end, short_end = pivot + d * 23, pivot - d * 8.5
    b.tube(short_end, long_end, 1.9, 1.1, 'tan', n=8)
    weight = short_end + V(0, 0, -5.5)
    b.tube(short_end, weight, .7, .7, 'black', n=6)
    b.box(weight + V(0, 0, -1.6), 8, 8.6, 7.4, 'leather')
    for f in (-2.4, 2.4): b.box(weight + V(f, 0, -1.6), 1.1, 9.1, 7.8, 'steel')
    lag = keys(t, -55, -75, -100, 20, 0, -80) if anim == 'fire' else -55
    pouch = long_end + polar(ang + lag) * 9 if anim == 'fire' else V(long_end.x + 8, 0, z + 2)
    for side in (-1, 1): b.tube(long_end, pouch + V(0, side * 1.2, 0), .35, .35, 'white', n=4)
    b.ball(pouch, 2.0, 2.4, 1.2, 'leather', n=8)
    if anim != 'fire' or k < 3: b.ball(pouch + V(0, 0, 1.4), 2.6, 2.6, 2.6, 'mail', n=8)
    for i, (f, l) in enumerate(((-15, 4.5), (-15, -4.5), (-11.5, 0))): b.ball(V(f, l, z + 2), 2.6, 2.6, 2.4, 'mail', n=8)
    pennant(b, V(16, -7.5, z), 16, 9, (2 * math.pi * k / 4) if anim == 'walk' else 1)
    for o in set(bpy.context.scene.collection.objects) - before:
        o.data.transform(Matrix.Scale(TREB, 4))
    at = V(-27 * TREB, 4 * TREB, 0)
    crewman(b, at, at + V(8, 0, 13), 'sallet', .15)
    at = V(-4 * TREB, -16 * TREB, 0)
    crewman(b, at, at + V(1, 6, 13), 'kettle', .1)


def hull(b, half_len, beam, height, lift):
    """than thuyen: cac mat cat noi nhau"""
    n = 18; sections = []
    for i in range(n + 1):
        u = i / n * 2 - 1
        w = beam * max(.04, 1 - abs(u) ** (2.6 if u < 0 else 1.9)) * (1 if u > -.8 else .86)
        deck = height + lift * abs(u) ** 3
        keel = .2 + (deck * .55) * max(0, abs(u) - .7) / .3
        sections.append((u * half_len, w, deck, keel))
    def strip(a, c, m):
        for (s0, s1) in zip(sections, sections[1:]):
            pts = [a(s0), a(s1), c(s1), c(s0)]
            b.add([b.w(p) for p in pts], [[0, 1, 2, 3]], m)
    for side in (-1, 1):
        low = lambda s, side=side: (s[0] * .86, side * s[1] * .45, s[3])
        mid = lambda s, side=side: (s[0] * .96, side * s[1] * .9, s[3] + (s[2] - s[3]) * .42)
        top = lambda s, side=side: (s[0], side * s[1], s[2])
        rail = lambda s, side=side: (s[0], side * s[1], s[2] + 2.6)
        strip(low, mid, 'hull'); strip(mid, top, 'hull'); strip(top, rail, 'team')
        for s0, s1 in zip(sections, sections[1:]):
            b.tube(V(*rail(s0)), V(*rail(s1)), .8, .8, 'brass', n=5)
            b.tube(V(*mid(s0)), V(*mid(s1)), .7, .7, 'leather', n=5)
        strip(lambda s: (s[0] * .86, 0, s[3]), low, 'hull')
    strip(lambda s: (s[0], -s[1], s[2]), lambda s: (s[0], s[1], s[2]), 'deck')
    bow = V(half_len, 0, height + lift)                       # dau rong ma vang o mui
    b.limb(bow + V(-1, 0, -1), bow + V(3.4, 0, 5.4), 2.0, 1.4, 'brass'); b.limb(bow + V(3.4, 0, 5.4), bow + V(7.6, 0, 5.0), 1.9, .8, 'brass')
    for k in (-1, 1): b.tube(bow + V(3.6, k * 1.0, 6.2), bow + V(1.0, k * 2.2, 9.6), .7, .05, 'team', n=5)
    b.box(V(-half_len - .6, 0, height + lift * .5), 1.4, 5.0, lift + 5, 'brass')


def castle(b, f, length, width, z, h):
    b.box(V(f, 0, z + h / 2), length, width, h, 'hull')
    b.box(V(f, 0, z + h + .4), length + 1.6, width + 1.6, 1.2, 'deck')
    for side in (-1, 1):
        for i in range(4):
            x = f - length / 2 + 1.4 + i * (length - 2.8) / 3
            b.box(V(x, side * (width / 2 + .4), z + h + 2.6), 2.4, 1.0, 3.4, 'team' if i % 2 == 0 else 'white')
    for end in (-1, 1):
        for i in (-1, 0, 1):
            b.box(V(f + end * (length / 2 + .4), i * width * .3, z + h + 2.6), 1.0, 2.4, 3.4, 'team' if i == 0 else 'white')


def mast(b, f, z, height, yard_w, sail_h, billow, wave, emblem, flag_len):
    b.tube(V(f, 0, z), V(f, 0, z + height), 1.6, .8, 'shaft', n=8)
    top = z + height - 6
    if emblem:                                               # choi quan sat
        b.tube(V(f, 0, top + .6), V(f, 0, top + 4.4), 2.6, 3.8, 'hull', n=10, caps=False, smooth=False)
        b.tube(V(f, 0, top + 4.0), V(f, 0, top + 5.0), 4.0, 4.0, 'brass', n=10, caps=False)
    cos_, sin_ = math.cos(.55), math.sin(.55)                # xoay xa ngang de nhin ngang van thay buom

    def turn(p): return (f + (p[0] - f) * cos_ - p[1] * sin_, (p[0] - f) * sin_ + p[1] * cos_, p[2])
    b.tube(V(*turn((f + 1.4, -yard_w, top))), V(*turn((f + 1.4, yard_w, top))), .9, .9, 'leather', n=6)
    cols, rows = 12, 10
    def pt(i, j):
        u, v = i / cols, j / rows
        return (f + 1.8 + billow * math.sin(math.pi * (.12 + v * .76)) * math.sin(math.pi * (.08 + u * .84)),
                (u * 2 - 1) * yard_w * (1 - .1 * v), top - sail_h * v + (.6 * math.sin(u * 6 + wave) if j == rows else 0))
    for i in range(cols):
        for j in range(rows):
            u, v = (i + .5) / cols * 2 - 1, (j + .5) / rows
            m = 'sail'
            if emblem and (abs(u) < .17 or .4 < v < .6):        # thap tu Thanh George chay het la buom
                m = 'team'
            elif j in (0, rows - 1): m = 'team'
            b.add([b.w(turn(p)) for p in (pt(i, j), pt(i + 1, j), pt(i + 1, j + 1), pt(i, j + 1))], [[0, 1, 2, 3]], m)
    for side in (-1, 1):
        b.tube(V(f, 0, z + height), V(f - 6, side * yard_w * .9, z), .22, .22, 'rope', n=4)
    pennant(b, V(f, 0, z + height - 1), 8, flag_len, wave)


def wake(b, half_len, beam, k):
    for side in (-1, 1):
        for i in range(7):
            u = (i + (k % 4) / 4) / 7
            f = half_len * (.75 - 1.9 * u); l = side * (beam * (.75 + .55 * u))
            r = 2.3 * (1 - u * .65)
            b.ball(V(f, l, .2), r * 1.6, r, .7, 'white', smooth=False, n=7)
    for i in range(4):
        r = 2.2 - i * .35
        b.ball(V(-half_len - 3 - i * 4 - (k % 4), math.sin(i * 2 + k) * 2, .2), r * 1.6, r * 1.2, .6, 'white', smooth=False, n=7)


def ship(b, rose, anim, k):
    half, beam, height, lift = (44, 13, 10, 8) if rose else (30, 11, 8, 6)
    wave = 2 * math.pi * k / 4 if anim == 'walk' else 1
    bob = .9 * math.sin(wave) if anim == 'walk' else 0
    keep = b.warp; b.size = 1.18
    b.warp = lambda p: (p[0], p[1], p[2] + bob * (.4 + p[0] / half * .6))
    hull(b, half, beam, height, lift)
    castle(b, half * .66, half * .36, beam * 1.3, height + 1, 5 if rose else 4)
    castle(b, -half * .66, half * .44, beam * 1.5, height + 1, 9 if rose else 6)
    b.tube(V(half * .92, 0, height + 8), V(half * 1.3, 0, height + 17), 1.0, .6, 'shaft', n=6)
    billow = 5.5 + (1.2 * math.sin(wave) if anim == 'walk' else 0)
    if rose:
        mast(b, 2, height, 56, 17, 25, billow, wave, True, 14)
        mast(b, 24, height, 44, 12, 19, billow * .8, wave + 1, False, 10)
        mast(b, -24, height + 9, 36, 10, 15, billow * .7, wave + 2, False, 10)
        t = k / 5
        for side in (-1, 1):
            for i in range(7):
                f = -24 + i * 8
                w = beam * max(.04, 1 - abs(f / half) ** 2.2)
                z = height * .62 + 1
                b.box(V(f, side * w * .97, z), 3.4, 1.2, 3.2, 'black')
                recoil = 1.6 if anim == 'fire' and k in (2, 3) else 0
                b.tube(V(f, side * (w - 2), z), V(f, side * (w + 3.4 - recoil), z), 1.2, 1.0, 'black', n=7)
                if anim == 'fire' and k >= 1 and i % 2 == 0:
                    if k <= 2: b.ball(V(f, side * (w + 8), z), 3.4, 5.6, 3.4, 'flash', smooth=False, n=7)
                    else:
                        r = 1.6 + (k - 2) * .9
                        b.ball(V(f - (k - 2), side * (w + 7 + (k - 2) * 2.5), z + (k - 2) * 1.4), r, r, r, 'smoke', smooth=False, n=7)
    else:
        mast(b, -1, height, 42, 14, 21, billow, wave, True, 12)
        for side in (-1, 1):
            for i in range(5):
                f = -13 + i * 6.4; hang_shield(b, f, side * (beam * max(.04, 1 - abs(f / half) ** 2.2) + .9), height + 1.4, side, .75)
        base = V(half * .66, 0, height + 7)
        recoil = keys(k / 5, 0, 0, 3.5, 2.4, 1, 0) if anim == 'fire' else 0
        b.tube(base, base + V(0, 0, 3), 1.4, 1.2, 'leather', n=8)
        head = base + V(-recoil, 0, 4)
        b.tube(head + V(-7, 0, 0), head + V(7, 0, 0), 1.2, 1.0, 'shaft', n=6)
        for side in (-1, 1):
            end = head + V(1 - (3 if anim != 'fire' or k < 2 else 0), side * 8, 0)
            b.tube(head + V(5, 0, 0), end, .9, .6, 'steel', n=6)
            b.tube(end, head + V(-5 if anim != 'fire' or k < 2 else 4, 0, .4), .3, .3, 'white', n=4)
        if anim != 'fire' or k < 2: b.tube(head + V(-5, 0, 1), head + V(10, 0, 1), .6, .6, 'blade', n=5)
        elif k < 5: b.tube(head + V(8 + (k - 2) * 9, 0, 1.5), head + V(20 + (k - 2) * 9, 0, 1.5), .8, .1, 'blade', n=5)
        for side in (-1, 1):
            for f in (-11, -2, 7):
                w = beam * max(.04, 1 - abs(f / half) ** 2.2)
                b.ball(V(f, side * (w + .8), height + .6), 3.0, .8, 3.0, 'team', n=10); b.ball(V(f, side * (w + 1.5), height + .6), 1.0, .5, 1.0, 'brass', n=8)
    b.warp = keep
    if anim == 'walk': wake(b, half, beam, k)


VEHICLES = dict(enos=(128, smithy), enww=(288, trebuchet), enwc=(192, lambda b, a, k: ship(b, False, a, k)),
                enmr=(256, lambda b, a, k: ship(b, True, a, k)))
MOUNTED, NOFIRE = {'enkt'}, set()                             # french.py them vao
VFRAMES = dict(stand=(0, 1), walk=(32, 4), fire=(160, 6))


def build_vehicle(code, pal, out, tmp, quick):
    size, model = VEHICLES[code]; R = Renderer(size, size, pal, tmp)
    if quick: todo = [(i, a, f, k) for i, (a, f, k) in enumerate(
        [('stand', f, 0) for f in (0, 4, 8, 12, 16, 20, 24, 28)] + [('walk', 24, 1), ('fire', 24, 1), ('fire', 24, 2), ('fire', 24, 4)])]
    else: todo = [(start + f * n + k, a, f, k) for a, (start, n) in VFRAMES.items() if not (a == 'fire' and code in NOFIRE)
                  for f in range(32) for k in range(n)]
    if quick and code in NOFIRE: todo = [t for t in todo if t[1] != 'fire']
    bodies = [None] * len(todo); shadows = [None] * len(todo)
    for at, anim, face_, k in todo:
        clear(); model(Body(-2 * math.pi * face_ / 32), anim, k)          # game danh so huong THEO chieu kim dong ho
        bodies[at], shadows[at] = R.frame()
    open(f'{out}/{code}.shp', 'wb').write(ghi_shp(bodies + shadows))
    clipped = any(f[0].any() or f[-1].any() or f[:, 0].any() or f[:, -1].any() for f in bodies)
    print(f'{code}: {len(bodies)} khung{" (CHAM VIEN KHUNG)" if clipped else ""}', flush=True)


def build_infantry(code, pal, out, tmp, quick):
    size = INFANTRY[code]; R = Renderer(size, size, pal, tmp)
    todo = QUICK if quick else list(jobs(code))
    bodies = [None] * len(todo); shadows = [None] * len(todo)
    for i, (index, name, face_, k, n) in enumerate(todo):
        clear(); pose(code, name, face_, k, n)
        at = i if quick else index
        bodies[at], shadows[at] = R.frame()
    open(f'{out}/{code}.shp', 'wb').write(ghi_shp(bodies + shadows))
    ys, xs = np.nonzero(bodies[0])
    print(f'{code}: {len(bodies)} khung, cao {ys.max() - ys.min() + 1}, chan y {ys.max() - size // 2}', flush=True)


def main(argv):
    quick = '--quick' in argv; argv = [a for a in argv if a != '--quick']
    if len(argv) < 2: raise SystemExit(__doc__)
    pal, out = argv[0], argv[1]; os.makedirs(out, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        for code in argv[2:] or [*INFANTRY, *VEHICLES]:
            (build_vehicle if code in VEHICLES else build_infantry)(code, pal, out, tmp, quick)


if __name__ == '__main__': main(sys.argv[1:])
