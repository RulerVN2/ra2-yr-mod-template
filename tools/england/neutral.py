"""100 cong trinh trung lap (KN001..KN100) va 24 prop (KP01..KP24) phuc vu ve ban do.

Thiet ke rieng, lay cam hung chung tu dong game chien thuat trung co (cho, tu vien, nha tho, trai linh,
ben thuyen, phe tich...). Khong chep tai san game nao.

Chay: python tools/england/neutral.py <unittem.pal> <thu muc ra> [MA ...] [--quick] [--jobs i/n]
      python tools/england/neutral.py --ini        (ghi mod/neutral_rules.ini, mod/neutral_art.ini)
Anh da co thi bo qua (xoa file de dung lai).
"""
import math, os, random, sys, tempfile
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.dirname(HERE))
import build as B
from build import (box, cyl, cone, beam, gable, house, turret, spire, wall_run, post, steps, chimney, barrel, crate,
                   sack, log, wheel, fence, window, arch, panel, banner, timbers, flag, merlons_box, merlons_ring, prism)
from make_hud_xoviet import ghi_shp

B.STYLE.update(
    red=((176, 52, 40), None, None, .1), blue=((56, 86, 160), None, None, .1), green=((66, 120, 62), None, None, .15),
    yellow=((214, 170, 60), None, None, .1), leaf=((70, 110, 44), None, None, .7), leaf2=((100, 134, 52), None, None, .7),
    pine=((38, 78, 48), None, None, .6), bark=((92, 64, 40), None, None, .4), hay=((210, 176, 84), None, None, .55),
    marble=((222, 216, 200), (150, 140, 120), (9, 6), .25), brick=((170, 88, 62), (96, 56, 42), (6, 3), .4),
    sand=((206, 180, 128), (130, 108, 72), (9, 5), .45), clay=((168, 96, 60), None, None, .35),
    bone=((224, 216, 192), None, None, .2), soil=((104, 74, 48), None, None, .6), crop=((168, 160, 60), None, None, .6),
    snowcloth=((232, 228, 214), None, None, .1),
    water=((62, 98, 100), None, None, .35),
    # mai da xam (xanh cua bang mau don vi bi nga tim)
    slate=((100, 104, 108), None, None, .45), slate2=((76, 80, 86), None, None, .45), slate3=((134, 138, 140), None, None, .35))

ITEMS = {}                                                     # ma -> (ham, n, m, cao, ten)


def item(code, name, n, m, top):
    def wrap(fn):
        assert code not in ITEMS, code
        ITEMS[code] = (fn, n, m, top, name)
        return fn
    return wrap


# ---------------------------------------------------------------- bo phan dung chung
def blob(u, v, z, r, mat, squash=1.):
    """khoi cau nhieu mat: tan cay, cuu, dong tuyet"""
    import bmesh, bpy
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1)
    rng = random.Random(int(u * 97 + v * 53 + z))
    for p in bm.verts:
        k = r * B.L * rng.uniform(.82, 1.18)
        c = p.co.copy(); p.co = (c.x * k, c.y * k, c.z * k * squash)
    me = bpy.data.meshes.new('o'); bm.to_mesh(me); bm.free(); me.materials.append(B.material(mat))
    o = bpy.data.objects.new('o', me); o.location = B.P(u, v, z); bpy.context.scene.collection.objects.link(o)


def ground(n, m, mat='dirt'):
    B.yard(n, m, 'pave' if mat == 'pave' else None)


def hip(u0, v0, u1, v1, z, h, mat='slate'):
    """mai bon canh"""
    cu, cv = (u0 + u1) / 2, (v0 + v1) / 2
    lo = [(u0 - .08, v0 - .08, z), (u1 + .08, v0 - .08, z), (u1 + .08, v1 + .08, z), (u0 - .08, v1 + .08, z)]
    du, dv = (u1 - u0) * .28, (v1 - v0) * .28
    hi = [(cu - du, cv - dv, z + h), (cu + du, cv - dv, z + h), (cu + du, cv + dv, z + h), (cu - du, cv + dv, z + h)]
    prism(lo, hi, mat)
    for a, b_ in zip(lo, hi): beam(a, b_, 1.8, 'timber')


def hall(u0, v0, u1, v1, wall=26, ridge=48, roof='slate', body='plaster', axis='u', base=10, stone='stone', door=True):
    house(u0, v0, u1, v1, base, wall, ridge, axis, roof, stone, body)
    if door: arch('v', v1, u0 + (u1 - u0) * .5, 0, min(.28, (u1 - u0) * .35), min(22, wall - 4), fill='timber')
    for s in (u0 + (u1 - u0) * .18, u0 + (u1 - u0) * .82): window('v', v1, s, wall * .45, .12, 9)
    window('u', u1, (v0 + v1) / 2, wall * .45, .12, 9)


def hut(u0, v0, u1, v1, axis='u', body='wood', roof='thatch'):
    box(u0, v0, u1, v1, 0, 18, body)
    gable(u0, v0, u1, v1, 18, 36, axis, roof, body, timbered=False)
    arch('v', v1, (u0 + u1) / 2, 0, .2, 15, 'timber')


def round_hut(u, v, r, h=16, body='clay', roof='thatch'):
    cyl(u, v, r, 0, h, body, 12); cone(u, v, r + .1, h, h + 22, roof, 12); cone(u, v, r * .4, h + 14, h + 28, roof, 8)
    box(u - .07, v + r - .03, u + .07, v + r + .02, 0, 11, 'dark')


def stall(u, v, cloth='red', goods='sack', w=.34):
    for du in (-w, w):
        for dv in (-.18, .22): beam((u + du, v + dv, 0), (u + du, v + dv, 22 if dv < 0 else 17), 2.2)
    box(u - w, v - .02, u + w, v + .2, 0, 9, 'plank')
    n = 5
    for i in range(n):
        a, b = u - w - .05 + (2 * w + .1) * i / n, u - w - .05 + (2 * w + .1) * (i + 1) / n
        q = [(a, v - .24, 25), (b, v - .24, 25), (b, v + .28, 17), (a, v + .28, 17)]
        prism(q, [(x, y, z + 1.6) for x, y, z in q], cloth if i % 2 == 0 else 'snowcloth')
    rng = random.Random(int(u * 31 + v * 17))
    for i in range(5):
        gu = u - w + .1 + i * (2 * w - .2) / 4
        if goods == 'sack': sack(gu, v + .1, 9)
        else: cyl(gu, v + .1, .055, 9, 14, rng.choice((goods, 'leaf2', 'yellow', 'red')), 8)


def cross(u, v, z, h=14, mat='gold'):
    beam((u, v, z), (u, v, z + h), 2.2, mat); beam((u - .1, v + .0, z + h * .68), (u + .1, v, z + h * .68), 2.0, mat)


def sails(u, v, z, r, turn=.5, cloth='snowcloth'):
    """canh coi xay gio, quay tren mat v"""
    beam((u, v - .12, z), (u, v + .06, z), 4, 'iron')
    for i in range(4):
        a = turn + i * math.pi / 2
        su, sz = math.cos(a) * r / B.L, math.sin(a) * r
        beam((u, v + .06, z), (u + su, v + .06, z + sz), 2.4, 'wood')
        nu, nz = -math.sin(a) * 9 / B.L, math.cos(a) * 9
        q = [(u + su * .22, z + sz * .22), (u + su, z + sz), (u + su + nu, z + sz + nz), (u + su * .22 + nu, z + sz * .22 + nz)]
        prism([(a_, v + .07, b_) for a_, b_ in q], [(a_, v + .095, b_) for a_, b_ in q], cloth)


def well(u, v, roof='slate'):
    cyl(u, v, .2, 0, 10, 'stone', 12); cyl(u, v, .14, 10, 10.6, 'water', 12)
    for du in (-.2, .2): beam((u + du, v, 0), (u + du, v, 30), 2.4)
    beam((u - .2, v, 24), (u + .2, v, 24), 2.0, 'iron'); beam((u, v, 24), (u, v, 15), .8, 'sack')
    gable(u - .22, v - .17, u + .22, v + .17, 29, 40, 'u', roof, 'wood', .05, False)


def tree(u, v, h=34, mat='leaf', r=.24):
    cyl(u, v, .045, 0, h * .55, 'bark', 8)
    for du, dv, z, k, m in ((0, 0, .62, 1, mat), (.13, .04, .52, .68, 'leaf2'), (-.11, -.05, .56, .7, mat), (0, .03, .86, .72, 'leaf2')):
        blob(u + du, v + dv, h * z, r * k, m, .9)


def pine(u, v, h=46):
    cyl(u, v, .04, 0, 10, 'bark', 8)
    for k in range(4): cone(u, v, .24 - k * .045, 8 + k * h * .18, 8 + k * h * .18 + h * .34, 'pine', 10, k)


def haystack(u, v, r=.22, h=22):
    cyl(u, v, r, 0, h * .45, 'hay', 12); cone(u, v, r + .02, h * .45, h, 'hay', 12); beam((u, v, h - 3), (u, v, h + 5), 1.6)


def field(u0, v0, u1, v1, mat='crop', rows=6, h=7):
    box(u0, v0, u1, v1, 0, 2, 'soil')
    for i in range(rows):
        v = v0 + (v1 - v0) * (i + .5) / rows
        k = u0 + .06
        while k < u1 - .06:
            cone(k, v, .045, 2, 2 + h, mat, 5, k * 7); k += .11


def cart(u, v, load='hay'):
    box(u - .26, v - .14, u + .26, v + .14, 8, 13, 'plank')
    for s in (-.14, .16): wheel('v', v + s, u - .13, 7, 7, 8, 2.0); wheel('v', v + s, u + .15, 7, 7, 8, 2.0)
    beam((u + .26, v, 9), (u + .5, v, 4), 2.0)
    if load == 'hay':
        cone(u - .08, v, .17, 13, 25, 'hay', 10); cone(u + .1, v, .15, 13, 22, 'hay', 10)
    elif load == 'barrel':
        for du in (-.14, .02, .18): barrel(u + du, v, 13)
    else:
        for du in (-.13, .1): sack(u + du, v, 13)


def boat(u, v, length=.9, mat='wood', mast=True, cloth='snowcloth'):
    h = length / 2
    pts = [(u - h, v - .1), (u + h * .55, v - .15), (u + h, v), (u + h * .55, v + .15), (u - h, v + .1)]
    prism([(a, b, 2) for a, b in pts], [(a, b, 11) for a, b in pts], mat)
    prism([((a - u) * .88 + u, (b - v) * .7 + v, 11) for a, b in pts], [((a - u) * .88 + u, (b - v) * .7 + v, 11.5) for a, b in pts], 'dark')
    if mast:
        beam((u, v, 8), (u, v, 48), 2.6)
        beam((u, v - .22, 42), (u, v + .22, 42), 1.8)
        prism([(u, v - .2, 20), (u + .02, v - .2, 20), (u + .02, v + .2, 20), (u, v + .2, 20)],
              [(u, v - .2, 41), (u + .02, v - .2, 41), (u + .02, v + .2, 41), (u, v + .2, 41)], cloth)


def pier(u0, v0, u1, v1):
    box(u0, v0, u1, v1, 6, 9, 'plank')
    nu, nv = max(2, int((u1 - u0) * 3)), max(2, int((v1 - v0) * 3))
    for i in range(nu + 1):
        for v in (v0 + .04, v1 - .04): cyl(u0 + (u1 - u0) * i / nu, v, .04, 0, 12, 'bark', 7)


def column(u, v, h=40, mat='marble', broken=False):
    box(u - .09, v - .09, u + .09, v + .09, 0, 4, mat); cyl(u, v, .065, 4, h, mat, 10)
    if not broken: box(u - .095, v - .095, u + .095, v + .095, h, h + 4, mat)
    else: cone(u + .02, v, .065, h, h + 6, mat, 5)


