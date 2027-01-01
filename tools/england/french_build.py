"""Dung cong trinh Phap theo chuan RA2, bo cuc theo tranh cua goi Phap (art-goc/frbuild).

Chay: python tools/england/french_build.py <unittem.pal> <thu muc ra> [TEN ...] [--quick]
Dung chung cach dung voi build.py: bang mau don vi, mau phe o 16-31.
"""
import math, os, random, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build as B

B.STYLE.update(
    timber=((104, 68, 40), None, None, .35), wood=((168, 120, 72), (104, 70, 40), (14, 3.4), .18),
    fstone=((190, 178, 154), (138, 126, 106), (7.5, 4), .62), fstone2=((150, 134, 110), (100, 88, 70), (7, 4), .6),
    froofb=((56, 70, 102), None, None, .4), froofc=((94, 108, 132), None, None, .4), froofm=((92, 100, 76), None, None, .6),
    grass=((104, 118, 54), None, None, .6), grass2=((80, 98, 40), None, None, .6), lit=((232, 176, 82), None, None, .2),
    flower=((214, 72, 80), None, None, .2), flower2=((232, 204, 90), None, None, .2), shutter=((92, 74, 48), (60, 46, 28), (2.6, 30), .2),
    fcap=((208, 198, 176), None, None, .3), soil=((120, 92, 62), None, None, .5), froof=((72, 86, 116), None, None, .4), sand=((168, 146, 108), None, None, .45))


B.TILES['froof'] = ('froof', 'froof', 'froof', 'froof', 'froof', 'froofb', 'froofb', 'froofc')


def yard(n, m, mat='pave'):
    """nen dat loang khong vien: dat trong, da cuoi thua, bui co va soi — khong con 'de trung bay'"""
    rng = random.Random(n * 31 + m)
    pts = []
    for (a0, b0), (a1, b1) in (((0, 0), (n, 0)), ((n, 0), (n, m)), ((n, m), (0, m)), ((0, m), (0, 0))):
        k = int(math.hypot(a1 - a0, b1 - b0) * 6)
        for i in range(k):
            u, v = a0 + (a1 - a0) * i / k, b0 + (b1 - b0) * i / k
            ins = rng.uniform(.01, .17)
            pts.append((min(max(u, ins), n - ins), min(max(v, ins), m - ins)))
    B.prism([(u, v, 0) for u, v in pts], [(u, v, 1.2) for u, v in pts], 'dirt')
    if mat == 'pave':
        for _ in range(int(n * m * 34)):                      # da cuoi day o truoc cua, thua dan ra ria
            u, v = rng.triangular(.14, n - .14, n * .62), rng.triangular(.14, m - .14, m * .82)
            a, b = rng.uniform(.035, .075), rng.uniform(.03, .065)
            B.box(u - a, v - b, u + a, v + b, 1.2, 1.9 + rng.random() * .7, rng.choice(('pave', 'pave2', 'pave3', 'pave3')))
    for _ in range(int((n + m) * 11)):                       # co moc quanh ria
        side, s = rng.randrange(4), rng.uniform(.06, 1)
        u, v = [(s * n * .94, rng.uniform(.04, .2)), (rng.uniform(.04, .2), s * m * .94),
                (s * n * .94, m - rng.uniform(.04, .2)), (n - rng.uniform(.04, .2), s * m * .94)][side]
        for _ in range(rng.randint(2, 4)):
            du, dv = rng.uniform(-.05, .05), rng.uniform(-.05, .05)
            B.cone(u + du, v + dv, rng.uniform(.018, .034), 1, rng.uniform(3, 6.5), rng.choice(('grass', 'grass', 'grass2')), 5)
    for _ in range(n * m * 3):
        u, v = rng.uniform(.06, n - .06), rng.choice((rng.uniform(.04, .16), m - rng.uniform(.04, .16)))
        B.cone(u, v, rng.uniform(.025, .05), 1, rng.uniform(2.5, 4.5), 'fstone2', 6)


def window(face, plane, s, z, w=.13, h=9, frame='timber'):
    """cua so co khung da, be cua, lanh to, dó doc; mot so o sang den, mot so co canh go"""
    rng = random.Random(int(s * 131 + z * 17 + plane * 71) + (face == 'u'))
    B.panel(face, plane, s - w / 2 - .028, s + w / 2 + .028, z - 1.2, z + h + 1.2, frame, .03)
    B.panel(face, plane, s - w / 2, s + w / 2, z, z + h, 'lit' if rng.random() < .22 else 'glass', .045)
    B.panel(face, plane, s - w / 2 - .045, s + w / 2 + .045, z - 2.6, z - 1, 'fcap', .075)
    B.panel(face, plane, s - w / 2 - .04, s + w / 2 + .04, z + h + .8, z + h + 2.8, 'fcap', .055)
    B.beam(B.F(face, plane, s, .055) + (z,), B.F(face, plane, s, .055) + (z + h,), .8, 'timber')
    if h >= 10: B.beam(B.F(face, plane, s - w / 2, .055) + (z + h * .62,), B.F(face, plane, s + w / 2, .055) + (z + h * .62,), .8, 'timber')
    if w >= .1 and rng.random() < .3:
        for k in (-1, 1):
            a = s + k * (w / 2 + .03); B.panel(face, plane, min(a, a + k * .05), max(a, a + k * .05), z - .5, z + h + .5, 'shutter', .05)
    if w >= .1 and z < 30 and rng.random() < .35:
        B.panel(face, plane, s - w / 2 - .01, s + w / 2 + .01, z - 4.4, z - 2.4, 'shutter', .1)
        for i in range(4):
            a = s - w / 2 + w * (i + .5) / 4; q = B.F(face, plane, a, .1)
            B.box(q[0] - .018, q[1] - .018, q[0] + .018, q[1] + .018, z - 2.4, z - .6, rng.choice(('flower', 'grass', 'flower2')))


