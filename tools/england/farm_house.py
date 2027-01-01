"""Nha nong dan Anh, Phap (ENFH, FRFH), nen 3x3, chuyen tu tranh goc art-goc/farm/nha-nong.png.

Chay: python tools/england/farm_house.py [thu muc]      (mac dinh assets/farm)
Ghi <ten>.shp (nguyen, hu, do nat + 3 bong), <ten>mk.shp (canh xay) va bang mau rieng efh*/ffh*.pal.
"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(HERE, '..'))
sys.path.insert(0, HERE)
import numpy as np
from PIL import Image, ImageFilter
from make_hud_xoviet import ghi_shp
import french_mk

WIDTH = 178                                  # nen 3x3 rong 180
W, H = 260, 224
THEATERS = ('', 'tem', 'sno', 'urb', 'ubn', 'des', 'lun')
# vung trong tranh goc duoc to mau phe (co, mai che, canh cua so)
SITES = dict(
    enfh=(0, 'efh', 'red', [(528, 58, 660, 195), (50, 446, 314, 590)]),
    frfh=(887, 'ffh', 'blue', [(1462, 58, 1600, 212), (1098, 334, 1136, 422), (1178, 338, 1218, 422), (966, 466, 1002, 536)]),
)


def cut(left, boxes, colour):
    """tach nen hong, thu nho, tra ve (rgb, dac, vung mau phe)"""
    src = np.array(Image.open(os.path.join(ROOT, 'art-goc', 'farm', 'nha-nong.png')).convert('RGB'), float)
    r, g, b = src[..., 0], src[..., 1], src[..., 2]
    key = (r > 150) & (b > 110) & (g < 100) & (b > r * .55)
    fringe = (b > g + 30) & (r > g + 40) & (b > r * .6)          # vien hong con sot
    near = np.array(Image.fromarray(key).filter(ImageFilter.MaxFilter(7)))
    alpha = (~key & ~(fringe & near)).astype(float)
    if colour == 'red': hue = (r > 90) & (r > 2.2 * g) & (r > 1.7 * b)
    else: hue = (b > 80) & (b > 1.5 * r) & (b > 1.15 * g)
    mask = np.zeros(alpha.shape, bool)
    for x0, y0, x1, y1 in boxes: mask[y0:y1, x0:x1] = True
    team = (hue & mask) * alpha
    alpha, team, src = alpha[:, left:left + 887], team[:, left:left + 887], src[:, left:left + 887]
    ys, xs = np.nonzero(alpha)
    box = (slice(ys.min(), ys.max() + 1), slice(xs.min(), xs.max() + 1))
    alpha, team, src = alpha[box], team[box], src[box]
    size = (WIDTH, round(alpha.shape[0] * WIDTH / alpha.shape[1]))
    def shrink(a): return np.array(Image.fromarray(a.astype(np.float32), 'F').resize(size, Image.LANCZOS))
    a = np.clip(shrink(alpha), 0, 1)
    rgb = np.dstack([shrink(src[..., i] * alpha) for i in range(3)]) / np.maximum(a, 1e-3)[..., None]
    img = Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8)).filter(ImageFilter.UnsharpMask(radius=.7, percent=70, threshold=1))
    return np.array(img, float), a > .5, shrink(team) > .45 * np.maximum(a, .5)


def palette(pixels, colour):
    """0 trong suot, 1 bong, 16-31 mau phe, 32-255 lay tu chinh hinh"""
    pal = np.zeros((256, 3), int)
    for k in range(16):
        u = 1 - k / 17
        pal[16 + k] = (255 * u, 30 * u, 30 * u) if colour == 'red' else (40 * u, 110 * u, 255 * u)
    strip = Image.fromarray(pixels.astype(np.uint8)[None])
    q = np.array(strip.quantize(224, Image.MEDIANCUT, kmeans=6).getpalette()[:224 * 3]).reshape(-1, 3)
    pal[32:32 + len(q)] = q
    return (pal // 4) * 4


def index(rgb, on, team, pal):
    out = np.zeros(on.shape, np.uint8)
    px = rgb[on]
    d = px[:, None, :] - pal[32:][None]
    out[on] = 32 + ((d ** 2) @ np.array([.30, .45, .25])).argmin(1)
    lum = rgb.max(2)
    t = on & team
    out[t] = np.clip(np.round(31 - (lum[t] - 60) / 195 * 15), 16, 31).astype(np.uint8)
    return out


def noise(shape, cell, seed):
    rng = np.random.default_rng(seed)
    small = Image.fromarray((rng.random((shape[0] // cell + 2, shape[1] // cell + 2)) * 255).astype(np.uint8))
    return np.array(small.resize((shape[1], shape[0]), Image.BICUBIC), float) / 255


def wreck(rgb, on, team, state):
    """1: chay sem, thung mai; 2: do nat, chi con chan tuong"""
    h, w = on.shape; yy, xx = np.mgrid[0:h, 0:w]
    burn = noise(on.shape, 22, 11 + state)
    rough = noise(on.shape, 5, 23 + state)
    dark = np.clip(1.1 - np.clip(burn - .35, 0, 1) * (1.1 if state == 1 else 1.9), .45 if state == 1 else .25, 1)
    c = rgb * dark[..., None]
    on = on.copy(); team = team.copy()
    hole = (burn > (.74 if state == 1 else .55)) & (rough > .45) & (yy < h * .6)
    c[hole] = c[hole] * (.5 if state == 1 else .25)
    if state == 2:
        top = h * .52 + (rough - .5) * 30 + (burn - .5) * 50 + np.abs(xx - w / 2) * .12
        on &= yy > top
        edge = on & (yy < top + 5)
        c[edge] = c[edge] * .4
        c = c * .68 + np.array([12, 9, 7])
        on = joined(on)
        team &= on
    return np.clip(c, 0, 255), on, team


def joined(on):
    """bo cac manh vun lo lung: chi giu phan noi voi day hinh"""
    keep = np.zeros_like(on); todo = [(on.shape[0] - 1 - i, x) for i in range(12) for x in np.nonzero(on[-1 - i])[0]]
    for p in todo: keep[p] = True
    while todo:
        y, x = todo.pop()
        for v, u in ((y - 1, x), (y + 1, x), (y, x - 1), (y, x + 1)):
            if 0 <= v < on.shape[0] and 0 <= u < on.shape[1] and on[v, u] and not keep[v, u]:
                keep[v, u] = True; todo.append((v, u))
    return keep


def place(img):
    out = np.zeros((H, W), np.uint8)
    h, w = img.shape
    y0, x0 = H // 2 + 89 - h, (W - w) // 2                    # day hinh trung dinh duoi nen 3x3
    assert y0 >= 1 and y0 + h < H - 1, (y0, h)
    out[y0:y0 + h, x0:x0 + w] = img
    return out


def shadow(body):
    """do bong ra phia dong nam, chi phan khong bi nha che"""
    out = np.zeros_like(body)
    ys, xs = np.nonzero(body)
    base = ys.max()
    lift = np.maximum(0, base - 45 - ys)                      # bo qua phan san
    sx = np.clip(xs + (lift * .45).astype(int), 0, W - 2)
    sy = np.clip(ys + (lift * .55).astype(int), 0, H - 2)
    for dx in (0, 1):
        out[sy, sx + dx] = 1
        out[sy + 1, sx + dx] = 1
    out[body > 0] = 0
    return out


def main(argv):
    folder = argv[0] if argv else os.path.join(ROOT, 'assets', 'farm')
    for name, (left, prefix, colour, boxes) in SITES.items():
        rgb, on, team = cut(left, boxes, colour)
        pal = palette(rgb[on & ~team], colour)
        bodies = []
        for state in (0, 1, 2):
            c, o, t = (rgb, on, team) if not state else wreck(rgb, on, team, state)
            bodies.append(place(index(c, o, t, pal)))
        open(os.path.join(folder, name + '.shp'), 'wb').write(ghi_shp(bodies + [shadow(b) for b in bodies]))
        raw = (pal // 4).astype(np.uint8).tobytes()
        for th in THEATERS: open(os.path.join(folder, prefix + th + '.pal'), 'wb').write(raw)
        french_mk.build(folder, name, pal)
        print(name, 'hinh %dx%d' % on.shape[::-1])


if __name__ == '__main__': main(sys.argv[1:])
