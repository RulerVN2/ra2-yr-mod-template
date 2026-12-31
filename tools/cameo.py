"""Anh bat ky -> cameo PCX 60x48, 256 mau, co dai ten (chu 5 diem anh, lay tu ra2-yr-mod).
Chay: python tools/cameo.py <anh> <ra.pcx> "TEN"
Anh duoc cat giua theo ti le 5:4. Ten chi gom A-Z va dau cach, rong toi da 58 diem anh.
"""
import sys
import numpy as np
from PIL import Image

G = dict(A='0110,1001,1111,1001,1001', B='1110,1001,1110,1001,1110', C='0111,1000,1000,1000,0111', D='1110,1001,1001,1001,1110',
         E='111,100,110,100,111', F='111,100,110,100,100', G='0111,1000,1011,1001,0111', H='1001,1001,1111,1001,1001', I='1,1,1,1,1',
         J='001,001,001,101,010', K='1001,1010,1100,1010,1001', L='100,100,100,100,111', M='10001,11011,10101,10001,10001',
         N='1001,1101,1011,1001,1001', O='0110,1001,1001,1001,0110', P='1110,1001,1110,1000,1000', Q='0110,1001,1001,1010,0101',
         R='1110,1001,1110,1010,1001', S='0111,1000,0110,0001,1110', T='111,010,010,010,010', U='1001,1001,1001,1001,0110',
         V='101,101,101,101,010', W='10001,10001,10101,10101,01010', X='10001,01010,00100,01010,10001', Y='101,101,010,010,010',
         Z='1111,0001,0110,1000,1111')
BAND = np.array((74, 76, 82), np.float32)


def band(a, dark=.66):
    for j in range(36, 48):
        k = np.clip((j - 35.5) / 5, 0, 1); a[j] = a[j] * (1 - dark * k) + BAND * dark * k


def label(a, s):
    bad = sorted({c for c in s if c != ' ' and c not in G})
    if bad: raise SystemExit('Ky tu khong co trong font: ' + ''.join(bad))
    w = sum(len(G[c].split(',')[0]) + 1 if c != ' ' else 3 for c in s) - 1
    if not 0 < w <= 58: raise SystemExit(f'Ten rong {w} diem anh, can tu 1 den 58')
    px = (60 - w) // 2; P = []
    for c in s:
        if c == ' ': px += 3; continue
        g = G[c].split(',')
        P += [(41 + j, px + i, j) for j, l in enumerate(g) for i, b in enumerate(l) if b == '1']; px += len(g[0]) + 1
    for j, i, _ in P: a[j + 1, i] = a[j + 1, min(59, i + 1)] = a[j, min(59, i + 1)] = (6, 7, 12)
    for j, i, r in P: a[j, i] = (255, 252, 246, 232, 214)[r]


def make(src, out, name):
    im = Image.open(src).convert('RGB'); w, h = im.size
    cw, ch = min(w, h * 5 // 4), min(h, w * 4 // 5)
    x, y = (w - cw) // 2, (h - ch) // 2
    a = np.array(im.crop((x, y, x + cw, y + ch)).resize((60, 48), Image.LANCZOS), np.float32)
    band(a); label(a, name.upper())
    for j, i in ((0, 0), (0, 1), (1, 0), (0, 59), (0, 58), (1, 59), (47, 0), (47, 59), (46, 0), (46, 59), (47, 1), (47, 58)): a[j, i] = 0
    Image.fromarray(a.clip(0, 255).astype(np.uint8)).quantize(255, method=Image.MEDIANCUT, dither=0).save(out)


if __name__ == '__main__':
    if len(sys.argv) != 4: raise SystemExit(__doc__)
    make(*sys.argv[1:])
