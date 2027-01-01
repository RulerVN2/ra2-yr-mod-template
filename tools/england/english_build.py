"""Nang cap cong trinh Anh: giu bo cuc trong build.py, thay vat lieu, nen, cua so, thap, co.

Chay: python tools/england/english_build.py <unittem.pal> <thu muc ra> [TEN ...] [--quick]
Phong cach: tuong khung go Tudor, mai ngoi nau, thap Norman co rang, co su tu — khac han nha Phap.
"""
import math, os, random, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import french_build as FR                      # nap xong la co nen dat, cua so, nang am, bang mau cua nha Phap
B = FR.B

B.STYLE.update(
    stone=((186, 176, 156), (128, 118, 100), (8, 4.5), .62), stone2=((142, 132, 114), (88, 80, 66), (9, 5), .6),
    plaster=((236, 222, 184), None, None, .22), timber=((74, 46, 26), None, None, .35),
    slate=((118, 64, 52), None, None, .22), slate2=((100, 54, 46), None, None, .22), slate3=((130, 72, 56), None, None, .2),
    lead=((86, 98, 114), None, None, .15), lead2=((108, 120, 136), None, None, .15),
    thatch=((196, 156, 82), (112, 82, 38), (2, 9), .65))
B.TILES['slate'] = ('slate', 'slate', 'slate', 'slate', 'slate2', 'slate2', 'slate3', 'slate')


def lion(face, plane, s, c, w):
    """su tu vang gian luoc: than dung, dau, hai chan, duoi"""
    at = lambda a, z: B.F(face, plane, a, .085) + (z,)
    for p, q, t in (((-.10, -2.6), (.08, 1.4), 2.0), ((.08, 1.4), (.14, 3.4), 2.3), ((.04, 0), (.28, 1.2), 1.1),
                    ((-.04, -1), (.22, -1.4), 1.1), ((-.10, -2.6), (-.24, .2), .9), ((-.24, .2), (-.14, 2.2), .9)):
        B.beam(at(s + p[0] * w * 2, c + p[1]), at(s + q[0] * w * 2, c + q[1]), t, 'gold')


def banner(face, plane, s, z, w=.17, h=18):
    at = lambda a, zz, d=.07: B.F(face, plane, a, d) + (zz,)
    pts = [(s - w / 2, z + h), (s + w / 2, z + h), (s + w / 2, z + 3), (s, z), (s - w / 2, z + 3)]
    B.prism([B.F(face, plane, a, .04) + (b,) for a, b in pts], [B.F(face, plane, a, .066) + (b,) for a, b in pts], 'team')
    B.beam(at(s - w / 2 - .025, z + h + .6), at(s + w / 2 + .025, z + h + .6), 1.8, 'gold')
    for a, b in zip(pts[1:], pts[2:] + pts[:1]): B.beam(at(*a), at(*b), .8, 'gold')
    for k in ((.6,) if h < 24 else (.7, .36)): lion(face, plane, s, z + h * k, w)


def merlons_top(u, v, r, z):
    """dinh thap: go mai do ra, rang cua"""
    for i in range(14):
        a = 2 * math.pi * i / 14; c, s_ = math.cos(a), math.sin(a)
        B.beam((u + (r - .01) * c, v + (r - .01) * s_, z - 7), (u + (r + .07) * c, v + (r + .07) * s_, z), 2.6, 'fcap')
    B.merlons_ring(u, v, r + .08, z, 10)


def turret(u, v, r, h, rh, arrows=True, banner_flag=True):
    """thap Norman: than tron chan loe, dinh co rang, chop thap mau phe lui vao trong"""
    B.cyl(u, v, r + .06, 0, 7, 'stone2', 16); B.cyl(u, v, r, 7, h, 'stone', 16)
    for z in (h * .52, h - 9): B.cyl(u, v, r + .022, z, z + 2.4, 'fcap', 16)
    merlons_top(u, v, r, h)
    B.cyl(u, v, r * .74, h + 3, h + 11, 'stone', 12)
    FR.roof_cone(u, v, r * .92, h + 11, rh * .72)
    for face, plane, s in (('v', v + r - .005, u), ('u', u + r - .005, v)):
        B.window(face, plane, s, h * .64, .07, 10, 'fcap')
        if arrows: B.panel(face, plane, s - .018, s + .018, h * .24, h * .24 + 11, 'dark', .03)
    if r >= .24: FR.ivy('v', v + r - .02, u - r * .45, h * .5, 3)
    if banner_flag: B.flag(u, v, h + 9 + rh * .72, 18)


def house(u0, v0, u1, v1, base, wall, ridge, axis='u', roof='slate', stone='stone', body='plaster'):
    _house(u0, v0, u1, v1, base, wall, ridge, axis, roof, stone, body)
    FR.quoins(u0 + .02, v1, 0, base)
    rng = random.Random(int(u0 * 131 + v1 * 57))
    for u in (u0 + .1, u1 - .12):
        if rng.random() < .6: FR.ivy('v', v1, u, base + (wall - base) * .45, 5)
    if axis == 'u' and u1 - u0 > 1 and ridge - wall >= 28:             # cua so mai tren doc mai phia truoc
        vm, vf = (v0 + v1) / 2, v1 - (v1 - v0) * .16
        for u in (u0 + (u1 - u0) * .27, u0 + (u1 - u0) * .73):
            z = wall + (ridge - wall) * .16
            B.box(u - .11, vm, u + .11, vf, z, z + 12, body)
            B.window('v', vf, u, z + 2, .09, 7)
            B.gable(u - .11, vm, u + .11, vf, z + 12, z + 23, 'v', roof, body, .04, False)


def chimney(u, v, z0, z1, s=.1):
    """ong khoi gach Tudor: chan da, than gach nung, hai mieng"""
    mid = z0 + (z1 - z0) * .45
    B.box(u - s, v - s, u + s, v + s, z0, mid, 'stone2')
    B.box(u - s * .8, v - s * .8, u + s * .8, v + s * .8, mid, z1, 'brick')
    B.box(u - s - .02, v - s - .02, u + s + .02, v + s + .02, z1, z1 + 2.5, 'fcap')
    for k in (-.5, .5): B.cyl(u + k * s, v, s * .34, z1 + 2.5, z1 + 8, 'brick', 8)


_cone = B.cone
def cone(u, v, r, z0, z1, mat, n=14, turn=0):
    if n >= 12 and mat in ('slate', 'slate2'):           # chop tron lop chi xam, tuong phan voi mai ngoi do
        mat = 'lead' if mat == 'slate' else 'lead2'
    return _cone(u, v, r, z0, z1, mat, n, turn)


B.cone = cone
B.STYLE['brick'] = ((164, 82, 58), (96, 58, 44), (4, 2.4), .3)
_house = B.house
B.banner, B.turret, B.house, B.chimney = banner, turret, house, chimney


def main(argv):
    names = [a for a in argv[2:] if a != '--quick'] or [n for n in B.SITES if n.startswith('EN') and n != 'ENFM']
    B.main(argv[:2] + names + (['--quick'] if '--quick' in argv else []))


if __name__ == '__main__': main(sys.argv[1:])