def grave(u, v, kind=0):
    box(u - .1, v - .06, u + .1, v + .2, 0, 2, 'soil')
    if kind == 0: box(u - .07, v - .09, u + .07, v - .05, 0, 13, 'stone2'); cyl(u, v - .07, .055, 11, 15, 'stone2', 10)
    elif kind == 1: cross(u, v - .07, 0, 17, 'wood')
    else: cross(u, v - .07, 0, 16, 'marble')


def campfire(u, v):
    for i in range(7):
        a = i * .9; cyl(u + .13 * math.cos(a), v + .13 * math.sin(a), .035, 0, 3, 'stone2', 6)
    for a in (0, 1.05, 2.1): beam((u - .12 * math.cos(a), v - .12 * math.sin(a), 2), (u + .12 * math.cos(a), v + .12 * math.sin(a), 5), 2.4)
    cone(u, v, .07, 3, 17, 'fire', 7); cone(u + .04, v + .02, .045, 3, 12, 'yellow', 6)


def tent2(u, v, cloth='snowcloth', r=.28):
    gable(u - r, v - r * .8, u + r, v + r * .8, 2, 26, 'u', cloth, cloth, .02, False)
    box(u + r, v - .06, u + r + .02, v + .06, 0, 12, 'dark')


def pavilion(u, v, r, cloth='red', h=16):
    for i in range(10):
        a0, a1 = 2 * math.pi * i / 10, 2 * math.pi * (i + 1) / 10
        p = lambda a, z, k=1.: (u + r * k * math.cos(a), v + r * k * math.sin(a), z)
        prism([p(a0, 0), p(a1, 0), (u, v, 0)], [p(a0, h), p(a1, h), (u, v, h)], cloth if i % 2 else 'snowcloth')
        B.mesh([p(a0, h, 1.12), p(a1, h, 1.12), (u, v, h + 22)], [[0, 1, 2]], 'snowcloth' if i % 2 else cloth)
    beam((u, v, h + 20), (u, v, h + 32), 1.8, 'iron'); box(u, v, u + .16, v + .012, h + 26, h + 31, cloth)


def square_tower(u0, v0, u1, v1, h, top='merlon', mat='stone'):
    box(u0 - .05, v0 - .05, u1 + .05, v1 + .05, 0, 6, 'stone2'); box(u0, v0, u1, v1, 6, h, mat)
    for z in (h * .35, h * .68): box(u0 - .02, v0 - .02, u1 + .02, v1 + .02, z, z + 2.4, 'pave3')
    window('v', v1, (u0 + u1) / 2, h * .48, .09, 11, 'stone2'); window('u', u1, (v0 + v1) / 2, h * .74, .09, 10, 'stone2')
    arch('v', v1, (u0 + u1) / 2, 0, min(.22, (u1 - u0) * .45), 20, fill='timber')
    if top == 'merlon': merlons_box(u0, v0, u1, v1, h, mat)
    elif top == 'spire': spire(u0, v0, u1, v1, h, h * .55)
    elif top == 'hip': hip(u0, v0, u1, v1, h, h * .3)
    elif top == 'wood':
        box(u0 - .1, v0 - .1, u1 + .1, v1 + .1, h, h + 16, 'wood'); hip(u0 - .1, v0 - .1, u1 + .1, v1 + .1, h + 16, 18, 'thatch')


def palisade(u0, v0, u1, v1, h=22):
    n = max(2, int(round(math.hypot(u1 - u0, v1 - v0) / .11)))
    for i in range(n + 1):
        u, v = u0 + (u1 - u0) * i / n, v0 + (v1 - v0) * i / n
        cyl(u, v, .055, 0, h + (i % 3), 'wood', 6); cone(u, v, .055, h + (i % 3), h + 7 + (i % 3), 'wood', 6)


def ruinwall(a, b, c, d, seed, h=34, mat='stone'):
    rng = random.Random(seed)
    n = max(2, int(math.hypot(c - a, d - b) / .22))
    for i in range(n):
        u, v = a + (c - a) * (i + .5) / n, b + (d - b) * (i + .5) / n
        top = h * rng.uniform(.25, 1)
        box(u - .12, v - .12, u + .12, v + .12, 0, top, mat)
        if rng.random() < .4: cone(u, v, .06, top, top + 5, 'moss', 6)


def debris(n, m, seed, k=10, mat='stone2'):
    rng = random.Random(seed)
    for _ in range(k):
        u, v, s = rng.uniform(.15, n - .15), rng.uniform(.15, m - .15), rng.uniform(.04, .09)
        box(u - s, v - s * .7, u + s, v + s * .7, 0, rng.uniform(3, 8), mat)


# ================================================================ NHA DAN (1-18)
@item('KN001', 'Thatched Cottage', 2, 2, 50)
def _():
    ground(2, 2); hall(.3, .4, 1.6, 1.4, 22, 44, 'thatch'); chimney(.5, .6, 22, 52); barrel(1.78, 1.5)
    fence(.1, 1.9, 1.0, 1.9)


@item('KN002', 'Slate Cottage', 2, 2, 54)
def _():
    ground(2, 2); hall(.35, .3, 1.45, 1.55, 24, 48, 'slate', axis='v'); chimney(1.25, .45, 24, 58); crate(1.75, 1.6, .1)
    tree(1.75, .35, 30)


@item('KN003', 'Timber Longhouse', 3, 2, 52)
def _():
    ground(3, 2); hall(.25, .4, 2.6, 1.35, 22, 46, 'thatch', 'wood'); chimney(.6, .6, 22, 52)
    for i in range(3): log(.5, 1.6 + i * .09, 1.3, 3 + i * 2)
    barrel(2.75, 1.5); barrel(2.75, 1.72)


@item('KN004', 'Stone Farmhouse', 3, 3, 62)
def _():
    ground(3, 3); hall(.35, .35, 2.2, 1.35, 28, 54, 'slate', 'stone')
    hall(1.4, 1.35, 2.2, 2.4, 20, 38, 'thatch', 'wood', 'v'); chimney(.6, .6, 28, 66); chimney(1.9, .6, 28, 66)
    fence(.15, 1.7, .15, 2.85); fence(.15, 2.85, 1.15, 2.85); haystack(.6, 2.3); barrel(2.6, 2.0)


@item('KN005', 'Fisher Hut', 2, 2, 42)
def _():
    ground(2, 2); hut(.3, .3, 1.35, 1.2); barrel(1.6, .5); barrel(1.65, .75)
    for u in (.35, 1.15): beam((u, 1.65, 0), (u, 1.65, 24), 2.2)
    beam((.35, 1.65, 23), (1.15, 1.65, 23), 1.2, 'sack')
    for i in range(5): beam((.43 + i * .16, 1.65, 23), (.43 + i * .16, 1.65, 13), 1.4, 'iron')
    boat(1.4, 1.75, .6, mast=False)


@item('KN006', 'Round Huts', 2, 2, 46)
def _():
    ground(2, 2); round_hut(.6, .6, .36); round_hut(1.45, 1.2, .28, 13); campfire(.65, 1.5)


@item('KN007', 'Town House', 2, 2, 82)
def _():
    ground(2, 2, 'pave'); house(.4, .4, 1.5, 1.4, 12, 34, 40, 'v')
    house(.34, .34, 1.56, 1.5, 36, 58, 82, 'v', 'slate', 'stone')
    arch('v', 1.4, .95, 0, .28, 22, fill='timber')
    for s in (.65, 1.25): window('v', 1.5, s, 42, .14, 10)
    chimney(.55, .6, 58, 90)


@item('KN008', 'Brick Merchant House', 3, 2, 80)
def _():
    ground(3, 2, 'pave'); hall(.35, .35, 2.5, 1.45, 44, 70, 'slate', 'brick')
    for s in (.75, 1.43, 2.1): window('v', 1.45, s, 28, .16, 11, 'stone')
    for s in (.55, 2.3): chimney(s, .6, 44, 82)
    banner('v', 1.45, 1.43, 20, .18, 14); crate(2.75, 1.55, .11); crate(2.75, 1.25, .1)


@item('KN009', 'Manor Hall', 3, 3, 90)
def _():
    ground(3, 3, 'pave'); hall(.35, .5, 2.45, 1.6, 40, 72, 'slate')
    hall(.35, 1.6, 1.05, 2.4, 32, 54, 'slate', axis='v', door=False); square_tower(2.0, 1.5, 2.55, 2.05, 66, 'spire')
    chimney(.8, .7, 40, 84); chimney(1.8, .7, 40, 84)
    for i in range(3): tree(2.75, .3 + i * .42, 26)


@item('KN010', 'Burnt House', 2, 2, 44)
def _():
    ground(2, 2); ruinwall(.35, .35, 1.6, .35, 4, 30, 'brick'); ruinwall(.35, .35, .35, 1.5, 5, 28, 'brick')
    for u in (.5, .95, 1.4): beam((u, .4, 26), (u + .15, 1.45, 4), 3, 'dark')
    chimney(1.5, 1.2, 0, 44); debris(2, 2, 10, 14, 'dark')


@item('KN011', 'Woodcutter Cabin', 2, 2, 46)
def _():
    ground(2, 2); hut(.35, .3, 1.3, 1.2, 'u', 'timber', 'thatch')
    for i in range(3): log(.2, 1.45 + i * .14, 1.1, 4)
    for i in range(2): log(.2, 1.52 + i * .14, 1.1, 10)
    cyl(1.5, 1.4, .1, 0, 8, 'bark', 9); beam((1.5, 1.4, 8), (1.65, 1.5, 20), 1.8); box(1.47, 1.36, 1.55, 1.43, 8, 12, 'iron')
    pine(1.7, .45, 44)


@item('KN012', 'Hunter Lodge', 2, 2, 50)
def _():
    ground(2, 2); hall(.3, .35, 1.5, 1.25, 22, 46, 'thatch', 'wood', 'u')
    beam((.9, 1.27, 36), (.72, 1.27, 45), 1.6, 'bone'); beam((.9, 1.27, 36), (1.08, 1.27, 45), 1.6, 'bone')
    for u in (.4, 1.2): beam((u, 1.7, 0), (u, 1.7, 22), 2.2)
    beam((.4, 1.7, 21), (1.2, 1.7, 21), 1.6)
    for u in (.55, .8, 1.05): box(u - .06, 1.69, u + .06, 1.72, 8, 20, 'leather' if 'leather' in B.STYLE else 'wood')
    pine(1.75, 1.0, 50)


@item('KN013', 'Poor Hovels', 3, 3, 40)
def _():
    ground(3, 3); hut(.3, .3, 1.2, 1.05, 'u'); hut(1.75, .45, 2.5, 1.55, 'v'); hut(.45, 1.75, 1.45, 2.5, 'u', 'clay')
    campfire(1.55, 1.75); barrel(2.35, 2.1); fence(1.8, 2.75, 2.75, 2.75); sack(2.1, 2.35)


@item('KN014', 'Gatehouse Cottage', 2, 2, 60)
def _():
    ground(2, 2, 'pave'); square_tower(.3, .35, .95, 1.1, 46, 'hip'); hall(.95, .45, 1.7, 1.05, 22, 40, 'slate', door=False)
    fence(.2, 1.75, 1.8, 1.75, 11)


@item('KN015', 'Courtyard House', 3, 3, 58)
def _():
    ground(3, 3, 'pave'); hall(.3, .3, 2.7, .95, 24, 44, 'clay', door=True)
    hall(.3, .95, .95, 2.5, 22, 40, 'clay', axis='v', door=False); hall(2.05, .95, 2.7, 2.5, 22, 40, 'clay', axis='v', door=False)
    well(1.5, 1.7); tree(1.25, 1.35, 22)
    wall_run(.95, 2.4, 1.25, 2.5, 16); wall_run(1.75, 2.4, 2.05, 2.5, 16)


