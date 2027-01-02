"""Tuong da cua Anh (ENWL) va Phap (FRWL).

Chay: python tools/england/walls.py <unittem.pal> <thu muc ra> [--quick]

SHP theo chuan tuong YR: 78x70, 16 kieu noi (bit 1=dong bac, 2=dong nam, 4=tay nam, 8=tay bac)
x 3 muc hong = 48 khung + 48 bong. Kem cameo 60x48 dung tu chinh model.
"""
import importlib.util, os, sys, tempfile
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.dirname(HERE))
import build as B
from make_hud_xoviet import ghi_shp

W, H = 78, 70
ARMS = {1: (0, -1), 2: (1, 0), 4: (0, 1), 8: (-1, 0)}          # huong (u, v) cua tung bit
B.STYLE.update(
    wallEN=((170, 158, 136), (60, 52, 42), (7, 4.5), .55), capEN=((196, 188, 168), None, None, .35),
    wallFR=((214, 200, 166), (112, 96, 70), (9, 5), .35), capFR=((232, 224, 200), None, None, .2))


def arm(du, dv, t, z0, z1, mat, a=0., b=.5):
    """khoi chay tu tam o ra canh theo huong (du, dv), day 2t"""
    p0, p1 = (.5 + du * a, .5 + dv * a), (.5 + du * b, .5 + dv * b)
    u0, u1 = sorted((p0[0], p1[0])); v0, v1 = sorted((p0[1], p1[1]))
    B.box(u0 - (t if dv else 0), v0 - (t if du else 0), u1 + (t if dv else 0), v1 + (t if du else 0), z0, z1, mat)


def teeth(du, dv, t, z, mat, skip):
    """rang chau mai doc hai mep cua mot canh tuong"""
    for i, s in enumerate((.25, .43)):
        for side in (-1, 1):
            if (i + side) % 2 == 0 and skip: continue
            u = .5 + du * s + (side * (t - .035) if dv else 0)
            v = .5 + dv * s + (side * (t - .035) if du else 0)
            B.box(u - .045, v - .045, u + .045, v + .045, z, z + 5, mat)


def england(mask, dmg):
    top = (19, 19, 12)[dmg]
    for bit, (du, dv) in ARMS.items():
        if not mask & bit: continue
        arm(du, dv, .15, 0, 3, 'stone2')                       # chan tuong loe
        arm(du, dv, .12, 3, top, 'wallEN')
        if dmg < 2:
            arm(du, dv, .14, top, top + 2.5, 'capEN')
            teeth(du, dv, .14, top + 2.5, 'capEN', dmg == 1)
    if mask in (5, 10): return                                  # doan thang: khong co tru
    h = (23, 21, 13)[dmg]
    B.box(.28, .28, .72, .72, 0, 4, 'stone2'); B.box(.31, .31, .69, .69, 4, h, 'wallEN')
    if dmg == 2: return
    B.box(.28, .28, .72, .72, h, h + 3, 'capEN')
    for u in (.31, .69):
        for v in (.31, .69):
            if dmg and u + v < .7: continue
            B.box(u - .055, v - .055, u + .055, v + .055, h + 3, h + 9, 'capEN')
    for face, plane in (('v', .69), ('u', .69)):              # khien mau phe
        B.panel(face, plane, .43, .57, 11, h - 4, 'team', .03)


def france(mask, dmg):
    top = (18, 18, 11)[dmg]
    for bit, (du, dv) in ARMS.items():
        if not mask & bit: continue
        arm(du, dv, .14, 0, 3, 'stone')
        arm(du, dv, .11, 3, top, 'wallFR')
        if dmg < 2:
            arm(du, dv, .15, top - 3, top, 'stone')              # go chia da (machicoulis)
            arm(du, dv, .14, top, top + 3, 'capFR')
            teeth(du, dv, .14, top + 3, 'capFR', dmg == 1)
    if mask in (5, 10): return
    h = (22, 20, 12)[dmg]
    B.cyl(.5, .5, .24, 0, 4, 'stone', 12); B.cyl(.5, .5, .2, 4, h, 'wallFR', 12)
    if dmg == 2: return
    B.cyl(.5, .5, .24, h, h + 4, 'capFR', 12)
    B.cone(.5, .5, .27, h + 4, h + (15 if not dmg else 11), 'team', 12)
    if not dmg: B.beam((.5, .5, h + 14), (.5, .5, h + 20), 1.4, 'gold')


WALLS = dict(ENWL=england, FRWL=france)


def shot(pal, tmp, fn, mask, dmg):
    B.OCCLUDE[0] = True
    sc = B.setup(W, H); fn(mask, dmg)
    if dmg:
        rng = np.random.default_rng(mask * 5 + dmg)
        for _ in range((4, 9)[dmg - 1]):
            u, v, s = rng.uniform(.25, .75), rng.uniform(.25, .75), rng.uniform(.04, .08)
            B.box(u - s, v - s, u + s, v + s, 0, rng.uniform(2, 6), 'stone2')
    rgb, cover, team, sh = B.render_state(sc, tmp)
    sm = B.scorch_map(cover, np.random.default_rng(mask + dmg), dmg * 2) if dmg else None
    return pal.body(rgb, cover, team, sm, crisp=True), B.shadow_frame(sh, cover), rgb, cover


def cameo(pal, tmp, code, fn, out):
    """anh 60x48: hai doan tuong va tru goc tren nen troi, ten o day"""
    spec = importlib.util.spec_from_file_location('ten', os.path.join(os.path.dirname(HERE), 'cameo.py'))
    T = importlib.util.module_from_spec(spec); spec.loader.exec_module(T)
    rgb, cover = shot(pal, tmp, fn, 6, 0)[2:]
    ys, xs = np.nonzero(cover > .5)
    art = Image.fromarray(np.dstack([rgb, cover * 255]).clip(0, 255).astype(np.uint8), 'RGBA').crop((xs.min(), ys.min(), xs.max() + 1, ys.max() + 1))
    art.thumbnail((58, 38), Image.LANCZOS)
    y = np.linspace(0, 1, 48)[:, None, None]
    sky = (np.array((96, 140, 196)) * (1 - y) + np.array((206, 196, 160)) * y)
    bg = Image.fromarray(np.broadcast_to(sky, (48, 60, 3)).astype(np.uint8)).convert('RGBA')
    bg.alpha_composite(art, ((60 - art.width) // 2, max(0, 40 - art.height)))
    a = np.array(bg.convert('RGB'), np.float32)
    T.band(a); T.label(a, 'WALL')
    Image.fromarray(a.clip(0, 255).astype(np.uint8)).quantize(255, method=Image.MEDIANCUT, dither=0).save(f'{out}/{code.lower()}ic.pcx')


def main(argv):
    quick = '--quick' in argv; argv = [a for a in argv if a != '--quick']
    if len(argv) < 2: raise SystemExit(__doc__)
    pal, out = B.Palette(argv[0]), argv[1]; os.makedirs(out, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        for code, fn in WALLS.items():
            bodies, shadows = [], []
            for dmg in range(1 if quick else 3):
                for mask in range(16):
                    body, sh = shot(pal, tmp, fn, mask, dmg)[:2]
                    bodies.append(body); shadows.append(sh)
            open(f'{out}/{code.lower()}.shp', 'wb').write(ghi_shp(bodies + shadows))
            cameo(pal, tmp, code, fn, out)
            print(code, len(bodies), 'khung', flush=True)


if __name__ == '__main__': main(sys.argv[1:])