def banner(face, plane, s, z, w=.17, h=18):
    """co rua mau phe, vien va bong hoa lily vang"""
    at = lambda a, zz, d=.07: B.F(face, plane, a, d) + (zz,)
    pts = [(s - w / 2, z + h), (s + w / 2, z + h), (s + w / 2, z + 3), (s, z), (s - w / 2, z + 3)]
    B.prism([B.F(face, plane, a, .04) + (b,) for a, b in pts], [B.F(face, plane, a, .066) + (b,) for a, b in pts], 'team')
    B.beam(at(s - w / 2 - .025, z + h + .6), at(s + w / 2 + .025, z + h + .6), 1.8, 'gold')
    for a, b in zip(pts[1:], pts[2:] + pts[:1]): B.beam(at(*a), at(*b), .8, 'gold')
    for zz in ((h * .62,) if h < 24 else (h * .68, h * .36)):
        c = z + zz
        B.beam(at(s, c - 3.4, .085), at(s, c + 3.8, .085), 1.5, 'gold')
        for k in (-1, 1): B.beam(at(s, c - 1, .085), at(s + k * w * .27, c + 1.8, .085), 1.2, 'gold')
        B.beam(at(s - w * .2, c - 1.4, .085), at(s + w * .2, c - 1.4, .085), 1.0, 'gold')


def ivy(face, plane, s, h, seed=0):
    """day leo bam tuong"""
    rng = random.Random(int(s * 97 + h) + seed)
    for _ in range(int(h * 1.5)):
        z = rng.random() ** 1.7 * h + 2
        a = s + rng.gauss(0, .06) * (1.2 - z / (h + 2))
        q = B.F(face, plane, a, .03)
        B.box(q[0] - .022, q[1] - .022, q[0] + .022, q[1] + .022, z, z + rng.uniform(1.6, 3), rng.choice(('grass', 'grass2', 'grass2', 'moss')))