@item('KN016', 'Orchard Cottage', 3, 3, 52)
def _():
    ground(3, 3); hall(.3, .35, 1.6, 1.3, 22, 44, 'thatch')
    for u, v in ((2.2, .6), (2.25, 1.5), (2.2, 2.35), (1.4, 2.3), (.6, 2.25)):
        tree(u, v, 32)
        for k in range(4): cyl(u + .13 * math.cos(k * 1.7), v + .13 * math.sin(k * 1.7), .028, 16 + k * 3, 19 + k * 3, 'red', 6)


@item('KN017', 'Bailiff House', 3, 2, 74)
def _():
    ground(3, 2, 'pave'); hall(.3, .35, 1.9, 1.4, 38, 62, 'slate2')
    turret(2.4, .9, .3, 52, 26, True, False); steps(.8, 1.4, 1.42)
    banner('v', 1.4, .55, 14, .14, 18); banner('v', 1.4, 1.65, 14, .14, 18)


@item('KN018', 'Abandoned Homestead', 3, 3, 40)
def _():
    ground(3, 3); ruinwall(.35, .35, 2.0, .35, 21, 30, 'wood'); ruinwall(.35, .35, .35, 1.6, 22, 30, 'wood')
    gable(.4, .45, 1.3, 1.3, 6, 24, 'v', 'thatch', 'wood', .02, False); well(2.25, 2.0)
    for u, v in ((1.9, 1.0), (.7, 2.2), (2.55, .5), (1.4, 2.55)): cone(u, v, .14, 0, 11, 'leaf2', 7, u)
    fence(.2, 2.8, 1.1, 2.8, 6)


# ================================================================ CHO VA QUAN (19-30)
@item('KN019', 'Market Stalls', 3, 3, 30)
def _():
    ground(3, 3, 'pave'); stall(.75, .7, 'red', 'sack'); stall(2.1, .75, 'blue', 'clay'); stall(.8, 2.0, 'green', 'leaf2')
    stall(2.15, 2.05, 'yellow', 'red'); barrel(1.45, 1.4); crate(1.6, 1.55, .1)


@item('KN020', 'Market Cross Hall', 3, 3, 72)
def _():
    ground(3, 3, 'pave')
    for u in (.55, 1.5, 2.45):
        for v in (.55, 1.5, 2.45):
            if u != 1.5 or v != 1.5: box(u - .08, v - .08, u + .08, v + .08, 0, 30, 'stone')
    box(.45, .45, 2.55, 2.55, 30, 35, 'timber'); hip(.45, .45, 2.55, 2.55, 35, 30, 'slate')
    cross(1.5, 1.5, 64, 12); crate(1.2, 1.6, .12); sack(1.6, 1.4); sack(1.75, 1.55); barrel(1.35, 1.2)


@item('KN021', 'Inn', 3, 3, 72)
def _():
    ground(3, 3, 'pave'); hall(.35, .35, 2.4, 1.4, 40, 66, 'slate'); hall(.35, 1.4, 1.15, 2.35, 24, 44, 'thatch', axis='v', door=False)
    for s in (.85, 1.4, 1.95): window('v', 1.4, s, 29, .13, 9)
    beam((2.4, 1.2, 34), (2.75, 1.2, 34), 2.0, 'iron'); box(2.58, 1.19, 2.74, 1.22, 20, 32, 'yellow')
    chimney(.7, .6, 40, 76); chimney(1.9, .6, 40, 76); barrel(2.5, 1.65); barrel(2.55, 1.88); cart(1.9, 2.4, 'barrel')


@item('KN022', 'Tavern', 2, 2, 58)
def _():
    ground(2, 2); hall(.25, .3, 1.5, 1.2, 28, 52, 'clay')
    for u in (.55, 1.25):
        cyl(u, 1.6, .13, 7, 9, 'plank', 10); beam((u, 1.6, 0), (u, 1.6, 7), 2.4)
        box(u - .25, 1.56, u - .18, 1.66, 0, 5, 'wood')
    barrel(1.7, .6); barrel(1.72, .82); barrel(1.7, .71, 10); chimney(.45, .5, 28, 62)


@item('KN023', 'Bakery', 2, 2, 56)
def _():
    ground(2, 2); hall(.25, .3, 1.25, 1.3, 24, 46, 'clay', axis='v')
    cyl(1.6, .75, .3, 0, 12, 'brick', 12); cone(1.6, .75, .32, 12, 27, 'brick', 12); box(1.52, 1.02, 1.68, 1.07, 2, 11, 'fire')
    chimney(1.6, .65, 20, 48, .07); sack(.5, 1.6); sack(.72, 1.66); sack(.6, 1.55, 8)
    box(1.1, 1.55, 1.7, 1.75, 7, 9, 'plank')
    for u in (1.2, 1.4, 1.6): cyl(u, 1.65, .055, 9, 12, 'yellow', 8)


@item('KN024', 'Brewery', 3, 3, 70)
def _():
    ground(3, 3); hall(.3, .3, 1.9, 1.5, 34, 60, 'slate', 'brick'); chimney(.55, .55, 34, 76, .13)
    for u in (2.25, 2.62):
        cyl(u, .85, .17, 0, 26, 'wood', 12)
        for z in (3, 13, 23): cyl(u, .85, .175, z, z + 2, 'iron', 12)
    for i in range(4): barrel(.55 + i * .25, 2.1)
    for i in range(3): barrel(.68 + i * .25, 2.1, 10)
    cart(2.1, 2.2, 'barrel')


@item('KN025', 'Butcher Shop', 2, 2, 50)
def _():
    ground(2, 2, 'pave'); hall(.3, .3, 1.45, 1.1, 24, 44, 'slate')
    for u in (.35, 1.45): beam((u, 1.55, 0), (u, 1.55, 24), 2.4)
    beam((.35, 1.55, 23), (1.45, 1.55, 23), 2.0)
    for u in (.55, .8, 1.05, 1.28): beam((u, 1.55, 23), (u, 1.55, 17), .8, 'iron'); box(u - .05, 1.52, u + .05, 1.59, 8, 17, 'red')
    box(1.6, 1.2, 1.8, 1.45, 0, 9, 'bark')


@item('KN026', 'Cloth Merchant', 2, 2, 50)
def _():
    ground(2, 2, 'pave'); hall(.3, .25, 1.4, 1.0, 24, 44, 'slate2')
    for i, mat in enumerate(('red', 'blue', 'yellow', 'green')):
        u = .35 + i * .34
        beam((u, 1.6, 0), (u, 1.6, 26), 1.8); box(u + .02, 1.59, u + .27, 1.61, 8 + (i % 2) * 3, 25, mat)
    beam((.35, 1.6, 25), (1.65, 1.6, 25), 1.8); crate(1.75, .6, .12); crate(1.75, .9, .1)


@item('KN027', 'Spice Bazaar', 3, 2, 40)
def _():
    ground(3, 2, 'pave'); pavilion(.7, .9, .45, 'yellow'); pavilion(2.15, .85, .5, 'red')
    for i, mat in enumerate(('red', 'yellow', 'green', 'clay', 'blue')):
        sack(.9 + i * .3, 1.65); cone(.9 + i * .3, 1.65, .07, 7, 12, mat, 8)


@item('KN028', 'Warehouse Depot', 3, 3, 62)
def _():
    ground(3, 3); hall(.3, .3, 2.7, 1.4, 30, 56, 'thatch', 'wood')
    arch('v', 1.4, 1.5, 0, .55, 28, fill='dark')
    for i in range(3):
        for j in range(3 - i): crate(.5 + j * .27 + i * .13, 2.2, .12, i * 10)
    for i in range(3): barrel(2.0 + i * .23, 2.15); sack(2.1 + i * .22, 2.5)


@item('KN029', 'Trade Caravan Camp', 3, 3, 40)
def _():
    ground(3, 3); cart(.8, .6, 'sack'); cart(2.0, .75, 'barrel'); cart(.75, 2.1, 'hay')
    tent2(2.2, 2.05, 'yellow', .36); campfire(1.45, 1.45); crate(1.7, 2.6, .1); sack(1.35, 2.5)


@item('KN030', 'Toll House', 2, 2, 52)
def _():
    ground(2, 2, 'pave'); hall(.25, .3, 1.15, 1.2, 26, 46, 'slate', 'stone')
    post(1.55, .4, 20); post(1.55, 1.7, 20)
    for i in range(8): beam((1.55, .4 + i * .16, 17), (1.55, .56 + i * .16, 17), 3.4, 'red' if i % 2 else 'snowcloth')


# ================================================================ NGHE THU CONG (31-44)
@item('KN031', 'Windmill', 2, 2, 112)
def _():
    ground(2, 2); cyl(1.0, .85, .5, 0, 10, 'stone2', 14); cyl(1.0, .85, .45, 10, 66, 'plaster', 14, .32)
    cone(1.0, .85, .42, 66, 90, 'thatch', 14); box(.92, 1.27, 1.08, 1.33, 0, 20, 'timber')
    sails(1.0, 1.33, 64, 44); sack(1.65, 1.5); sack(1.5, 1.7)


@item('KN032', 'Post Mill', 2, 2, 104)
def _():
    ground(2, 2)
    for du, dv in ((-.35, 0), (.35, 0), (0, -.35), (0, .35)): beam((1.0 + du, .9 + dv, 0), (1.0, .9, 22), 3.4)
    box(.65, .55, 1.35, 1.25, 22, 58, 'wood'); gable(.65, .55, 1.35, 1.25, 58, 76, 'v', 'thatch', 'wood', .05, False)
    sails(1.0, 1.35, 52, 42, .2); beam((1.0, .55, 26), (1.0, .15, 2), 2.6)


@item('KN033', 'Water Mill', 3, 2, 66)
def _():
    ground(3, 2); box(2.15, .15, 2.95, 1.9, 0, 3, 'water'); hall(.25, .35, 1.75, 1.45, 32, 58, 'slate')
    for s in (1.95, 2.1): wheel('u', s, .9, 24, 23, 8, 3.2)
    for i in range(10):
        a = 2 * math.pi * i / 10; v = .9 + 23 / B.L * math.cos(a); z = 24 + 23 * math.sin(a)
        beam((1.92, v, z), (2.13, v, z), 4, 'wood')
    beam((1.75, .9, 24), (2.18, .9, 24), 3.4, 'iron'); sack(.6, 1.75); sack(.85, 1.72)


@item('KN034', 'Smithy', 2, 2, 62)
def _():
    ground(2, 2); box(.25, .25, 1.0, 1.25, 0, 28, 'stone'); gable(.25, .25, 1.0, 1.25, 28, 46, 'v', 'slate', 'stone', .08, False)
    chimney(.45, .45, 30, 66, .14); box(.5, 1.25, .8, 1.3, 2, 14, 'fire')
    for u in (1.15, 1.75):
        for v in (.35, 1.25): beam((u, v, 0), (u, v, 26), 2.6)
    gable(1.1, .3, 1.8, 1.3, 26, 40, 'v', 'thatch', 'wood', .06, False)
    box(1.35, .75, 1.55, .9, 0, 8, 'bark'); box(1.3, .77, 1.62, .88, 8, 12, 'iron'); barrel(1.65, 1.6); wheel('v', 1.55, .5, 9, 9, 6)


@item('KN035', 'Pottery Kiln', 2, 2, 52)
def _():
    ground(2, 2); cyl(.7, .65, .38, 0, 20, 'brick', 14); cone(.7, .65, .4, 20, 36, 'brick', 14); chimney(.7, .65, 28, 52, .07)
    box(.62, 1.0, .78, 1.05, 2, 13, 'fire'); hut(1.2, .35, 1.8, 1.0, 'v', 'clay')
    for i in range(4):
        for j in range(2):
            u, v = .4 + i * .3, 1.4 + j * .3
            cyl(u, v, .075, 0, 7, 'clay', 9, .09); cyl(u, v, .09, 7, 11, 'clay', 9, .045)


