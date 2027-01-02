"""Cong thanh cua Anh (ENGA, ENGB) va Phap (FRGA, FRGB). A = mong 3x1, B = mong 1x3.

Chay: python tools/england/gates.py <unittem.pal> <thu muc ra> [MA ...] [--quick]

Bo cuc SHP nhu cong goc (GateStages=9): khung 0..9 mo dan, 10..19 mo dan khi hong, 20 do nat,
roi 21 khung bong. <ma>mk.shp = 20 khung xay + bong.
"""
import importlib.util, math, os, sys, tempfile
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.dirname(HERE))
import build as B
import walls                                                    # dung chung vat lieu da cua tuong
from make_hud_xoviet import ghi_shp

STAGES, TOP = 10, 78
SWAP = [False]                                                  # True: cong chay doc truc v (ban B)
_P = B.P
B.P = lambda u, v, z: _P(v, u, z) if SWAP[0] else _P(u, v, z)
B.STYLE.update(oak=((112, 74, 44), (50, 30, 18), (5, 30), .2))


def leaf(hinge, sign, ang, paint):
    """mot canh cua: xoay quanh ban le o mep thap, mo ra phia truoc"""
    L, T = .92, .05
    du, dv = sign * math.cos(ang), math.sin(ang)
    nu, nv = -dv * T * sign, du * T * sign
    def quad(a, b, z0, z1, mat, t=1.):
        p = [(hinge + du * a + nu * t, .5 + dv * a + nv * t), (hinge + du * b + nu * t, .5 + dv * b + nv * t),
             (hinge + du * b - nu * t, .5 + dv * b - nv * t), (hinge + du * a - nu * t, .5 + dv * a - nv * t)]
        B.prism([(u, v, z0) for u, v in p], [(u, v, z1) for u, v in p], mat)
    quad(0, L, 1, 30, 'oak')
    for k in range(4): quad(L * k / 4 + .06, L * k / 4 + .17, 30, 34 + (2 if k == 3 else 0), 'oak', .8)   # dau van nhon
    for z in (6, 23): quad(0, L, z, z + 2.6, 'iron', 1.25)
    if paint: quad(.02, L - .02, 12, 18, 'team', 1.15)


def tower_en(u0, dmg):
    u1 = u0 + .58
    B.box(u0, .14, u1, .86, 0, 5, 'stone2'); B.box(u0 + .03, .17, u1 - .03, .83, 5, 46, 'wallEN')
    B.box(u0, .14, u1, .86, 46, 50, 'capEN')
    for u in (u0 + .06, u1 - .06):
        for v in (.2, .8):
            if dmg and (u + v) % .3 < .15: continue
            B.box(u - .075, v - .075, u + .075, v + .075, 50, 58, 'capEN')
    c = (u0 + u1) / 2
    B.panel('v', .83, c - .14, c + .14, 16, 38, 'team', .03)
    B.panel('v', .86, c - .03, c + .03, 20, 34, 'gold', .02)
    if not dmg: B.flag(c, .5, 50, 24)


def tower_fr(u0, dmg):
    c = u0 + .3
    B.cyl(c, .5, .36, 0, 5, 'stone', 14); B.cyl(c, .5, .3, 5, 44, 'wallFR', 14)
    B.cyl(c, .5, .36, 44, 50, 'capFR', 14)
    for z in (20, 32): B.box(c - .04, .76, c + .04, .82, z, z + 7, 'dark')
    if dmg:
        B.cone(c, .5, .38, 50, 62, 'team', 14)
    else:
        B.cone(c, .5, .4, 50, 78, 'team', 14); B.beam((c, .5, 76), (c, .5, 86), 1.6, 'gold')


def gate(nation, stage, dmg):
    ang = math.radians(82) * stage / (STAGES - 1)
    for u0 in (0, 2.42): (tower_en if nation == 'EN' else tower_fr)(u0, dmg)
    leaf(.56, 1, ang, nation == 'FR')
    leaf(2.44, -1, ang, nation == 'FR')


def ruin(nation):
    rng = np.random.default_rng(5)
    wall = 'wallEN' if nation == 'EN' else 'wallFR'
    for u0 in (0, 2.42):
        B.box(u0 + .04, .18, u0 + .54, .82, 0, 8, wall); B.box(u0 + .08, .22, u0 + .3, .5, 8, 17, wall)
    for _ in range(26):
        u, v, s = rng.uniform(.1, 2.9), rng.uniform(.2, .8), rng.uniform(.04, .1)
        B.box(u - s, v - s, u + s, v + s, 0, rng.uniform(2, 7), ('stone2', 'oak', 'dark')[rng.integers(3)])