def quoins(u, v, z0, z1):
    """da goc so le o goc tuong"""
    for k in range(int((z1 - z0) // 5)):
        s = .075 if k % 2 else .048
        B.box(u - s, v - s, u + .016, v + .016, z0 + k * 5 + .4, z0 + k * 5 + 4.4, 'fcap')


def roof_cone(u, v, r, z, rh, n=18):
    """mai non lop tung vien ngoi: moi vien nho ra khac nhau nen co khoi va bong"""
    rng = random.Random(int(u * 311 + v * 173 + z))
    B.cyl(u, v, r - .012, z - 2, z + 1, 'timber', n)
    rows = max(5, int(rh / 6))
    for i in range(rows):
        a, b = i / rows, min((i + 1.25) / rows, 1)
        for j in range(n):
            p0, p1 = 2 * math.pi * (j + (i % 2) / 2 + .04) / n, 2 * math.pi * (j + (i % 2) / 2 + .96) / n
            r0, r1 = r * (1 - a) ** .92 + .012 + rng.uniform(-.008, .012), r * (1 - b) ** .92 * .92 + .004
            lo = [(u + r0 * math.cos(p), v + r0 * math.sin(p), z + rh * a + rng.uniform(-.7, .3)) for p in (p0, p1)]
            hi = [(u + r1 * math.cos(p), v + r1 * math.sin(p), z + rh * b) for p in (p1, p0)]
            B.prism(lo + hi, [(x, y, zz + 1.2) for x, y, zz in lo + hi], 'team')
    B.cyl(u, v, .035, z + rh - 3, z + rh + 1, 'iron', 8)
    B.cyl(u, v, .02, z + rh, z + rh + 7, 'gold', 6); B.cyl(u, v, .036, z + rh + 7, z + rh + 10, 'gold', 6)


def awning(face, plane, s0, s1, z, out=.3, drop=6):
    """mai bat mau phe, dem vang rang cua"""
    n = max(3, int(round((s1 - s0) / .11)))
    for i in range(n):
        a, b = s0 + (s1 - s0) * i / n, s0 + (s1 - s0) * (i + 1) / n
        q = [B.F(face, plane, a) + (z,), B.F(face, plane, b) + (z,), B.F(face, plane, b, out) + (z - drop,), B.F(face, plane, a, out) + (z - drop,)]
        B.prism(q, [(u, v, zz + 1.8) for u, v, zz in q], 'team')
        m = (a + b) / 2
        B.prism([B.F(face, plane, a, out) + (z - drop,), B.F(face, plane, b, out) + (z - drop,), B.F(face, plane, m, out) + (z - drop - 3.6,)],
                [B.F(face, plane, a, out + .02) + (z - drop,), B.F(face, plane, b, out + .02) + (z - drop,), B.F(face, plane, m, out + .02) + (z - drop - 3.6,)], 'team')
    B.beam(B.F(face, plane, s0, out + .02) + (z - drop + .6,), B.F(face, plane, s1, out + .02) + (z - drop + .6,), 1.4, 'gold')
    for s in (s0, s1): B.beam(B.F(face, plane, s, out) + (0,), B.F(face, plane, s, out) + (z - drop,), 1.8)


B.yard, B.window, B.banner, B.awning = yard, window, banner, awning


def tower(u, v, r, h, rh, flag=False):
    B.cyl(u, v, r + .04, 0, 7, 'fstone2', 16)
    B.cyl(u, v, r, 7, h, 'fstone', 16)
    for z in (h * .52,): B.cyl(u, v, r + .02, z, z + 2, 'fcap', 16)
    B.cyl(u, v, r + .025, h - 7, h - 5, 'fcap', 16)
    for i in range(14):                                      # dam chia do go tuong
        a = 2 * math.pi * i / 14; c, s_ = math.cos(a), math.sin(a)
        B.beam((u + (r - .01) * c, v + (r - .01) * s_, h - 6), (u + (r + .07) * c, v + (r + .07) * s_, h + 1), 2.6, 'fcap')
    B.cyl(u, v, r + .08, h + 1, h + 6, 'fstone', 16)
    roof_cone(u, v, r + .13, h + 7, rh)
    for face, plane, s in (('v', v + r - .005, u), ('u', u + r - .005, v)):
        B.window(face, plane, s, h * .66, .07, 9, 'fcap')
        B.window(face, plane, s, h * .22, .05, 7, 'fcap')
    if r >= .22: ivy('v', v + r - .02, u - r * .45, h * .55, 3)
    if flag: B.flag(u, v, h + 10 + rh, 16)


def wall(u0, v0, u1, v1, h=19):
    """tuong thanh thap co rang, day .17 o"""
    B.box(u0, v0, u1, v1, 0, 5, 'fstone2'); B.box(u0 + .01, v0 + .01, u1 - .01, v1 - .01, 5, h, 'fstone')
    B.box(u0 - .02, v0 - .02, u1 + .02, v1 + .02, h, h + 2.5, 'fcap')
    along_u = (u1 - u0) > (v1 - v0)
    a0, a1 = (u0, u1) if along_u else (v0, v1)
    n = max(2, int(round((a1 - a0) / .24)))
    for i in range(n):
        a = a0 + (a1 - a0) * (i + .2) / n; w = (a1 - a0) / n * .55
        if along_u: B.box(a, v0, a + w, v1, h + 2.5, h + 8, 'fstone')
        else: B.box(u0, a, u1, a + w, h + 2.5, h + 8, 'fstone')


def FRBR():
    B.yard(3, 3)
    B.box(.9, .9, 2.74, 2.74, 1.5, 3.4, 'sand')                       # san tap lat cat
    # dai sanh phia sau
    B.box(.4, .14, 2.62, .82, 0, 8, 'fstone2'); B.box(.42, .16, 2.6, .8, 8, 38, 'fstone')
    B.box(.38, .12, 2.64, .84, 38, 41, 'fcap')
    B.gable(.42, .14, 2.6, .82, 41, 68, 'u', 'froof', 'fstone', .07, timbered=False)
    for u in (1.08, 1.5, 1.92, 2.34): B.window('v', .8, u, 20, .11, 12, 'fcap')
    B.arch('v', .8, 1.5, 0, .25, 17, 'fcap', 'timber')
    for u in (1.3, 2.13):                                              # cua so mai
        B.box(u - .11, .62, u + .11, .84, 41, 52, 'fstone'); B.window('v', .84, u, 43, .09, 7, 'fcap')
        B.gable(u - .11, .45, u + .11, .84, 52, 63, 'v', 'froof', 'fstone', .04, timbered=False)
    B.chimney(2.0, .28, 48, 76, .08)
    # day nha trai
    B.box(.14, .82, .8, 2.36, 0, 8, 'fstone2'); B.box(.16, .82, .78, 2.34, 8, 28, 'fstone')
    B.box(.12, .82, .82, 2.38, 28, 31, 'fcap')
    B.gable(.16, .8, .78, 2.34, 31, 52, 'v', 'froof', 'fstone', .07, timbered=False)
    for v in (1.2, 1.95): B.window('u', .78, v, 12, .11, 10, 'fcap')
    B.arch('u', .78, 1.58, 0, .24, 16, 'fcap', 'timber')
    # thap goc
    tower(.38, .38, .28, 66, 38, True)
    tower(2.66, .42, .24, 48, 30)
    tower(.42, 2.62, .24, 42, 28)
    # do trong san
    B.tent(1.4, 1.46, .27); B.tent(2.16, 1.4, .24)
    for v in (1.86, 1.96, 2.06, 2.16):                                  # gia giao
        B.beam((.98, v, 0), (.92, v + .02, 27), 1.8, 'iron'); B.cone(.92, v + .02, .032, 27, 34, 'fcap', 5)
    B.beam((.96, 1.82, 13), (.96, 2.2, 13), 2.4)
    B.dummy(1.5, 2.22); B.target(2.24, 2.02); B.barrel(.98, 1.04); B.barrel(1.0, 1.24); B.crate(2.5, 1.0, .09, 0, 9)
    # tuong truoc va cong
    wall(.62, 2.7, 1.5, 2.85, 13); wall(2.36, 2.7, 2.85, 2.85, 13); wall(2.7, .6, 2.85, 2.7, 13)
    B.box(1.5, 2.54, 2.36, 2.9, 0, 30, 'fstone'); B.merlons_box(1.52, 2.56, 2.34, 2.88, 30, 'fstone')
    B.arch('v', 2.9, 1.93, 0, .36, 23, 'fcap', 'timber')
    for s in (-.1, 0, .1): B.beam((1.93 + s, 2.965, 0), (1.93 + s, 2.965, 18 - abs(s) * 30), 1.1, 'iron')
    B.banner('v', 2.9, 1.62, 7, .12, 21); B.banner('v', 2.9, 2.24, 7, .12, 21)


_setup = B.setup
def setup(W, H):
    sc = _setup(W, H)
    lamps = [o.data for o in sc.collection.objects if o.type == 'LIGHT']  # nang diu hon, bong sang hon
    lamps[0].energy, lamps[0].angle, lamps[0].color = 4.5, .03, (1, .89, .70); lamps[1].energy = .7
    sc.world.node_tree.nodes['Background'].inputs[1].default_value = .38
    return sc
B.setup = setup
_body = B.Palette.body
_init = B.Palette.__init__
def init(s, path):                                           # bo cac mau hong lam da lom dom
    _init(s, path); r, g, b = s.P.T
    s.ok = s.ok[~((r > 120) & (r - g > 22) & (b > g - 30))[s.ok]]
B.Palette.__init__ = init
def _shade(s, rgb, cover, team, scorch):
    out = _body(s, rgb, cover, team, scorch, True)
    t = (out >= 16) & (out < 32)
    out[t] = np.minimum(out[t].astype(int) + 3, 31)          # do tham hon, bot 'nhua do choi'
    return out
B.Palette.body = lambda s, rgb, cover, team, scorch=None, crisp=False: _shade(s, rgb, cover, team, scorch)

# ---------------------------------------------------------------- khoi dung chung
def block(u0, v0, u1, v1, h, z=0, mat='fstone'):
    """khoi tuong da: chan mong sam, go mai sang"""
    if z == 0:
        B.box(u0 - .02, v0 - .02, u1 + .02, v1 + .02, 0, 8, 'fstone2'); z = 8
    B.box(u0, v0, u1, v1, z, h, mat)
    for u, v in ((u0, v1), (u1, v1), (u1, v0)): quoins(u, v, z, h)
    B.box(u0 - .045, v0 - .045, u1 + .045, v1 + .045, h, h + 3.2, 'fcap')
    if h - z > 30: B.box(u0 - .018, v0 - .018, u1 + .018, v1 + .018, (z + h) / 2 - .8, (z + h) / 2 + .8, 'fcap')
    n = int((u1 - u0) / .14)
    for i in range(n): B.box(u0 + (u1 - u0) * (i + .3) / n, v1, u0 + (u1 - u0) * (i + .7) / n, v1 + .03, h - 2.6, h, 'fstone2')


def roof(u0, v0, u1, v1, z, ridge, axis='u', wall='fstone', over=.07):
    B.gable(u0, v0, u1, v1, z, ridge, axis, 'froof', wall, over, timbered=False)


def disc(face, plane, s, z, r, mat, depth=.06, n=16):
    pts = [(s + r / B.L * math.cos(2 * math.pi * i / n), z + r * math.sin(2 * math.pi * i / n)) for i in range(n)]
    B.prism([B.F(face, plane, a) + (b,) for a, b in pts], [B.F(face, plane, a, depth) + (b,) for a, b in pts], mat)


def dormer(u, v, z, w=.11):
    """cua so mai quay ve mat v"""
    B.box(u - w, v - .22, u + w, v, z, z + 11, 'fstone'); B.window('v', v, u, z + 2, w * .8, 7, 'fcap')
    roof(u - w, v - .4, u + w, v, z + 11, z + 22, 'v', over=.04)


def pinnacle(u, v, z, h=24, r=.07):
    B.box(u - r * .7, v - r * .7, u + r * .7, v + r * .7, z, z + 7, 'fcap'); B.cone(u, v, r, z + 7, z + h, 'froof', 4, math.pi / 4)


def bars(face, plane, s, w, h):
    for k in (-.33, 0, .33):
        B.beam(B.F(face, plane, s + k * w, .07) + (0,), B.F(face, plane, s + k * w, .07) + (h - abs(k) * 12,), 1.2, 'iron')
    for z in (h * .35, h * .65): B.beam(B.F(face, plane, s - w * .45, .075) + (z,), B.F(face, plane, s + w * .45, .075) + (z,), 1.0, 'iron')


def tube(u0, u1, v, z, r, mat, n=12):
    """ong nam ngang doc truc u (than sung)"""
    ry = r / B.L
    ends = [[(u, v + ry * math.cos(2 * math.pi * i / n), z + r * math.sin(2 * math.pi * i / n)) for i in range(n)] for u in (u0, u1)]
    B.prism(ends[0], ends[1], mat)


def logpile(u0, u1, v, n):
    """dong go xep, dau cat sang"""
    for row in range(n):
        for i in range(n + 1 - row):
            vv = v + (i + row / 2) * .13; z = 5 + row * 6
            tube(u0, u1, vv, z, 3.6, 'wood', 8); tube(u1, u1 + .02, vv, z, 2.6, 'fcap', 8)


def shield(face, plane, s, z, r=5.5):
    pts = [(s - r / B.L, z + r), (s + r / B.L, z + r), (s + r / B.L, z - r * .2), (s, z - r * 1.2), (s - r / B.L, z - r * .2)]
    B.prism([B.F(face, plane, a, .03) + (b,) for a, b in pts], [B.F(face, plane, a, .065) + (b,) for a, b in pts], 'team')
    for a, b in zip(pts, pts[1:] + pts[:1]): B.beam(B.F(face, plane, a[0], .07) + (a[1],), B.F(face, plane, b[0], .07) + (b[1],), .9, 'gold')


def planks(u0, v0, u1, v1, n):
    """chong van xe, co thanh ke"""
    for k in range(n):
        z = 1.5 + k * 3.6; s = .02 * (k % 2)
        B.box(u0 + s, v0, u1 - s, v1, z, z + 2.4, 'plank')
        for u in (u0 + .08, u1 - .08): B.box(u - .02, v0, u + .02, v1, z + 2.4, z + 3.6, 'timber')


def stump_axe(u, v):
    B.cyl(u, v, .1, 1, 9, 'timber', 10, .085); B.cyl(u, v, .078, 9, 9.6, 'fcap', 10)
    B.beam((u, v, 9), (u + .17, v + .02, 23), 2, 'wood')
    q = [(u - .05, 8.5), (u + .03, 9), (u + .08, 15), (u - .01, 16.5)]          # luoi riu cam vao goc
    B.prism([(a, v, z) for a, z in q], [(a, v + .035, z) for a, z in q], 'iron')


def cart(u, v):
    B.box(u - .34, v - .15, u + .34, v + .15, 8, 13, 'wood')
    for du, z in ((-.22, 13), (.02, 13), (.24, 13), (-.1, 19), (.14, 19)): B.sack(u + du, v, z)
    for du in (-.18, .2): B.wheel('v', v + .18, u + du, 9, 9)
    for dv in (-.08, .08): B.beam((u + .34, v + dv, 10), (u + .68, v + dv, 2), 2)


# ---------------------------------------------------------------- tung cong trinh
def FRTC():
    B.yard(3, 3)
    # than lau dai va mai doc cao
    block(.56, .5, 2.44, 1.6, 58)
    roof(.56, .5, 2.44, 1.6, 61, 102, 'u')
    for u in (.78, 2.22): dormer(u, 1.58, 62, .12)
    for u in (.66, .9, 2.1, 2.34):
        B.window('v', 1.6, u, 14, .11, 14, 'fcap'); B.window('v', 1.6, u, 36, .11, 14, 'fcap')
    for u in (.86, 2.14): B.chimney(u, .66, 78, 118, .085)
    tower(.5, .36, .2, 66, 34); tower(2.62, .42, .2, 66, 34)
    # toa giua co dong ho
    block(1.06, 1.1, 1.94, 1.9, 94)
    roof(1.06, 1.1, 1.94, 1.9, 97, 148, 'v', over=.06)
    disc('v', 1.9, 1.5, 76, 13.5, 'gold', .04); disc('v', 1.9, 1.5, 76, 10.5, 'canvas', .06)
    for i in range(12):
        a = math.pi * i / 6
        B.beam(B.F('v', 1.9, 1.5 + 8 / B.L * math.cos(a), .08) + (76 + 8 * math.sin(a),), B.F('v', 1.9, 1.5 + 9.6 / B.L * math.cos(a), .08) + (76 + 9.6 * math.sin(a),), .9, 'iron')
    B.beam(B.F('v', 1.9, 1.5, .09) + (76,), B.F('v', 1.9, 1.5, .09) + (84,), 1.3, 'iron')
    B.beam(B.F('v', 1.9, 1.5, .09) + (76,), B.F('v', 1.9, 1.64, .09) + (76,), 1.3, 'iron')
    for u in (1.24, 1.5, 1.76): B.window('v', 1.9, u, 42, .11, 17, 'fcap')
    B.window('u', 1.94, 1.74, 44, .1, 15, 'fcap'); B.window('u', 1.94, 1.74, 70, .1, 13, 'fcap')
    B.cyl(1.5, 1.5, .03, 146, 160, 'gold', 6); B.flag(1.5, 1.5, 158, 16)
    for u, v in ((1.06, 1.9), (1.94, 1.9), (1.94, 1.1)): pinnacle(u, v, 97, 34, .085)
    # hien cot, mai bat, bac them
    for u in (1.12, 1.36, 1.64, 1.88): B.cyl(u, 2.24, .045, 8, 27, 'fcap', 8)
    B.box(1.06, 1.9, 1.94, 2.3, 0, 8, 'fstone2'); B.box(1.07, 1.9, 1.93, 2.3, 27, 30, 'fcap')
    B.awning('v', 1.9, 1.07, 1.93, 38, .42, 7)
    B.arch('v', 1.9, 1.5, 8, .32, 19, 'fcap', 'timber'); B.steps(1.22, 1.78, 2.3, 4)
    # hai thap tron dung sat hai dau mat tien
    tower(.3, 1.6, .24, 72, 44, True); tower(2.72, 1.58, .24, 72, 44, True)
    # tuong hoa vien hai goc truoc, tru co chop
    for a, b in ((.1, .86), (2.14, 2.9)):
        B.wall_run(a, 2.8, b, 2.9, 8)
    for u in (.14, .9, 2.1, 2.86): B.post(u, 2.85, 14)
    for u, v in ((.62, 2.5), (2.38, 2.5)):
        B.cyl(u, v, .15, 0, 6, 'fstone2', 10); B.cone(u, v, .13, 5, 24, 'grass2', 9); B.cone(u, v, .09, 14, 30, 'grass', 9)
    B.barrel(2.72, 2.2); B.crate(2.7, 2.5, .09, 0, 9); ivy('u', 2.5, 1.35, 40)


def FRST():
    B.yard(3, 3, 'dirt')
    B.cottage(.25, .2, 1.45, 1.35, 'v', 11, 32, 70)
    B.arch('v', 1.35, .85, 0, .26, 18, 'timber', 'wood'); B.window('v', 1.35, .5, 13, .12, 10); B.window('v', 1.35, 1.18, 13, .12, 10)
    B.chimney(.5, .42, 38, 84, .09)
    B.cottage(1.7, .22, 2.78, 1.4, 'u', 11, 30, 66)
    B.arch('v', 1.4, 2.3, 0, .26, 18, 'timber', 'wood')
    for u in (1.9, 2.62): B.window('v', 1.4, u, 13, .12, 10)
    B.window('u', 2.78, .8, 14, .14, 11)
    B.chimney(2.4, .36, 36, 82, .09)
    ivy('u', 2.78, 1.15, 26); ivy('v', 1.4, 1.75, 24, 2)
    B.tent(1.02, 2.12, .32)
    cart(1.92, 2.28)
    B.fence(.1, 1.5, .1, 2.9); B.fence(.1, 2.9, .6, 2.9); B.fence(2.9, 1.5, 2.9, 2.9); B.fence(2.3, 2.9, 2.9, 2.9)
    B.crate(2.55, 1.72, .12, 0, 11); B.crate(2.62, 2.0, .1, 0, 9); B.barrel(.35, 1.75); B.barrel(.55, 1.65); B.sack(.38, 2.05)
    for u, v in ((1.55, .45), (1.55, .75), (.3, 2.5), (.45, 2.68), (2.68, 2.6), (1.52, 1.4)):
        B.cone(u, v, .1, 1.5, 12, 'moss', 7)


def FRLM():
    B.yard(2, 2)
    block(.18, .16, 1.34, .52, 30)
    for u in (.2, .74, 1.34):
        B.beam((u, 1.22, 0), (u, 1.22, 34), 4); B.beam((u, .5, 30), (u, 1.22, 34), 3)
    B.beam((.18, 1.22, 34), (1.36, 1.22, 34), 3.4)
    for u in (.2, .74): B.beam((u, 1.22, 20), (u + .2, 1.22, 34), 2.2); B.beam((u + .54, 1.22, 20), (u + .34, 1.22, 34), 2.2)
    roof(.18, .16, 1.34, 1.22, 34, 66, 'u', 'timber')
    dormer(.76, .92, 44, .1)
    B.awning('v', 1.22, .18, .62, 30, .34, 7)
    # ban cua va luoi cua tron
    B.box(.66, .82, 1.24, 1.06, 9, 12, 'plank'); disc('v', 1.0, .95, 17, 7.5, 'iron', .02)
    for u in (.7, 1.2): B.beam((u, .94, 0), (u, .94, 9), 3)
    # banh xe nuoc ben phai
    B.box(1.5, .14, 1.86, 1.5, 1.5, 4, 'water'); B.wall_run(1.84, .14, 1.94, 1.5, 9)
    for s in (1.52, 1.7): B.wheel('u', s, .82, 29, 27, 8, 3.4, 'wood')
    for i in range(14):
        a = 2 * math.pi * i / 14; s = .82 + 27 / B.L * math.cos(a); z = 29 + 27 * math.sin(a)
        B.beam((1.49, s, z), (1.75, s, z), 4, 'wood')
    B.beam((1.34, .82, 29), (1.82, .82, 29), 3.4, 'iron')
    # dong go
    logpile(.5, 1.34, 1.46, 3)
    # nha kho da nho ben trai co mai rieng, van xe, goc cay co riu
    block(.06, .62, .44, 1.24, 40)
    roof(.06, .62, .44, 1.24, 43, 66, 'v')
    B.window('v', 1.24, .25, 20, .11, 12, 'fcap'); B.chimney(.14, .74, 50, 84, .065)
    planks(.08, 1.42, .42, 1.66, 3); stump_axe(.24, 1.82)
    B.crate(1.72, 1.76, .1, 0, 9); B.sack(1.5, 1.8); B.flag(.25, .68, 60, 18)
    ivy('v', 1.24, .12, 34)


def FRWH():
    B.yard(3, 3)
    block(.4, .35, 2.3, 1.75, 54)
    roof(.4, .35, 2.3, 1.75, 57, 104, 'u')
    for u in (.78, 1.35, 1.92): dormer(u, 1.73, 58)
    B.chimney(.62, .55, 74, 118, .09)
    for u in (.9, 1.74):
        B.arch('v', 1.75, u, 0, .6, 36, 'fcap', 'dark')
        for du, z in ((-.14, 1.5), (.08, 1.5), (-.03, 8)): B.sack(u + du, 1.86, z)
    for u in (.9, 1.32, 1.74): disc('v', 1.75, u, 46, 4, 'fcap', .04); disc('v', 1.75, u, 46, 2.4, 'dark', .055)
    for s in (.65, 1.05, 1.45): B.window('u', 2.3, s, 16, .1, 13, 'fcap'); B.window('u', 2.3, s, 38, .1, 9, 'fcap')
    B.banner('v', 1.75, .52, 12, .15, 30)
    # san boc hang va can keo
    B.box(.9, 2.05, 2.3, 2.55, 7, 10, 'plank')
    for u in (.94, 1.6, 2.26): B.beam((u, 2.5, 0), (u, 2.5, 8), 3)
    B.beam((2.62, 1.3, 0), (2.62, 1.3, 70), 4.4, 'wood'); B.beam((2.62, 1.3, 70), (2.62, 2.15, 64), 3.6, 'wood'); B.beam((2.62, 1.3, 44), (2.62, 1.75, 66), 2.4)
    B.beam((2.62, 2.1, 64), (2.62, 2.1, 30), 1.1, 'sack'); B.crate(2.62, 2.1, .11, 19, 11)
    B.crate(1.15, 2.28, .1, 10, 10); B.crate(1.38, 2.34, .08, 10, 8); B.barrel(2.0, 2.28, 10)
    B.crate(2.62, 2.55, .14, 0, 12); B.crate(2.36, 2.68, .1, 0, 9); B.barrel(.35, 2.2); B.barrel(.52, 2.38); B.crate(.4, 2.65, .12, 0, 10)
    for u in (.62, .82): B.sack(u, 2.72)


def FRSW():
    B.yard(3, 3)
    for k in range(9): B.box(.4, .9 + k * .2, 2.5, 1.08 + k * .2, 2.6, 4, 'plank')
    # nha xuong lon khung go, lung da
    block(.3, .24, 2.1, .6, 62)
    block(.3, .6, .6, 1.5, 40)
    for u in (.34, 1.2, 2.06):
        B.beam((u, 1.72, 0), (u, 1.72, 66), 5.5); B.beam((u, .62, 62), (u, 1.72, 66), 4)
    B.beam((.3, 1.72, 66), (2.1, 1.72, 66), 5)
    for u, d in ((.34, 1), (1.2, 1), (1.2, -1), (2.06, -1)): B.beam((u, 1.72, 46), (u + .26 * d, 1.72, 66), 3)
    roof(.3, .24, 2.1, 1.72, 66, 108, 'u', 'timber')
    B.banner('v', 1.76, .6, 22, .17, 32)
    # can truc treo sung than cong
    B.beam((2.5, 1.5, 0), (2.5, 1.5, 100), 6, 'wood'); B.beam((2.5, 1.5, 100), (1.65, 2.2, 96), 4.6, 'wood'); B.beam((2.5, 1.5, 70), (2.1, 1.84, 97), 3)
    for du in (-.14, .14): B.beam((1.72, 2.14, 96), (1.72 + du, 2.14, 52), 1.1, 'sack')
    tube(1.28, 2.14, 2.2, 47, 6.2, 'iron')
    for u in (1.3, 1.52, 1.9, 2.12): tube(u - .025, u + .025, 2.2, 47, 7.4, 'gold' if u > 2 else 'iron')
    tube(2.14, 2.17, 2.2, 47, 4.2, 'dark'); tube(1.22, 1.28, 2.2, 47, 3, 'iron')
    # banh xe, ban tho, thung
    B.wheel('v', 1.86, .86, 18, 17, 10, 3.4, 'wood'); B.wheel('u', 2.62, 2.1, 14, 13, 8, 3.2, 'wood')
    B.box(1.35, 2.5, 2.35, 2.74, 10, 14, 'plank')
    for u in (1.4, 2.3): B.beam((u, 2.62, 0), (u, 2.62, 10), 3.4)
    B.log(.35, 2.32, 1.2, 5); B.log(.35, 2.48, 1.2, 5); B.log(.35, 2.4, 1.2, 11)
    B.barrel(.4, 1.8); B.barrel(.58, 1.9); B.crate(.45, 2.72, .12, 0, 10); B.crate(.75, 2.74, .09, 0, 8)
    for u, v in ((2.62, 2.5), (2.75, 2.66), (2.5, 2.72)): B.cyl(u, v, .09, 1.5, 10, 'iron', 8)
    B.flag(.45, .42, 88, 26)


def FRBS():
    B.yard(2, 2)
    block(.16, .16, 1.5, .5, 36)
    block(.16, .5, .46, 1.2, 30)
    for u in (.52, 1.5):
        B.beam((u, 1.28, 0), (u, 1.28, 34), 4); B.beam((u, .5, 36), (u, 1.28, 34), 3)
    B.beam((.46, 1.28, 34), (1.52, 1.28, 34), 3.4)
    roof(.16, .16, 1.52, 1.28, 36, 66, 'u', 'timber')
    # hai ong khoi da
    for u in (.46, .9): B.box(u - .14, .22, u + .14, .5, 30, 96, 'fstone'); B.box(u - .17, .19, u + .17, .53, 96, 101, 'fcap'); B.box(u - .08, .28, u + .08, .44, 101, 103, 'dark')
    # lo ren chay do
    B.box(.62, .5, 1.22, .86, 0, 20, 'fstone2'); B.arch('v', .86, .92, 2, .4, 20, 'fstone', 'dark'); B.panel('v', .86, .8, 1.04, 3, 14, 'fire', .07)
    B.awning('v', 1.28, .16, .84, 30, .34, 8)
    # de, thung toi, da mai
    B.box(1.12, 1.52, 1.28, 1.66, 0, 9, 'timber'); B.box(1.02, 1.5, 1.42, 1.68, 9, 14, 'iron')
    B.cyl(1.62, 1.06, .15, 0, 10, 'wood', 12); B.cyl(1.62, 1.06, .12, 10, 10.6, 'water', 12)
    B.wheel('v', 1.72, .38, 12, 10, 8, 3, 'stone2'); B.beam((.24, 1.72, 0), (.38, 1.72, 12), 2.4); B.beam((.52, 1.72, 0), (.38, 1.72, 12), 2.4)
    for u in (1.62, 1.72, 1.82): B.beam((u, 1.44, 0), (u + .02, 1.34, 28), 1.6, 'iron'); B.cone(u + .02, 1.34, .03, 28, 34, 'fcap', 5)
    # thap canh than ben trai, gia khien, mong ngua, bang hieu, dong than
    tower(.22, 1.44, .17, 56, 34, True)
    for u in (1.1, 1.34): shield('v', .52, u, 25)
    for s in (.7, .96): shield('u', 1.5, s, 22, 5)
    for k in range(4): disc('u', .46, .6 + k * .13, 24, 2.6, 'iron', .04); disc('u', .46, .6 + k * .13, 24, 1.3, 'dark', .055)
    B.beam((1.86, .62, 0), (1.86, .62, 40), 2.8, 'timber'); B.beam((1.86, .62, 38), (1.86, .9, 38), 2, 'timber')
    B.box(1.845, .68, 1.875, .88, 22, 34, 'shutter'); B.box(1.876, .72, 1.884, .84, 26, 30, 'gold')
    for _ in range(26):
        rng = random.Random(_ * 13 + 5)
        u, v = 1.7 + rng.uniform(-.14, .14), .28 + rng.uniform(-.12, .12)
        B.cone(u, v, rng.uniform(.04, .07), 1, rng.uniform(4, 11), 'dark', 5)
    for k in range(9):                                        # tan lua bay len tu lo
        rng = random.Random(k * 7 + 2)
        u, v, z = .92 + rng.uniform(-.14, .14), .92 + rng.uniform(0, .1), 6 + rng.random() * 14
        B.box(u - .008, v - .008, u + .008, v + .008, z, z + 1.4, 'fire')
    ivy('u', 1.5, .3, 30)


def FRUN():
    B.yard(3, 3)
    # gian giua kieu nha tho: dau hoi quay ra truoc
    block(.4, .3, 1.5, 2.2, 66)
    roof(.4, .3, 1.5, 2.2, 69, 120, 'v')
    # mat tien cao voi cua so hoa hong
    block(.52, 2.06, 1.38, 2.34, 78)
    roof(.52, 2.0, 1.38, 2.34, 81, 128, 'v', over=.04)
    disc('v', 2.34, .95, 58, 15, 'fcap', .04); disc('v', 2.34, .95, 58, 12, 'glass', .06)
    for i in range(6):
        a = math.pi * i / 6; du, dz = 12 / B.L * math.cos(a), 12 * math.sin(a)
        B.beam(B.F('v', 2.34, .95 - du, .08) + (58 - dz,), B.F('v', 2.34, .95 + du, .08) + (58 + dz,), 1.1, 'fcap')
    B.arch('v', 2.34, .95, 0, .34, 32, 'fcap', 'timber'); B.steps(.74, 1.16, 2.36)
    for u in (.46, 1.44):
        B.box(u - .09, 2.18, u + .09, 2.42, 0, 96, 'fstone'); B.box(u - .11, 2.16, u + .11, 2.44, 96, 99, 'fcap'); pinnacle(u, 2.3, 99, 40, .13)
        B.banner('v', 2.42, u, 30, .11, 30)
    for s in (.6, 1.0, 1.4, 1.8):
        B.arch('u', 1.5, s, 20, .16, 34, 'fcap', 'glass')
        B.box(1.5, s + .14, 1.66, s + .24, 0, 52, 'fstone2'); pinnacle(1.6, s + .19, 52, 26)
    # thap chuong sau
    block(1.5, .24, 2.06, .8, 108)
    for face, plane, s in (('v', .8, 1.78), ('u', 2.06, .52)): B.arch(face, plane, s, 74, .2, 24, 'fcap', 'dark')
    B.cone(1.78, .52, .42, 111, 168, 'froof', 8); B.cyl(1.78, .52, .025, 164, 178, 'gold', 6)
    for u, v in ((1.5, .24), (2.06, .24), (2.06, .8), (1.5, .8)): pinnacle(u, v, 111, 28)
    # hanh lang cot va vuon trong
    block(2.4, .9, 2.82, 2.5, 30)
    roof(2.4, .9, 2.82, 2.5, 33, 50, 'v')
    block(1.66, 2.3, 2.4, 2.66, 26); roof(1.66, 2.3, 2.4, 2.66, 29, 44, 'u')
    for u in (1.82, 2.04, 2.26): B.arch('v', 2.66, u, 0, .14, 20, 'fcap', 'dark')
    for s in (1.15, 1.48, 1.81, 2.14): B.arch('u', 2.82, s, 0, .18, 22, 'fcap', 'dark')
    B.box(1.72, 1.3, 2.3, 2.18, 1.5, 4, 'soil')
    for u, v in ((1.86, 1.5), (2.14, 1.74), (1.9, 2.0)): B.cone(u, v, .14, 3, 22, 'moss', 8)


def FRWT():
    B.yard(1, 1)
    B.cyl(.5, .5, .4, 0, 10, 'fstone2', 16, .37)
    B.cyl(.5, .5, .31, 10, 70, 'fstone', 16, .28)
    B.cyl(.5, .5, .34, 40, 43, 'fcap', 16); B.cyl(.5, .5, .36, 70, 76, 'fcap', 16)
    B.arch('v', .81, .5, 0, .22, 19, 'fcap', 'timber'); B.banner('v', .8, .5, 30, .17, 30)
    B.window('u', .79, .5, 20, .06, 11, 'fcap'); B.window('u', .79, .5, 50, .06, 11, 'fcap')
    B.cyl(.5, .5, .44, 76, 80, 'timber', 16); B.cyl(.5, .5, .2, 80, 102, 'dark', 12)
    for i in range(12):
        a = 2 * math.pi * i / 12; cu, cv = .5 + .4 * math.cos(a), .5 + .4 * math.sin(a)
        B.beam((cu, cv, 80), (cu, cv, 104), 2.6, 'wood')
        b = 2 * math.pi * (i + 1) / 12; du, dv = .5 + .4 * math.cos(b), .5 + .4 * math.sin(b)
        B.beam((cu, cv, 90), (du, dv, 90), 2.2, 'wood'); B.beam((cu, cv, 80), (du, dv, 90), 1.4, 'wood')
    B.cyl(.5, .5, .46, 102, 105, 'timber', 16)
    roof_cone(.5, .5, .52, 106, 38, 20)
    ivy('v', .79, .36, 36)
    B.flag(.5, .5, 151, 16)


def FRCA(manned=False):
    B.yard(4, 4)
    # thap sau va tuong thanh
    tower(.65, .65, .42, 96, 54); tower(3.3, .65, .42, 96, 54)
    block(.65, .5, 3.3, .82, 48); block(.5, .65, .82, 3.3, 48)
    B.merlons_box(.72, .52, 3.22, .8, 51, 'fstone'); B.merlons_box(.52, .72, .8, 3.22, 51, 'fstone')
    # thap chinh mai doc
    block(1.2, 1.0, 2.6, 2.2, 104)
    roof(1.2, 1.0, 2.6, 2.2, 107, 156, 'u')
    for u, v in ((1.2, 1.0), (2.6, 1.0), (1.2, 2.2), (2.6, 2.2)):
        B.cyl(u, v, .14, 90, 122, 'fstone', 12); B.cyl(u, v, .17, 120, 124, 'fcap', 12); B.cone(u, v, .2, 124, 160, 'team', 12); B.cyl(u, v, .02, 158, 168, 'gold', 6)
    for u in (1.55, 1.9, 2.25): B.window('v', 2.2, u, 70, .11, 18, 'fcap')
    for s in (1.35, 1.75): B.window('u', 2.6, s, 70, .11, 18, 'fcap')
    dormer(1.9, 2.18, 108, .13)
    B.chimney(1.5, 1.2, 130, 168, .09); B.flag(1.9, 1.6, 156, 24)
    # tuong truoc va cong
    block(.65, 3.15, 3.3, 3.45, 46); block(3.15, .65, 3.45, 3.3, 46)
    B.merlons_box(.72, 3.17, 3.22, 3.43, 49, 'fstone'); B.merlons_box(3.17, .72, 3.43, 3.22, 49, 'fstone')
    tower(.65, 3.3, .4, 78, 46); tower(3.3, 3.3, .4, 78, 46)
    block(1.5, 3.2, 2.5, 3.62, 70); B.merlons_box(1.52, 3.22, 2.48, 3.6, 73, 'fstone')
    for u in (1.46, 2.54):
        B.cyl(u, 3.52, .2, 0, 82, 'fstone', 14); B.cyl(u, 3.52, .23, 80, 85, 'fcap', 14); B.cone(u, 3.52, .27, 85, 118, 'team', 14); B.cyl(u, 3.52, .02, 116, 126, 'gold', 6)
    B.arch('v', 3.62, 2.0, 0, .52, 40, 'fcap', 'dark'); bars('v', 3.62, 2.0, .52, 38)
    B.banner('v', 3.62, 1.72, 34, .13, 32); B.banner('v', 3.62, 2.28, 34, .13, 32)
    slots = [('v', 3.45, s) for s in (1.04, 1.24, 2.76, 2.98)] + [('u', 3.45, s) for s in (1.3, 1.7, 2.3, 2.7)]
    for face, plane, s in slots:
        B.panel(face, plane, s - .06, s + .06, 20, 36, 'dark')
        if manned:                                            # linh don tru trong o ban
            B.panel(face, plane, s - .035, s + .035, 22, 29, 'team', .05); B.panel(face, plane, s - .03, s + .03, 29, 34, 'fcap', .055)
    if manned:
        for u in (1.0, 1.35, 2.75): B.cyl(u, 3.3, .08, 52, 62, 'team', 8); B.cyl(u, 3.3, .055, 62, 68, 'iron', 8)
        for s in (1.2, 1.9, 2.6): B.cyl(3.3, s, .08, 52, 62, 'team', 8); B.cyl(3.3, s, .055, 62, 68, 'iron', 8)


SITES = dict(FRTC=(FRTC, 3, 3, 184), FRST=(FRST, 3, 3, 92), FRLM=(FRLM, 2, 2, 96), FRWH=(FRWH, 3, 3, 126), FRBR=(FRBR, 3, 3, 150),
             FRBS=(FRBS, 2, 2, 112), FRSW=(FRSW, 3, 3, 130), FRUN=(FRUN, 3, 3, 184), FRWT=(FRWT, 1, 1, 170), FRCA=(FRCA, 4, 4, 190))
B.SITES.update(SITES)
B.GARRISON.add('FRCA')


def main(argv):
    names = [a for a in argv[2:] if a != '--quick'] or list(SITES)
    B.main(argv[:2] + names + (['--quick'] if '--quick' in argv else []))


if __name__ == '__main__': main(sys.argv[1:])