@item('KN036', 'Tannery', 3, 2, 44)
def _():
    ground(3, 2); hut(.25, .25, 1.15, 1.05, 'u', 'wood')
    for i, mat in enumerate(('clay', 'soil', 'water')):
        cyl(1.6 + i * .45, .55, .19, 0, 7, 'stone2', 12); cyl(1.6 + i * .45, .55, .15, 7, 7.6, mat, 12)
    for u in (.5, 1.25, 2.0):
        for du in (0, .5): beam((u + du, 1.55, 0), (u + du, 1.55, 24), 2.0)
        beam((u, 1.55, 23), (u + .5, 1.55, 23), 1.6); box(u + .1, 1.54, u + .4, 1.56, 6, 21, 'clay' if u != 1.25 else 'wood')


@item('KN037', 'Weaver House', 2, 2, 52)
def _():
    ground(2, 2); hall(.25, .3, 1.35, 1.15, 24, 46, 'thatch')
    for v, mat in ((1.45, 'blue'), (1.75, 'red')):
        beam((.3, v, 0), (.3, v, 22), 2.0); beam((1.5, v, 0), (1.5, v, 22), 2.0); beam((.3, v, 21), (1.5, v, 21), 1.4)
        for i in range(4): box(.4 + i * .27, v - .01, .6 + i * .27, v + .01, 7 + (i % 2) * 3, 21, mat if i % 2 == 0 else 'snowcloth')


@item('KN038', 'Glassworks', 3, 3, 78)
def _():
    ground(3, 3, 'pave'); hall(.3, .3, 1.5, 1.6, 30, 54, 'slate', 'brick', 'v')
    cyl(2.2, 1.0, .42, 0, 24, 'brick', 14); cone(2.2, 1.0, .46, 24, 52, 'brick', 14); cyl(2.2, 1.0, .09, 44, 74, 'brick', 10)
    box(2.1, 1.4, 2.3, 1.46, 3, 16, 'fire')
    for i in range(5): cyl(.6 + i * .24, 2.2, .06, 0, 8, ('blue', 'green', 'red', 'yellow', 'blue')[i], 9, .04)
    box(.5, 2.35, 1.75, 2.55, 0, 7, 'plank'); crate(2.4, 2.2, .12)


