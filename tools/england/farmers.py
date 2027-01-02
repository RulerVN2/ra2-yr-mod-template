"""Dan nong Anh (ENSB), Phap (FRPE): SHP xe 32 huong, 32 khung dung + 32x8 khung di.

Chay: python tools/england/farmers.py <unittem.pal> <thu muc> [ensb frpe] [--quick]
"""
import math, os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..'))
import numpy as np
import units as U
from units import V
from make_hud_xoviet import ghi_shp

SIZE = 112


def sheaf(b, base, height, r):
    """bo lua buoc giua"""
    for i in range(9):
        a = i * 2 * math.pi / 8
        off = V(math.cos(a), math.sin(a), 0) * (r if i < 8 else 0)
        b.tube(base + off * .45, base + off + V(0, 0, height), .55, .45, 'shaft', n=5)
        b.ball(base + off + V(0, 0, height + .8), .9, .9, 1.5, 'brass', n=6)
    b.ball(base + V(0, 0, height * .35), r * .75, r * .75, .8, 'leather', n=8)


def farmer(code, phase, b):
    french = code == 'frpe'
    j = U.skeleton(phase, lean=.2 if phase is None else .24)
    c, p, h = j['chest'], j['pelvis'], j['head']
    U.legs_mesh(b, j, hose='leather' if french else 'hose')
    coat = 'team' if french else 'white'
    U.torso(b, j, coat, skirt=coat if french else 'tan', belt='leather')
    if french:
        b.box(c + V(3.5, 0, -4.4), .8, 4.4, 7.0, 'white')                       # tap de
        b.ball(j['neck'] + V(0, 0, -.2), 2.6, 3.0, 1.2, 'white', n=8)          # khan co
        U.face(b, j)
        b.tube(h + V(0, 0, 1.5), h + V(0, 0, 2.3), 5.8, 5.2, 'shaft', n=14)     # non rom
        b.ball(h + V(0, 0, 3.0), 3.1, 3.1, 2.5, 'shaft')
        b.tube(h + V(0, 0, 2.3), h + V(0, 0, 3.1), 3.2, 3.2, 'team', n=10, caps=False)
    else:
        b.limb(j['shL'], j['shR'], 2.4, 2.4, 'team')                            # ao choang vai
        b.box(c + V(3.5, 0, -2.2), .6, 3.2, 5.0, 'team')
        U.face(b, j)
        b.ball(h + V(-1.0, 0, 1.1), 3.7, 3.7, 3.3, 'team')                      # mu trum
        b.limb(h + V(-2.8, 0, 1.0), h + V(-6.0, 0, -2.0), 2.3, .5, 'team')
        b.ball(h + V(1.7, 0, -2.0), 1.6, 2.0, 1.5, 'leather', n=8)              # rau
    # gui tre nho, day lua tren lung (nho de con thay ao mau phe)
    q = c + V(-5.0, 0, -1.6)
    b.tube(q + V(0, 0, -2.8), q + V(0, 0, 2.4), 2.0, 2.9, 'leather', n=10)
    b.tube(q + V(0, 0, 2.0), q + V(0, 0, 2.8), 3.0, 3.0, 'shaft', n=10, caps=False)
    for f, l in ((0, 0), (-.8, 1.4), (-.8, -1.4)):
        sheaf(b, q + V(f, l, 2.4), 3.0, .6)
    # tay phai vac cuoc tren vai, tay trai vung theo nhip
    swing = 0 if phase is None else math.sin(phase) * 3.0
    R = c + V(4.4, -4.6, -1.4)
    L = c + V(1.0 + swing, 5.4, -5.4)
    U.arm(b, j, 'L', L, coat if not french else 'white', 'skin')
    U.arm(b, j, 'R', R, coat if not french else 'white', 'skin')
    U.pickaxe(b, R, 118)


def build(code, pal, out, tmp, quick):
    R = U.Renderer(SIZE, SIZE, pal, tmp)
    todo = [(f, 0) for f in range(32)] + [(f, k + 1) for f in range(32) for k in range(8)]
    if quick: todo = [(f, 0) for f in (0, 4, 8, 12, 16, 20, 24, 28)] + [(24, 3), (24, 7)]
    bodies, shadows = [], []
    for face_, k in todo:
        U.clear()
        b = U.Body(-2 * math.pi * face_ / 32)          # game danh so huong THEO chieu kim dong ho
        b.size, b.fat = U.INF_SIZE * 1.04, U.INF_FAT
        farmer(code, None if not k else 2 * math.pi * (k - 1) / 8, b)
        body, sh = R.frame(); bodies.append(body); shadows.append(sh)
    open(f'{out}/{code}.shp', 'wb').write(ghi_shp(bodies + shadows))
    clipped = any(f[0].any() or f[-1].any() or f[:, 0].any() or f[:, -1].any() for f in bodies)
    ys, _ = np.nonzero(bodies[0])
    print(f'{code}: {len(bodies)} khung, cao {ys.max() - ys.min() + 1}{" (CHAM VIEN KHUNG)" if clipped else ""}', flush=True)


def main(argv):
    quick = '--quick' in argv; argv = [a for a in argv if a != '--quick']
    if len(argv) < 2: raise SystemExit(__doc__)
    pal, out = argv[0], argv[1]; os.makedirs(out, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        for code in argv[2:] or ('ensb', 'frpe'):
            build(code, pal, out, tmp, quick)


if __name__ == '__main__': main(sys.argv[1:])