CODES = dict(ENGA=('EN', False), ENGB=('EN', True), FRGA=('FR', False), FRGB=('FR', True))


def size(swap): return (1, 3) if swap else (3, 1)


def scene(code, W, H, stage, dmg, ruined=False):
    nation, swap = CODES[code]
    B.OCCLUDE[0] = True
    SWAP[0] = swap
    sc = B.setup(W, H)
    if ruined: ruin(nation)
    else:
        gate(nation, stage, dmg)
        if dmg:
            rng = np.random.default_rng(3)
            for _ in range(10):
                u, v, s = rng.uniform(.1, 2.9), rng.uniform(.7, .95), rng.uniform(.04, .07)
                B.box(u - s, v - s, u + s, v + s, 0, rng.uniform(2, 6), 'stone2')
    return sc


def cameo(art_rgb, cover, code, out):
    spec = importlib.util.spec_from_file_location('ten', os.path.join(os.path.dirname(HERE), 'cameo.py'))
    T = importlib.util.module_from_spec(spec); spec.loader.exec_module(T)
    ys, xs = np.nonzero(cover > .5)
    art = Image.fromarray(np.dstack([art_rgb, cover * 255]).clip(0, 255).astype(np.uint8), 'RGBA').crop((xs.min(), ys.min(), xs.max() + 1, ys.max() + 1))
    art.thumbnail((58, 40), Image.LANCZOS)
    y = np.linspace(0, 1, 48)[:, None, None]
    sky = np.array((96, 140, 196)) * (1 - y) + np.array((206, 196, 160)) * y
    bg = Image.fromarray(np.broadcast_to(sky, (48, 60, 3)).astype(np.uint8)).convert('RGBA')
    bg.alpha_composite(art, ((60 - art.width) // 2, max(0, 40 - art.height)))
    a = np.array(bg.convert('RGB'), np.float32)
    T.band(a); T.label(a, 'GATE')
    Image.fromarray(a.clip(0, 255).astype(np.uint8)).quantize(255, method=Image.MEDIANCUT, dither=0).save(f'{out}/{code.lower()}ic.pcx')


def build(code, pal, out, tmp, quick):
    n, m = size(CODES[code][1])
    W, H = B.canvas(n, m, TOP + 14)
    bodies, shadows = [], []

    def add(sc, seed=None, amount=0):
        rgb, cover, team, sh = B.render_state(sc, tmp)
        sm = B.scorch_map(cover, np.random.default_rng(seed), amount) if amount else None
        bodies.append(pal.body(rgb, cover, team, sm, crisp=True)); shadows.append(B.shadow_frame(sh, cover))
        return rgb, cover

    first = None
    for dmg in (0, 1):
        for stage in ((0, 9) if quick else range(STAGES)):
            r = add(scene(code, W, H, stage, dmg), 7, 6 * dmg)
            first = first or r
        if quick: break
    if not quick:
        add(scene(code, W, H, 0, 0, ruined=True), 11, 8)
        mk, mks = [], []
        sc = scene(code, W, H, 0, 0)
        for k in range(B.BUILD - 1):
            for c in B.CUTS: c.outputs[0].default_value = (3 + (k + 1) / B.BUILD * (TOP + 14)) * B.ZK
            rgb, cover, team, sh = B.render_state(sc, tmp)
            mk.append(pal.body(rgb, cover, team, crisp=True)); mks.append(B.shadow_frame(sh, cover))
        mk.append(bodies[0]); mks.append(shadows[0])
        open(f'{out}/{code.lower()}mk.shp', 'wb').write(ghi_shp(mk + mks))
    open(f'{out}/{code.lower()}.shp', 'wb').write(ghi_shp(bodies + shadows))
    cameo(*first, code, out)
    print(code, f'{W}x{H}', len(bodies), 'khung', flush=True)


def main(argv):
    quick = '--quick' in argv; argv = [a for a in argv if a != '--quick']
    if len(argv) < 2: raise SystemExit(__doc__)
    pal, out = B.Palette(argv[0]), argv[1]; os.makedirs(out, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        for code in argv[2:] or CODES:
            build(code, pal, out, tmp, quick)


if __name__ == '__main__': main(sys.argv[1:])