@item('KN039', 'Quarry', 3, 3, 46)
def _():
    ground(3, 3)
    for k, (u, v, s, h) in enumerate(((.65, .6, .42, 30), (1.35, .45, .3, 20), (.5, 1.3, .3, 18), (1.1, 1.0, .25, 12))):
        box(u - s, v - s, u + s, v + s, 0, h, 'stone2'); box(u - s * .6, v - s * .6, u + s * .5, v + s * .5, h, h + 7, 'stone')
    for i in range(6): box(1.7 + (i % 3) * .34, 1.7 + (i // 3) * .34, 1.95 + (i % 3) * .34, 1.95 + (i // 3) * .34, 0, 9, 'stone')
    beam((2.3, .7, 0), (2.3, .7, 46), 3.4); beam((2.3, .7, 46), (1.6, 1.1, 40), 2.6); beam((1.6, 1.1, 40), (1.6, 1.1, 22), 1.0, 'sack')
    box(1.5, 1.0, 1.7, 1.2, 14, 22, 'stone'); cart(.9, 2.35, 'sack')


@item('KN040', 'Mine Entrance', 3, 3, 54)
def _():
    ground(3, 3)
    for k, (u, v, r, h) in enumerate(((1.0, .8, .75, 44), (1.9, .7, .6, 32), (.7, 1.5, .5, 26), (2.4, 1.2, .4, 20))):
        cone(u, v, r, 0, h, 'stone2', 7, k)
    box(1.05, 1.5, 1.85, 1.62, 0, 24, 'dark')
    for u in (1.05, 1.85): beam((u, 1.65, 0), (u, 1.65, 27), 4)
    beam((.98, 1.65, 27), (1.92, 1.65, 27), 4)
    for du in (-.12, .12): beam((1.45 + du, 1.62, 1), (1.45 + du, 2.85, 1), 1.6, 'iron')
    for i in range(7): beam((1.28, 1.75 + i * .17, .6), (1.62, 1.75 + i * .17, .6), 2.0)
    box(1.3, 2.2, 1.6, 2.45, 4, 12, 'iron'); cone(1.45, 2.32, .12, 12, 18, 'gold', 7)


@item('KN041', 'Sawmill', 3, 2, 54)
def _():
    ground(3, 2)
    for u in (.3, 1.6):
        for v in (.3, 1.1): beam((u, v, 0), (u, v, 30), 3.4)
    gable(.25, .25, 1.65, 1.15, 30, 50, 'u', 'thatch', 'wood', .08, False)
    box(.5, .55, 1.4, .9, 8, 11, 'plank'); log(.4, .72, 1.5, 15, 4.4); cyl(.95, .72, .02, 11, 28, 'iron', 6)
    for i in range(4): log(1.85, .35 + i * .16, 2.8, 4)
    for i in range(3): log(1.85, .43 + i * .16, 2.8, 10)
    for k in range(4): box(.4, 1.45, 1.5, 1.75, k * 3, k * 3 + 2, 'plank')


@item('KN042', 'Charcoal Burner', 2, 2, 40)
def _():
    ground(2, 2)
    for u, v, r in ((.6, .6, .34), (1.4, .9, .3)):
        cone(u, v, r, 0, 30, 'soil', 12); cyl(u, v, .04, 24, 34, 'dark', 7); box(u - .04, v + r - .08, u + .04, v + r - .04, 1, 7, 'fire')
    for i in range(3): log(.3, 1.45 + i * .15, 1.0, 4)
    sack(1.5, 1.6); sack(1.72, 1.55)


@item('KN043', 'Stonemason Yard', 3, 3, 56)
def _():
    ground(3, 3); hall(.3, .3, 1.4, 1.2, 22, 42, 'slate', 'stone')
    column(2.0, .6, 44); column(2.45, .9, 28, 'stone', True)
    for i in range(5): box(.4 + i * .4, 2.2, .66 + i * .4, 2.46, 0, 8 + (i % 3) * 3, 'marble' if i % 2 else 'stone')
    box(1.7, 1.5, 2.1, 1.75, 0, 7, 'plank'); cyl(1.9, 1.62, .1, 7, 20, 'marble', 8); cone(1.9, 1.62, .09, 20, 28, 'marble', 8)


@item('KN044', 'Boatwright', 3, 3, 56)
def _():
    ground(3, 3); hall(.3, .3, 1.35, 1.3, 24, 46, 'thatch', 'wood', 'v')
    boat(1.7, 2.0, 1.5, mast=False)
    for i in range(6): beam((1.1 + i * .22, 1.85, 10), (1.1 + i * .22, 1.85, 24 - abs(i - 2.5) * 2), 1.8, 'plank')
    for i in range(3): log(1.7, .45 + i * .16, 2.75, 4)
    barrel(.6, 1.7)


# ================================================================ NONG TRAI (45-54)
@item('KN045', 'Barn', 3, 3, 70)
def _():
    ground(3, 3); box(.35, .35, 2.3, 1.9, 0, 30, 'red'); gable(.35, .35, 2.3, 1.9, 30, 66, 'v', 'thatch', 'red', .1, False)
    arch('v', 1.9, 1.32, 0, .65, 30, 'snowcloth', 'dark'); window('v', 1.92, 1.32, 40, .2, 12, 'snowcloth')
    haystack(2.6, 1.6); haystack(2.5, 2.35, .26, 26); cart(1.0, 2.45, 'hay')


@item('KN046', 'Stable', 3, 2, 50)
def _():
    ground(3, 2); box(.25, .25, 2.75, .9, 0, 26, 'wood'); gable(.25, .25, 2.75, 1.0, 26, 46, 'u', 'thatch', 'wood', .08, False)
    for i in range(4):
        u = .55 + i * .65
        box(u - .17, .88, u + .17, .92, 2, 18, 'dark'); box(u - .17, .92, u + .17, .95, 2, 10, 'plank')
    fence(.2, 1.8, 2.8, 1.8); fence(.2, 1.1, .2, 1.8); haystack(2.5, 1.4, .17, 16); box(.6, 1.35, 1.2, 1.55, 0, 6, 'wood'); box(.64, 1.38, 1.16, 1.52, 6, 6.6, 'water')


@item('KN047', 'Sheep Pen', 3, 3, 30)
def _():
    ground(3, 3)
    for a, b, c, d in ((.2, .2, 2.8, .2), (.2, .2, .2, 2.8), (2.8, .2, 2.8, 2.8), (.2, 2.8, 1.2, 2.8), (1.8, 2.8, 2.8, 2.8)): fence(a, b, c, d, 10)
    rng = random.Random(47)
    for i in range(9):
        u, v = rng.uniform(.55, 2.45), rng.uniform(.55, 2.4)
        blob(u - .02, v, 10, .11, 'snowcloth', .75); box(u + .1, v - .045, u + .18, v + .045, 8, 13, 'dark')
        for du in (-.08, .06): beam((u + du, v, 0), (u + du, v, 6), 2.2, 'dark')


@item('KN048', 'Pig Sty', 2, 2, 30)
def _():
    ground(2, 2); hut(.25, .25, 1.0, .85, 'u'); box(.9, .9, 1.7, 1.7, 0, 1.8, 'soil')
    for a, b, c, d in ((.2, 1.8, 1.8, 1.8), (1.8, .3, 1.8, 1.8), (.2, .95, .2, 1.8)): fence(a, b, c, d, 9)
    for u, v in ((1.1, 1.2), (1.45, 1.5), (.7, 1.45)):
        box(u - .11, v - .07, u + .08, v + .07, 3, 9, 'clay'); box(u + .08, v - .045, u + .15, v + .045, 5, 9, 'clay')


@item('KN049', 'Chicken Yard', 2, 2, 36)
def _():
    ground(2, 2)
    for u in (.35, 1.0):
        for v in (.35, .85): beam((u, v, 0), (u, v, 9), 2.2)
    hut_z = box(.3, .3, 1.05, .9, 9, 22, 'wood'); gable(.3, .3, 1.05, .9, 22, 34, 'u', 'thatch', 'wood', .05, False)
    beam((.68, .9, 10), (.68, 1.25, 1), 3.0, 'plank')
    rng = random.Random(49)
    for i in range(7):
        u, v = rng.uniform(.4, 1.7), rng.uniform(1.15, 1.75)
        cyl(u, v, .045, 2, 6, 'snowcloth' if i % 2 else 'clay', 7); cone(u + .04, v, .022, 5, 9, 'red', 5)
    fence(1.85, .2, 1.85, 1.85, 8)


@item('KN050', 'Wheat Farm', 3, 3, 40)
def _():
    ground(3, 3); field(.15, .15, 2.85, 1.7, 'hay', 7, 9); hut(.35, 1.95, 1.25, 2.7, 'u')
    haystack(1.75, 2.3); haystack(2.4, 2.4, .2, 20)
    beam((1.5, .9, 0), (1.5, .9, 24), 2.0); beam((1.34, .9, 18), (1.66, .9, 18), 1.6); box(1.44, .87, 1.56, .93, 9, 19, 'red'); cyl(1.5, .9, .055, 22, 28, 'sack', 8)


@item('KN051', 'Vineyard', 3, 3, 36)
def _():
    ground(3, 3)
    for j in range(5):
        v = .35 + j * .42
        for i in range(8):
            u = .3 + i * .28
            beam((u, v, 0), (u, v, 13), 1.6); cone(u, v, .09, 6, 16, 'leaf', 7, i); cyl(u + .05, v + .05, .03, 6, 9, 'blue', 6)
        beam((.3, v, 11), (2.26, v, 11), .8)
    barrel(2.65, 2.4); barrel(2.65, 2.15); hut(2.45, .3, 2.85, 1.0, 'v')


@item('KN052', 'Dovecote', 1, 1, 66)
def _():
    ground(1, 1); cyl(.5, .5, .3, 0, 38, 'stone', 12); cyl(.5, .5, .34, 38, 41, 'pave3', 12)
    cone(.5, .5, .38, 41, 62, 'clay', 12); cyl(.5, .5, .08, 58, 66, 'wood', 8); cone(.5, .5, .11, 66, 72, 'clay', 8)
    for i in range(3):
        for z in (17, 28):
            a = .4 + i * .55; box(.5 + .29 * math.cos(a) - .03, .5 + .29 * math.sin(a) - .03, .5 + .29 * math.cos(a) + .03, .5 + .29 * math.sin(a) + .03, z, z + 5, 'dark')


@item('KN053', 'Granary', 2, 2, 62)
def _():
    ground(2, 2)
    for u in (.4, 1.0, 1.6):
        for v in (.45, 1.45): cyl(u, v, .09, 0, 9, 'stone2', 8); cyl(u, v, .14, 9, 12, 'stone', 8)
    box(.3, .35, 1.7, 1.55, 12, 36, 'wood'); gable(.3, .35, 1.7, 1.55, 36, 60, 'u', 'thatch', 'wood', .1, False)
    box(.85, 1.55, 1.15, 1.58, 14, 30, 'dark'); beam((1.0, 1.55, 13), (1.0, 1.95, 1), 5, 'plank'); sack(1.7, 1.8)


@item('KN054', 'Beekeeper', 2, 2, 40)
def _():
    ground(2, 2); hut(.25, .25, 1.05, 1.0, 'v', 'wood')
    for i in range(3):
        for j in range(2):
            u, v = 1.35 + j * .35, .45 + i * .42
            box(u - .1, v - .1, u + .1, v + .1, 0, 4, 'plank'); cyl(u, v, .11, 4, 11, 'hay', 10); cone(u, v, .11, 11, 20, 'hay', 10)
    for k in range(6): cone(.35 + k * .18, 1.6, .06, 0, 8, ('red', 'yellow', 'blue')[k % 3], 6)


# ================================================================ TON GIAO VA HOC THUAT (55-68)
@item('KN055', 'Village Chapel', 2, 2, 88)
def _():
    ground(2, 2); hall(.35, .35, 1.2, 1.7, 30, 52, 'slate', 'stone', 'v')
    square_tower(1.2, .9, 1.65, 1.35, 60, 'spire'); cross(1.42, 1.12, 92, 10)


@item('KN056', 'Parish Church', 3, 3, 120)
def _():
    ground(3, 3, 'pave'); hall(.9, .4, 2.6, 1.6, 40, 70, 'slate', 'stone')
    square_tower(.3, .65, .95, 1.35, 82, 'spire'); cross(.62, 1.0, 128, 11)
    for s in (1.25, 1.75, 2.25): arch('v', 1.6, s, 14, .16, 20, fill='glass'); wall_run(s - .3, 1.6, s - .22, 1.75, 26)
    for i, (u, v) in enumerate(((.5, 2.2), (.95, 2.25), (1.4, 2.2), (.7, 2.6), (1.2, 2.65))): grave(u, v, i % 3)
    tree(2.4, 2.3, 42)


@item('KN057', 'Monastery', 4, 4, 112)
def _():
    ground(4, 4, 'pave'); hall(.35, .35, 3.6, 1.15, 38, 66, 'clay', 'stone')
    hall(.35, 1.15, 1.15, 3.4, 30, 52, 'clay', 'stone', 'v', door=False); square_tower(2.9, 1.15, 3.6, 1.85, 78, 'hip'); cross(3.25, 1.5, 100, 12)
    for i in range(6):
        u = 1.45 + i * .38
        box(u - .04, 1.5, u + .04, 1.58, 0, 22, 'marble'); box(1.45 + i * .38 - .04, 3.1, u + .04, 3.18, 0, 14, 'marble')
    box(1.35, 1.2, 3.45, 1.62, 22, 27, 'clay'); well(2.35, 2.35)
    field(1.4, 2.75, 2.5, 3.05, 'leaf', 2, 6); tree(3.3, 2.5, 36); wall_run(1.15, 3.35, 2.1, 3.45, 14); wall_run(2.7, 3.35, 3.65, 3.45, 14)


@item('KN058', 'Shrine', 1, 1, 44)
def _():
    ground(1, 1, 'pave'); box(.3, .3, .7, .55, 0, 26, 'stone'); gable(.26, .26, .74, .6, 26, 38, 'v', 'slate', 'stone', .04, False)
    arch('v', .55, .5, 5, .18, 18, fill='dark'); cyl(.5, .57, .03, 8, 16, 'gold', 6); cross(.5, .43, 38, 10)
    for u in (.25, .75): cyl(u, .75, .025, 0, 7, 'snowcloth', 6); cone(u, .75, .02, 7, 11, 'fire', 5)


@item('KN059', 'Wayside Cross', 1, 1, 52)
def _():
    ground(1, 1); box(.3, .3, .7, .7, 0, 4, 'stone2'); box(.37, .37, .63, .63, 4, 8, 'stone')
    beam((.5, .5, 8), (.5, .5, 46), 5, 'marble'); beam((.32, .5, 37), (.68, .5, 37), 4.4, 'marble')
    for a in range(5): cone(.3 + a * .1, .78, .035, 0, 7, ('red', 'yellow')[a % 2], 6)


@item('KN060', 'Bell Tower', 1, 1, 100)
def _():
    ground(1, 1, 'pave'); square_tower(.25, .25, .75, .75, 58, None)
    for u, v in ((.28, .28), (.72, .28), (.72, .72), (.28, .72)): box(u - .06, v - .06, u + .06, v + .06, 58, 76, 'stone')
    cyl(.5, .5, .13, 62, 72, 'gold', 10, .07); hip(.25, .25, .75, .75, 76, 22, 'slate'); cross(.5, .5, 97, 9)


@item('KN061', 'Graveyard', 3, 3, 40)
def _():
    ground(3, 3)
    for i in range(4):
        for j in range(3): grave(.55 + i * .55, .55 + j * .65, (i + j * 2) % 3)
    for a, b, c, d in ((.15, .15, 2.85, .15), (.15, .15, .15, 2.85), (2.85, .15, 2.85, 2.85), (.15, 2.85, 1.15, 2.85), (1.85, 2.85, 2.85, 2.85)):
        fence(a, b, c, d, 11)
    post(1.15, 2.85, 18); post(1.85, 2.85, 18); tree(2.45, 2.45, 38, 'pine')


@item('KN062', 'Mausoleum', 2, 2, 66)
def _():
    ground(2, 2, 'pave'); box(.4, .4, 1.6, 1.4, 0, 5, 'marble'); box(.5, .5, 1.5, 1.25, 5, 34, 'stone')
    for u in (.55, .85, 1.15, 1.45): column(u, 1.35, 30)
    box(.42, .42, 1.58, 1.45, 34, 39, 'marble'); gable(.42, .42, 1.58, 1.45, 39, 56, 'v', 'slate', 'marble', .03, False)
    arch('v', 1.25, 1.0, 5, .26, 22); cross(1.0, 1.4, 56, 10); steps(.7, 1.3, 1.45)


@item('KN063', 'Scriptorium Library', 3, 3, 96)
def _():
    ground(3, 3, 'pave'); hall(.35, .6, 2.15, 1.9, 44, 72, 'slate2', 'stone')
    for s in (.65, 1.05, 1.5, 1.9): arch('v', 1.9, s, 16, .14, 20, fill='glass')
    cyl(2.4, .8, .36, 0, 62, 'stone', 14); cyl(2.4, .8, .4, 62, 66, 'pave3', 14)
    for k in range(4): cone(2.4, .8, .38 * (1 - k * .18), 66 + k * 6, 76 + k * 6, 'blue', 14)
    cyl(2.4, .8, .03, 88, 98, 'gold', 6); steps(.95, 1.55, 1.9)


@item('KN064', 'Observatory', 2, 2, 94)
def _():
    ground(2, 2, 'pave'); cyl(1.0, .9, .6, 0, 8, 'stone2', 14); cyl(1.0, .9, .45, 8, 58, 'sand', 14); cyl(1.0, .9, .54, 58, 62, 'pave3', 14)
    for i in range(10):
        a = i * .628; beam((1.0 + .5 * math.cos(a), .9 + .5 * math.sin(a), 62), (1.0 + .5 * math.cos(a), .9 + .5 * math.sin(a), 70), 1.8, 'iron')
    for k, (r, z) in enumerate(((.34, 62), (.28, 70), (.18, 77))): cyl(1.0, .9, r, z, z + 8, 'blue', 14, r * .7)
    beam((1.0, .9, 76), (1.5, 1.3, 96), 5, 'gold'); box(.9, 1.33, 1.1, 1.38, 0, 22, 'timber')


@item('KN065', 'Hermit Cell', 2, 2, 40)
def _():
    ground(2, 2)
    for k, (u, v, r, h) in enumerate(((.7, .6, .5, 32), (1.25, .55, .38, 24), (.45, 1.05, .3, 18))): cone(u, v, r, 0, h, 'stone2', 7, k)
    box(.75, 1.0, 1.05, 1.07, 0, 17, 'dark'); beam((.72, 1.1, 0), (.72, 1.1, 20), 3); beam((1.08, 1.1, 0), (1.08, 1.1, 20), 3); beam((.7, 1.1, 20), (1.1, 1.1, 20), 3)
    field(1.25, 1.25, 1.85, 1.75, 'leaf2', 3, 5); cross(.45, 1.6, 0, 22, 'wood'); pine(1.7, .45, 40)


@item('KN066', 'Standing Stones', 3, 3, 40)
def _():
    ground(3, 3)
    for i in range(9):
        a = i * 2 * math.pi / 9; u, v = 1.5 + 1.05 * math.cos(a), 1.5 + 1.05 * math.sin(a)
        h = 26 + (i * 7) % 13
        prism([(u - .13, v - .08, 0), (u + .13, v - .08, 0), (u + .11, v + .08, 0), (u - .11, v + .08, 0)],
              [(u - .08, v - .05, h), (u + .07, v - .05, h + 4), (u + .06, v + .05, h + 2), (u - .07, v + .05, h - 3)], 'stone2')
    box(1.25, 1.35, 1.75, 1.65, 4, 10, 'stone'); box(1.28, 1.4, 1.4, 1.6, 0, 4, 'stone2'); box(1.6, 1.4, 1.72, 1.6, 0, 4, 'stone2')


@item('KN067', 'Sacred Oak', 3, 3, 96)
def _():
    ground(3, 3); cyl(1.5, 1.5, .22, 0, 34, 'bark', 10, .13)
    for a in range(5):
        x = a * 1.26; tu, tv = 1.5 + .7 * math.cos(x), 1.5 + .7 * math.sin(x)
        beam((1.5, 1.5, 28), (tu, tv, 52), 5, 'bark'); blob(tu, tv, 56, .46, 'leaf', .75)
    blob(1.5, 1.5, 70, .66, 'leaf2', .8); blob(1.7, 1.4, 84, .36, 'leaf', .8)
    for i in range(7):
        a = i * .9; cyl(1.5 + .55 * math.cos(a), 1.5 + .55 * math.sin(a), .07, 0, 7, 'stone', 7)


@item('KN068', 'Ancient Temple Ruin', 3, 3, 62)
def _():
    ground(3, 3); box(.3, .3, 2.7, 2.7, 0, 5, 'marble'); box(.45, .45, 2.55, 2.55, 5, 9, 'marble')
    for i, u in enumerate((.65, 1.2, 1.8, 2.35)):
        column(u, .65, 50, broken=(i == 3)); column(u, 2.35, (50, 30, 18, 38)[i], broken=i > 0)
    column(.65, 1.5, 50); box(.5, .55, 1.95, .75, 54, 60, 'marble'); cyl(1.7, 1.6, .09, 9, 17, 'marble', 10)
    debris(3, 3, 68, 9, 'marble')


# ================================================================ QUAN SU (69-84)
@item('KN069', 'Watch Tower', 1, 1, 92)
def _():
    ground(1, 1)
    for u in (.2, .8):
        for v in (.2, .8): beam((u, v, 0), (.5 + (u - .5) * .65, .5 + (v - .5) * .65, 52), 3.4)
    for z in (18, 36): beam((.25, .76, z), (.75, .74, z + 12), 1.6); beam((.76, .75, z), (.74, .25, z + 12), 1.6)
    box(.22, .22, .78, .78, 52, 56, 'plank'); fence_z = box(.22, .74, .78, .78, 56, 66, 'wood'); box(.74, .22, .78, .78, 56, 66, 'wood')
    for u, v in ((.25, .25), (.75, .25), (.75, .75), (.25, .75)): beam((u, v, 56), (u, v, 76), 2.4)
    hip(.22, .22, .78, .78, 76, 16, 'thatch'); flag(.5, .5, 90, 12)


@item('KN070', 'Stone Keep', 3, 3, 108)
def _():
    ground(3, 3, 'pave'); square_tower(.6, .6, 2.4, 2.4, 70, 'merlon')
    for u, v in ((.6, .6), (2.4, .6), (.6, 2.4), (2.4, 2.4)): cyl(u, v, .22, 0, 84, 'stone', 12); merlons_ring(u, v, .27, 84, 8)
    for s in (1.0, 2.0): window('v', 2.4, s, 40, .12, 13, 'stone2'); window('u', 2.4, s, 40, .12, 13, 'stone2')
    flag(1.5, 1.5, 72, 30)


@item('KN071', 'Wooden Fort', 4, 4, 70)
def _():
    ground(4, 4); palisade(.3, .3, 3.7, .3); palisade(.3, .3, .3, 3.7); palisade(3.7, .3, 3.7, 3.7)
    palisade(.3, 3.7, 1.55, 3.7); palisade(2.45, 3.7, 3.7, 3.7)
    hall(.8, .7, 2.4, 1.7, 26, 50, 'thatch', 'wood'); square_tower(2.75, .6, 3.3, 1.15, 42, 'wood', 'wood')
    tent2(1.0, 2.5, 'snowcloth'); tent2(2.9, 2.5, 'snowcloth'); campfire(1.9, 2.6)
    for u in (1.55, 2.45): beam((u, 3.7, 0), (u, 3.7, 40), 5)
    beam((1.5, 3.7, 40), (2.5, 3.7, 40), 4); flag(2.0, 3.7, 40, 18)


@item('KN072', 'Army Camp', 3, 3, 40)
def _():
    ground(3, 3); tent2(.7, .6); tent2(1.6, .6); tent2(2.4, .75, 'yellow'); tent2(.65, 1.55)
    pavilion(2.1, 2.0, .48, 'red'); campfire(1.35, 1.55); barrel(.6, 2.4); crate(.9, 2.5, .11)
    for u in (1.15, 1.35, 1.55): beam((u, 2.55, 0), (u + .05, 2.55, 30), 1.4); cone(u + .05, 2.55, .025, 29, 35, 'iron', 5)


@item('KN073', 'Training Ground', 3, 3, 44)
def _():
    ground(3, 3)
    for u in (.6, 1.3, 2.0):
        beam((u, .8, 0), (u, .8, 22), 3); beam((u - .18, .8, 17), (u + .18, .8, 17), 2.4); cyl(u, .8, .09, 9, 19, 'sack', 9); cyl(u, .8, .06, 22, 28, 'sack', 8)
    for u in (.7, 1.5, 2.3):
        beam((u, 2.1, 0), (u, 2.15, 14), 2.6)
        for r, mat, d in ((.17, 'snowcloth', 0), (.11, 'red', .012), (.05, 'yellow', .024)):
            pts = [(u + r * math.cos(i * math.pi / 7), 18 + r * B.L * math.sin(i * math.pi / 7)) for i in range(14)]
            prism([(a, 2.15 + d, b) for a, b in pts], [(a, 2.18 + d, b) for a, b in pts], mat)
    fence(.2, 2.8, 2.8, 2.8, 8); fence(2.8, .2, 2.8, 2.8, 8)


@item('KN074', 'Armoury', 2, 2, 60)
def _():
    ground(2, 2, 'pave'); hall(.3, .3, 1.7, 1.15, 30, 52, 'slate', 'stone')
    for i in range(6):
        u = .4 + i * .22
        beam((u, 1.5, 0), (u, 1.46, 30), 1.4); cone(u, 1.46, .028, 29, 37, 'iron', 5)
    beam((.35, 1.5, 12), (1.55, 1.5, 12), 2.4)
    for u in (.75, 1.25): cyl(u, 1.18, .11, 16, 17.5, 'red', 10)
    barrel(1.75, 1.5)


@item('KN075', 'Barbican Gate', 3, 2, 88)
def _():
    ground(3, 2, 'pave'); turret(.55, .9, .38, 62, 26, True, False); turret(2.45, .9, .38, 62, 26, True, False)
    box(.9, .65, 2.1, 1.15, 34, 56, 'stone'); merlons_box(.9, .65, 2.1, 1.15, 56)
    for i in range(8): beam((1.0 + i * .14, 1.12, 2), (1.0 + i * .14, 1.12, 34), 1.2, 'iron')
    for z in (10, 22): beam((.95, 1.12, z), (2.05, 1.12, z), 1.4, 'iron')
    banner('v', 1.15, 1.5, 36, .2, 18)


@item('KN076', 'Siege Workshop Ruin', 3, 3, 56)
def _():
    ground(3, 3); ruinwall(.35, .35, 2.4, .35, 76, 36); ruinwall(.35, .35, .35, 2.2, 77, 36)
    wheel('v', 1.6, 1.2, 14, 14, 8, 3); wheel('v', 2.1, 1.2, 14, 14, 8, 3); box(.9, 1.6, 2.0, 2.1, 10, 16, 'timber')
    beam((1.4, 1.85, 14), (2.5, 2.3, 44), 5); beam((1.2, 1.65, 14), (1.45, 1.85, 38), 3.4); beam((1.65, 2.05, 14), (1.45, 1.85, 38), 3.4)
    for i in range(4): cyl(2.4 + (i % 2) * .2, 1.0 + (i // 2) * .2, .09, 0, 9, 'stone2', 8)


@item('KN077', 'Beacon Tower', 1, 1, 90)
def _():
    ground(1, 1); cyl(.5, .5, .34, 0, 8, 'stone2', 12); cyl(.5, .5, .27, 8, 56, 'stone', 12, .22); merlons_ring(.5, .5, .33, 56, 8)
    for a in range(3): beam((.5 + .17 * math.cos(a * 2.1), .5 + .17 * math.sin(a * 2.1), 60), (.5, .5, 72), 2.4, 'iron')
    cone(.5, .5, .17, 68, 92, 'fire', 8); cone(.53, .52, .1, 68, 82, 'yellow', 7); box(.44, .75, .56, .8, 0, 16, 'dark')


@item('KN078', 'Ruined Castle', 4, 4, 86)
def _():
    ground(4, 4); ruinwall(.4, .4, 3.6, .4, 78, 46); ruinwall(.4, .4, .4, 3.4, 79, 46); ruinwall(3.6, 1.4, 3.6, 3.6, 80, 34)
    cyl(.55, .55, .36, 0, 74, 'stone', 14); ruinwall(.35, .4, .75, .4, 81, 84)
    cyl(3.45, .55, .32, 0, 40, 'stone', 14); cyl(.55, 3.35, .32, 0, 28, 'stone', 14)
    debris(4, 4, 82, 26); tree(2.5, 2.3, 30, 'leaf2')
    for u, v in ((1.4, 1.6), (3.0, 3.1), (1.2, 3.2)): cone(u, v, .18, 0, 9, 'moss', 7)


@item('KN079', 'Border Fort', 3, 3, 78)
def _():
    ground(3, 3, 'pave'); wall_run(.4, .4, 2.6, .62, 34); merlons_box(.4, .4, 2.6, .62, 34)
    wall_run(.4, .62, .62, 2.6, 34); merlons_box(.4, .62, .62, 2.6, 34)
    square_tower(.3, .3, .85, .85, 56); hall(.9, .9, 2.3, 1.6, 24, 44, 'slate', 'stone')
    square_tower(2.2, 2.1, 2.7, 2.6, 46); flag(.57, .57, 60, 22)


@item('KN080', 'Catapult Emplacement', 2, 2, 50)
def _():
    ground(2, 2); palisade(.25, .25, 1.75, .25, 14); palisade(.25, .25, .25, 1.75, 14)
    box(.7, .8, 1.5, .9, 4, 8, 'timber'); box(.7, 1.3, 1.5, 1.4, 4, 8, 'timber')
    for u in (.8, 1.4): wheel('v', .75, u, 7, 7, 6); wheel('v', 1.45, u, 7, 7, 6)
    for v in (.85, 1.35): beam((1.15, v, 6), (1.15, 1.1, 28), 3.4)
    beam((1.45, 1.1, 10), (.6, 1.1, 46), 4.4); cyl(.58, 1.1, .11, 44, 50, 'wood', 9); cyl(.58, 1.1, .07, 50, 56, 'stone2', 8)
    for i in range(3): cyl(1.6 + (i % 2) * .16, 1.55 + i * .06, .07, 0, 7, 'stone2', 8)


@item('KN081', 'Royal Pavilion', 3, 3, 62)
def _():
    ground(3, 3); pavilion(1.5, 1.3, .85, 'blue', 24); pavilion(.6, 2.35, .35, 'red'); pavilion(2.45, 2.3, .35, 'red')
    for u, v in ((.4, .5), (2.6, .5), (1.2, 2.6), (1.85, 2.6)): flag(u, v, 0, 40)


@item('KN082', 'Prison Tower', 2, 2, 84)
def _():
    ground(2, 2, 'pave'); square_tower(.5, .5, 1.5, 1.5, 68, 'merlon', 'stone2')
    for z in (26, 48):
        for s in (.75, 1.25):
            for face, plane in (('v', 1.5), ('u', 1.5)):
                panel(face, plane, s - .07, s + .07, z, z + 10, 'dark', .04)
    beam((1.75, 1.75, 0), (1.75, 1.75, 30), 3); box(1.68, 1.68, 1.82, 1.82, 30, 46, 'iron')


@item('KN083', 'Gallows Square', 2, 2, 56)
def _():
    ground(2, 2, 'pave'); box(.45, .55, 1.55, 1.35, 10, 13, 'plank')
    for u in (.5, 1.5):
        for v in (.6, 1.3): beam((u, v, 0), (u, v, 11), 3)
    beam((.6, .75, 13), (.6, .75, 52), 4); beam((.6, .75, 51), (1.35, .75, 51), 3.4); beam((.6, .75, 38), (.9, .75, 51), 2.4)
    beam((1.25, .75, 51), (1.25, .75, 36), 1.0, 'sack'); steps(.85, 1.15, 1.35)
    for u in (.45, .95): box(u, 1.65, u + .3, 1.72, 8, 12, 'plank'); beam((u + .02, 1.68, 0), (u + .02, 1.68, 9), 3); beam((u + .28, 1.68, 0), (u + .28, 1.68, 9), 3)


@item('KN084', 'Crusader Chapel Fort', 3, 3, 96)
def _():
    ground(3, 3, 'pave'); hall(.4, .6, 2.0, 1.7, 36, 60, 'clay', 'sand'); square_tower(2.0, .6, 2.65, 1.25, 72, 'merlon', 'sand')
    cross(2.32, .92, 82, 16); wall_run(.25, 2.45, 2.75, 2.65, 20); merlons_box(.25, 2.45, 2.75, 2.65, 20, 'sand')
    for s in (.75, 1.65): arch('v', 1.7, s, 16, .14, 18, fill='glass')


# ================================================================ BEN CANG (85-91)
@item('KN085', 'Fishing Pier', 3, 2, 52)
def _():
    box(0, 0, 3, 2, 0, 2, 'water'); pier(.15, .75, 2.85, 1.15); pier(1.1, .15, 1.5, .75); boat(2.15, 1.6, .8); boat(.6, 1.6, .65, mast=False)
    barrel(.35, .95, 9); crate(2.6, .95, .11, 9)


@item('KN086', 'Harbor Crane', 2, 2, 82)
def _():
    ground(2, 2, 'pave'); cyl(.85, .85, .45, 0, 10, 'stone', 12); box(.55, .55, 1.15, 1.15, 10, 44, 'wood')
    hip(.55, .55, 1.15, 1.15, 44, 20, 'slate'); beam((.85, .85, 50), (1.8, 1.4, 74), 5); beam((1.8, 1.4, 74), (1.8, 1.4, 30), 1.0, 'sack')
    box(1.66, 1.26, 1.94, 1.54, 16, 30, 'plank'); wheel('v', 1.17, .85, 24, 14, 8); crate(1.6, .5, .13); barrel(1.5, 1.75)


@item('KN087', 'Lighthouse', 2, 2, 132)
def _():
    ground(2, 2); cyl(1.0, 1.0, .62, 0, 10, 'stone2', 16); cyl(1.0, 1.0, .46, 10, 92, 'marble', 16, .3)
    for z in (32, 62): cyl(1.0, 1.0, .44 - z * .0018, z, z + 12, 'red', 16)
    cyl(1.0, 1.0, .4, 92, 96, 'pave3', 16); cyl(1.0, 1.0, .2, 96, 112, 'glass', 12); cyl(1.0, 1.0, .1, 100, 110, 'yellow', 8)
    cone(1.0, 1.0, .28, 112, 132, 'slate', 12); box(.92, 1.43, 1.08, 1.48, 10, 26, 'timber')


@item('KN088', 'Shipwreck', 3, 3, 52)
def _():
    box(.1, .1, 2.9, 2.9, 0, 1.6, 'sand'); box(1.6, .1, 2.9, 2.9, 1.6, 2.4, 'water')
    pts = [(.5, 1.2), (2.0, 1.0), (2.45, 1.45), (2.0, 1.9), (.5, 1.75)]
    prism([(a, b, 2) for a, b in pts], [(a, b, 16 if a < 1.5 else 9) for a, b in pts], 'timber')
    for i in range(6): beam((.6 + i * .25, 1.18, 8), (.6 + i * .25, 1.18, 30 - i * 2), 2.4, 'wood')
    beam((1.2, 1.45, 10), (.7, 1.5, 50), 3.4); beam((.75, 1.15, 40), (.85, 1.85, 44), 2); box(.76, 1.25, .79, 1.6, 22, 40, 'snowcloth')
    for i in range(3): barrel(.55 + i * .3, 2.35); crate(2.2, 2.4, .11)


@item('KN089', 'Salt Works', 3, 3, 40)
def _():
    ground(3, 3)
    for i in range(2):
        for j in range(2):
            u, v = .3 + i * .85, .3 + j * .85
            box(u, v, u + .75, v + .75, 0, 4, 'stone2'); box(u + .06, v + .06, u + .69, v + .69, 4, 4.6, 'water')
            if (i + j) % 2: cone(u + .38, v + .38, .17, 4, 14, 'snowcloth', 9)
    hut(2.15, .5, 2.8, 1.5, 'v', 'wood')
    for u in (.6, 1.1, 1.6): cone(u, 2.45, .2, 0, 17, 'snowcloth', 10)
    cart(2.3, 2.35, 'sack')


@item('KN090', 'Customs House', 3, 3, 76)
def _():
    ground(3, 3, 'pave'); box(.35, .45, 2.65, 1.7, 0, 22, 'stone')
    for s in (.7, 1.25, 1.8, 2.35): arch('v', 1.7, s, 0, .26, 20)
    house(.35, .45, 2.65, 1.7, 24, 44, 64, 'u', 'slate2', 'stone', 'brick');
    for s in (.75, 1.5, 2.25): window('v', 1.7, s, 29, .17, 11, 'stone')
    flag(1.5, 1.07, 66, 18); crate(.5, 2.3, .13); crate(.82, 2.35, .11); barrel(1.9, 2.25); barrel(2.15, 2.35); sack(2.5, 2.2)


@item('KN091', 'Viking Boathouse', 3, 2, 54)
def _():
    ground(3, 2); box(.25, .35, 2.2, 1.45, 0, 14, 'wood')
    gable(.25, .3, 2.2, 1.5, 14, 48, 'u', 'timber', 'wood', .14, False)
    for u in (.15, 2.3): beam((u, .45, 14), (u, 1.05, 54), 3.4); beam((u, 1.35, 14), (u, .75, 54), 3.4)
    box(2.2, .65, 2.23, 1.15, 0, 24, 'dark'); boat(2.6, .9, .65, mast=False)
    for i in range(4): cyl(.5 + i * .45, 1.52, .13, 6, 7.5, ('red', 'blue', 'yellow', 'green')[i], 10)


# ================================================================ DI TICH VA CONG TRINH LA (92-100)
@item('KN092', 'Stone Bridge Gate', 3, 2, 60)
def _():
    box(0, 0, 3, 2, 0, 2, 'water')
    for u in (.35, 1.5, 2.65): box(u - .18, .55, u + .18, 1.45, 0, 20, 'stone')
    box(0, .55, 3, 1.45, 20, 27, 'stone'); box(0, .55, 3, .66, 27, 35, 'stone2'); box(0, 1.34, 3, 1.45, 27, 35, 'stone2')
    for u in (.2, 2.8): post(u, .6, 46); post(u, 1.4, 46)


@item('KN093', 'Aqueduct Section', 3, 1, 70)
def _():
    for u in (.2, 1.1, 1.9, 2.8): box(u - .16, .25, u + .16, .75, 0, 44, 'sand')
    for a, b in ((.36, .94), (1.26, 1.74), (2.06, 2.64)):
        for i in range(7):
            t0, t1 = i / 7, (i + 1) / 7
            z = lambda t: 30 + 14 * math.sin(math.pi * t)
            prism([(a + (b - a) * t0, .25, z(t0)), (a + (b - a) * t1, .25, z(t1)), (a + (b - a) * t1, .75, z(t1)), (a + (b - a) * t0, .75, z(t0))],
                  [(a + (b - a) * t0, .25, 46), (a + (b - a) * t1, .25, 46), (a + (b - a) * t1, .75, 46), (a + (b - a) * t0, .75, 46)], 'sand')
    box(0, .22, 3, .78, 46, 56, 'sand'); box(0, .3, 3, .7, 56, 57, 'water'); box(0, .22, 3, .3, 56, 61, 'pave3'); box(0, .7, 3, .78, 56, 61, 'pave3')


@item('KN094', 'Fountain Plaza', 3, 3, 56)
def _():
    ground(3, 3, 'pave'); cyl(1.5, 1.5, .75, 0, 9, 'marble', 16); cyl(1.5, 1.5, .64, 9, 10, 'water', 16)
    cyl(1.5, 1.5, .14, 9, 30, 'marble', 10); cyl(1.5, 1.5, .34, 30, 34, 'marble', 14); cyl(1.5, 1.5, .28, 34, 35, 'water', 14)
    cyl(1.5, 1.5, .07, 34, 48, 'marble', 8); cone(1.5, 1.5, .1, 48, 58, 'gold', 8)
    for u, v in ((.4, .4), (2.6, .4), (.4, 2.6), (2.6, 2.6)): tree(u, v, 28)


@item('KN095', 'Hero Statue', 2, 2, 78)
def _():
    ground(2, 2, 'pave'); box(.45, .45, 1.55, 1.55, 0, 6, 'stone2'); box(.65, .65, 1.35, 1.35, 6, 28, 'marble')
    box(.72, .9, 1.28, 1.1, 40, 50, 'gold')                                    # ngua
    for u in (.75, 1.22): beam((u, 1.0, 28), (u, 1.0, 41), 3.4, 'gold')
    beam((1.25, 1.0, 46), (1.42, 1.0, 60), 5, 'gold'); box(1.35, .94, 1.52, 1.06, 58, 65, 'gold')
    box(.9, .93, 1.08, 1.07, 50, 64, 'gold'); cyl(.99, 1.0, .06, 64, 72, 'gold', 8); beam((1.04, 1.0, 60), (1.22, 1.15, 80), 1.6, 'iron')


@item('KN096', 'Obelisk', 1, 1, 88)
def _():
    ground(1, 1, 'pave'); box(.25, .25, .75, .75, 0, 5, 'stone2'); box(.32, .32, .68, .68, 5, 12, 'marble')
    prism([(.4, .4, 12), (.6, .4, 12), (.6, .6, 12), (.4, .6, 12)], [(.45, .45, 74), (.55, .45, 74), (.55, .55, 74), (.45, .55, 74)], 'sand')
    cone(.5, .5, .075, 74, 86, 'gold', 4, math.pi / 4)


@item('KN097', 'Sunken Ruins', 3, 3, 46)
def _():
    ground(3, 3); box(.3, .3, 2.7, 2.7, 1.5, 2.2, 'water')
    column(.7, .7, 38, 'stone', True); column(2.2, .6, 22, 'stone', True); column(1.0, 2.2, 14, 'stone', True); column(2.35, 2.1, 44, 'stone')
    for i in range(7): box(1.1 + i * .1, 1.2, 1.18 + i * .1, 1.5, 0, 6 + 12 * math.sin(math.pi * i / 6), 'stone')
    debris(3, 3, 97, 10)
    for u, v in ((.5, 1.6), (1.8, 2.5), (2.5, 1.3)): cyl(u, v, .11, 2.2, 2.8, 'leaf', 8)


@item('KN098', 'Wizard Tower', 2, 2, 130)
def _():
    ground(2, 2); cyl(1.0, 1.0, .5, 0, 12, 'stone2', 12); cyl(1.0, 1.0, .33, 12, 68, 'stone', 12, .27)
    cyl(1.0, 1.0, .46, 68, 90, 'plaster', 10); cyl(1.0, 1.0, .5, 68, 71, 'timber', 10)
    for k in range(5): cone(1.0, 1.0, .54 * (1 - k * .18), 90 + k * 8, 104 + k * 8, 'blue', 12, k * .3)
    cyl(1.0, 1.0, .05, 132, 137, 'gold', 8); turret(1.55, .6, .15, 48, 20, False, False)
    for z in (30, 52, 76): box(.95, 1.28 + (.16 if z > 68 else 0), 1.05, 1.34 + (.14 if z > 68 else 0), z, z + 9, 'yellow')


@item('KN099', 'Bandit Hideout', 3, 3, 56)
def _():
    ground(3, 3); cone(.8, .7, .65, 0, 40, 'stone2', 7); cone(1.6, .55, .45, 0, 26, 'stone2', 7, 1)
    palisade(.3, 2.6, 1.4, 2.8, 18); palisade(2.7, .6, 2.75, 2.3, 18)
    tent2(1.9, 1.3, 'clay', .34); campfire(1.35, 1.75); square_tower(2.0, 2.1, 2.5, 2.6, 34, 'wood', 'wood')
    crate(.6, 1.6, .12); crate(.75, 1.9, .1); cyl(.9, 1.55, .09, 0, 6, 'gold', 9); barrel(.55, 2.1)
    beam((1.2, 1.2, 0), (1.2, 1.2, 40), 2.4); box(1.22, 1.19, 1.5, 1.21, 28, 40, 'dark')


@item('KN100', 'Dragon Bone Site', 4, 4, 62)
def _():
    ground(4, 4)
    for i in range(7):
        u = .8 + i * .36; h = 46 - abs(i - 2.5) * 6
        for side in (-1, 1):
            beam((u, 2.0, 12), (u + .05, 2.0 + side * .55, h), 4, 'bone'); beam((u + .05, 2.0 + side * .55, h), (u + .12, 2.0 + side * .8, h * .3), 3, 'bone')
    for i in range(12): box(.7 + i * .22, 1.9, .86 + i * .22, 2.1, 6, 14, 'bone')
    box(.25, 1.75, .75, 2.25, 0, 18, 'bone'); cone(.35, 1.85, .08, 18, 34, 'bone', 6); cone(.35, 2.15, .08, 18, 34, 'bone', 6)
    for v in (1.88, 2.12): box(.23, v - .05, .26, v + .05, 9, 14, 'dark')
    tent2(3.2, 3.25, 'snowcloth'); crate(2.6, 3.4, .12); barrel(2.9, 3.5); debris(4, 4, 100, 10, 'soil')


# ================================================================ PROP (1x1)
def prop(code, name, top=30):
    return item(code, name, 1, 1, top)


@prop('KP01', 'Well', 44)
def _(): well(.5, .5)


@prop('KP02', 'Hay Cart', 30)
def _(): cart(.45, .5, 'hay')


@prop('KP03', 'Barrel Cart', 30)
def _(): cart(.45, .5, 'barrel')


@prop('KP04', 'Barrel Stack', 30)
def _():
    for u, v in ((.35, .4), (.55, .4), (.45, .62), (.7, .6)): barrel(u, v)
    barrel(.45, .45, 10)


@prop('KP05', 'Crates', 30)
def _(): crate(.38, .42, .14); crate(.68, .45, .12); crate(.5, .72, .11); crate(.4, .45, .1, 10)


@prop('KP06', 'Sacks', 26)
def _():
    for u, v, z in ((.35, .45, 0), (.55, .4, 0), (.5, .65, 0), (.72, .6, 0), (.45, .45, 8)): sack(u, v, z)


@prop('KP07', 'Haystack', 34)
def _(): haystack(.5, .5, .32, 32)


@prop('KP08', 'Campfire', 26)
def _():
    campfire(.5, .5); log(.15, .82, .5, 3.4); log(.62, .15, .92, 3.4)


@prop('KP09', 'Signpost', 40)
def _():
    beam((.5, .5, 0), (.5, .5, 36), 3.4); box(.5, .48, .85, .52, 28, 35, 'plank'); box(.48, .5, .52, .82, 19, 26, 'plank')


@prop('KP10', 'War Banner', 58)
def _():
    cyl(.5, .5, .14, 0, 5, 'stone2', 9); beam((.5, .5, 5), (.5, .5, 54), 2.4); beam((.5, .5, 52), (.75, .5, 52), 1.8)
    box(.52, .49, .74, .51, 28, 51, 'team'); cone(.5, .5, .04, 54, 61, 'gold', 6)


@prop('KP11', 'Lamp Post', 46)
def _():
    cyl(.5, .5, .09, 0, 4, 'stone2', 8); beam((.5, .5, 4), (.5, .5, 36), 2.6, 'iron'); box(.44, .44, .56, .56, 36, 44, 'yellow')
    cone(.5, .5, .11, 44, 50, 'iron', 4, math.pi / 4)


@prop('KP12', 'Stocks', 24)
def _():
    for u in (.25, .75): beam((u, .5, 0), (u, .5, 22), 3.4)
    box(.22, .47, .78, .53, 11, 20, 'plank')
    for u in (.35, .5, .65): box(u - .035, .53, u + .035, .54, 13, 18, 'dark')


@prop('KP13', 'Weapon Rack', 34)
def _():
    for u in (.2, .8): beam((u, .5, 0), (u, .5, 18), 3)
    beam((.2, .5, 16), (.8, .5, 16), 2.4)
    for i in range(5):
        u = .28 + i * .11
        beam((u, .62, 0), (u, .5, 28), 1.4); cone(u, .5, .03, 27, 35, 'iron', 5)


@prop('KP14', 'Archery Target', 34)
def _():
    beam((.5, .45, 0), (.5, .52, 16), 2.8); beam((.3, .62, 0), (.5, .52, 14), 2); beam((.7, .62, 0), (.5, .52, 14), 2)
    for r, mat, d in ((.24, 'hay', 0), (.16, 'snowcloth', .014), (.1, 'blue', .028), (.05, 'red', .042)):
        pts = [(.5 + r * math.cos(i * math.pi / 8), 19 + r * B.L * math.sin(i * math.pi / 8)) for i in range(16)]
        prism([(a, .54 + d, b) for a, b in pts], [(a, .575 + d, b) for a, b in pts], mat)


@prop('KP15', 'Gravestones', 24)
def _(): grave(.3, .4, 0); grave(.65, .35, 1); grave(.5, .72, 2)


@prop('KP16', 'Broken Column', 40)
def _():
    column(.4, .4, 34, broken=True); beam((.55, .75, 5), (.9, .55, 5), 5.4, 'marble'); box(.2, .65, .35, .8, 0, 6, 'marble')


@prop('KP17', 'Rocks', 26)
def _():
    for u, v, r, h in ((.4, .42, .26, 22), (.68, .55, .18, 14), (.42, .72, .14, 10), (.75, .3, .11, 8)): cone(u, v, r, 0, h, 'stone2', 7, u * 9)


@prop('KP18', 'Log Pile', 26)
def _():
    for i in range(3): log(.15, .3 + i * .18, .85, 4)
    for i in range(2): log(.15, .39 + i * .18, .85, 10)
    log(.15, .48, .85, 16)


@prop('KP19', 'Tree Stump', 18)
def _():
    cyl(.45, .5, .2, 0, 10, 'bark', 10, .16); cyl(.45, .5, .14, 10, 10.6, 'plank', 10)
    beam((.45, .5, 10), (.72, .6, 24), 2.2); box(.4, .46, .52, .54, 10, 15, 'iron'); log(.5, .82, .85, 3.4)


@prop('KP20', 'Flower Garden', 20)
def _():
    box(.15, .15, .85, .85, 0, 3, 'stone2'); box(.2, .2, .8, .8, 3, 4, 'soil')
    rng = random.Random(20)
    for i in range(22):
        u, v = rng.uniform(.25, .75), rng.uniform(.25, .75)
        cone(u, v, .035, 4, rng.uniform(8, 13), ('red', 'yellow', 'blue', 'leaf2', 'leaf2')[i % 5], 6)


@prop('KP21', 'Fishing Nets', 30)
def _():
    for u in (.2, .5, .8): beam((u, .4, 0), (u, .4, 24), 2.2)
    beam((.2, .4, 23), (.8, .4, 23), 1.2, 'sack')
    for i in range(7): beam((.2 + i * .1, .4, 23), (.17 + i * .1, .55, 2), .7, 'sack')
    for i in range(3): beam((.2, .44 + i * .04, 17 - i * 6), (.8, .44 + i * .04, 17 - i * 6), .6, 'sack')
    barrel(.7, .72)


@prop('KP22', 'Cannonball Pile', 22)
def _():
    for k, n in enumerate((3, 2, 1)):
        for i in range(n):
            for j in range(n):
                u, v = .5 + (i - (n - 1) / 2) * .17, .5 + (j - (n - 1) / 2) * .17
                cyl(u, v, .055, k * 7, k * 7 + 3, 'iron', 10, .085); cyl(u, v, .085, k * 7 + 3, k * 7 + 7, 'iron', 10, .05)


@prop('KP23', 'Wooden Fence', 18)
def _(): fence(0, .5, 1, .5, 14)


@prop('KP24', 'Stone Wall Ruin', 30)
def _(): ruinwall(.05, .5, .95, .5, 24, 26)


# ================================================================ ket xuat
def render(code, pal, out, tmp, quick):
    fn, n, m, top, _name = ITEMS[code]
    W, H = B.canvas(n, m, top)
    states = ((0, 0),) if quick else ((0, 0), (1, 6), (2, 13))
    bodies, shadows = [], []
    for state, amount in states:
        B.OCCLUDE[0] = True
        sc = B.setup(W, H); fn()
        if state:
            B.rubble(n, m, np.random.default_rng(int(code[2:]) + state), (0, 4, 11)[state] * n * m)
        rgb, cover, team, sh = B.render_state(sc, tmp)
        sm = B.scorch_map(cover, np.random.default_rng(int(code[2:]) + state), amount) if amount else None
        bodies.append(pal.body(rgb, cover, team, sm, crisp=True)); shadows.append(B.shadow_frame(sh, cover))
    open(f'{out}/{code.lower()}.shp', 'wb').write(ghi_shp(bodies + shadows))
    print(code, f'{W}x{H}', flush=True)


def write_ini(root):
    """khai bao vao mod/neutral_rules.ini va mod/neutral_art.ini"""
    r = ['; SINH TU DONG boi tools/england/neutral.py --ini; khong sua tay.', '; 100 cong trinh trung lap + 24 prop de ve ban do.', '', '[BuildingTypes]']
    r += [f'+={c}' for c in ITEMS] + ['']
    a = ['; SINH TU DONG boi tools/england/neutral.py --ini; khong sua tay.', '']
    for code, (_fn, n, m, top, name) in ITEMS.items():
        small = code.startswith('KP')
        r += [f'[{code}]', f'Name={name}', f'UIName=NOSTR:{name}', f'Strength={150 if small else 200 * max(n, m)}', 'Armor=wood',
              'TechLevel=-1', f'Sight={2 if small else 4}', 'Insignificant=yes', 'Nominal=yes', 'Capturable=false', 'Spyable=no',
              'Points=5', 'BaseNormal=no', 'AIBuildThis=no', 'ThreatPosed=0', 'MaxDebris=2',
              'Explosion=TWLT070,S_BANG48,S_BRNL58,S_CLSN58', '']
        a += [f'[{code}]', f'Foundation={n}x{m}', f'Height={max(1, round(top / 18))}', 'Remapable=yes', 'NewTheater=no',
              'CanHideThings=True', 'CanBeHidden=True', '']
    for fname, lines in (('neutral_rules.ini', r), ('neutral_art.ini', a)):
        open(os.path.join(root, 'mod', fname), 'w', encoding='ascii', newline='\r\n').write('\n'.join(lines))
    print(len(ITEMS), 'muc')


def main(argv):
    if argv == ['--ini']:
        return write_ini(os.path.dirname(os.path.dirname(HERE)))
    quick = '--quick' in argv; argv = [a for a in argv if a != '--quick']
    job = None
    if '--jobs' in argv:
        i = argv.index('--jobs'); job = tuple(int(x) for x in argv[i + 1].split('/')); del argv[i:i + 2]
    if len(argv) < 2: raise SystemExit(__doc__)
    pal, out = B.Palette(argv[0]), argv[1]; os.makedirs(out, exist_ok=True)
    codes = argv[2:] or list(ITEMS)
    if job: codes = codes[job[0]::job[1]]
    with tempfile.TemporaryDirectory() as tmp:
        for code in codes:
            if os.path.exists(f'{out}/{code.lower()}.shp'): continue
            render(code, pal, out, tmp, quick)


if __name__ == '__main__': main(sys.argv[1:])
