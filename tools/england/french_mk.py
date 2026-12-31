"""Canh xay cho cong trinh Phap, cat tu chinh hinh ve: nen dat -> tuong mo dan tu chan len trong gian giao.

Chay: python tools/england/french_mk.py [thu muc]     (mac dinh assets/frbuild; ghi <ten>mk.shp canh <ten>.shp)
"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import numpy as np
from make_hud_xoviet import doc_shp, ghi_shp

N = 25
NAMES = 'frtc frlm frwh frbr frst frbs frsw frun frwt frca'.split()


def nearest(pal, rgb):
    d = ((pal[32:240].astype(int) - rgb) ** 2).sum(1)
    return 32 + int(d.argmin())


def build(folder, name, pal):
    W, H, f = doc_shp(open(os.path.join(folder, name + '.shp'), 'rb').read())
    body, shadow = f[0], f[len(f) // 2]
    ys, xs = np.nonzero(body)
    y0, y1, x0, x1 = ys.min(), ys.max(), xs.min(), xs.max()
    cx = (x0 + x1) / 2
    yy, xx = np.mgrid[0:H, 0:W]
    slope = np.abs(xx - cx) * .25                              # duong cat nghieng theo luoi dang truc
    dirt, dirt2 = nearest(pal, (134, 106, 72)), nearest(pal, (104, 82, 56))
    wood, plank = nearest(pal, (112, 76, 44)), nearest(pal, (170, 128, 76))
    # nen dat: phan duoi cua hinh, khong vuot qua nua chieu rong lam chieu cao
    ground = (shadow > 0) & (yy > y1 - (x1 - x0) * .42)
    body_f, shadow_f = [], []
    for i in range(N):
        p = i / (N - 1)
        out = np.zeros_like(body)
        plate = ground & (yy > y1 - (x1 - x0) * .42 * min(1, (i + 1) / 5))
        out[plate] = dirt
        out[plate & ((xx * 3 + yy * 7) % 11 < 3)] = dirt2
        rise = max(0.0, (p - .12) / .88)
        level = y1 + 2 - rise * (y1 - y0 + (x1 - x0) * .25 + 2) + slope
        on = (body > 0) & (yy >= level)
        out[on] = body[on]
        if 0 < i < N - 1:
            top = np.maximum(level - 12, y0 - 4)
            for x in range(x0 + 4, x1 - 2, 19):              # cot gian giao
                col = np.where(body[:, x] > 0)[0]
                if not len(col): continue
                foot = col.max()
                head = int(max(top[0, x], col.min() - 6))
                if head < foot: out[head:foot, x:x + 2] = wood
            if rise > 0:
                for k, m in ((0, plank), (2, wood), (22, plank)):
                    line = (level + k).astype(int)
                    for x in range(x0 + 4, x1 - 3):
                        y = line[0, x]
                        if 1 <= y < H - 1 and body[y, x] > 0: out[y:y + 2, x] = m
        body_f.append(out)
        sh = np.where((yy >= y1 - (y1 - y0) * max(.25, rise)) & (p > .1), shadow, 0).astype(shadow.dtype)
        shadow_f.append(sh)
    body_f[-1] = body.copy(); shadow_f[-1] = shadow.copy()
    open(os.path.join(folder, name + 'mk.shp'), 'wb').write(ghi_shp(body_f + shadow_f))
    return W, H


if __name__ == '__main__':
    folder = sys.argv[1] if len(sys.argv) > 1 else 'assets/frbuild'
    pal = np.frombuffer(open(os.path.join(folder, 'fbltem.pal'), 'rb').read(), np.uint8).reshape(256, 3).astype(int) * 4
    for n in NAMES: print(n, '%dx%d' % build(folder, n, pal))
