"""Cameo 60x48 cho cong trinh Anh chua co tranh ve, dung tu chinh mo hinh trong build.py.

Chay: python tools/england/cameo.py [thu muc ra] [TEN ...]   (mac dinh assets/buildings)
"""
import math, os, sys, tempfile
import numpy as np
from PIL import Image, ImageEnhance, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.dirname(HERE)]
import build as B
import bpy, mathutils
import importlib.util

spec = importlib.util.spec_from_file_location('ten_cameo', os.path.join(os.path.dirname(HERE), 'cameo.py'))
chu = importlib.util.module_from_spec(spec); spec.loader.exec_module(chu)

NAMES = dict(ENFM='FARM', ENTC='TOWN CENTER', ENLM='LUMBER MILL', ENWH='WAREHOUSE', ENBR='BARRACKS', ENST='SETTLEMENT',
             ENBS='BLACKSMITH', ENSW='SIEGE SHOP', ENUN='UNIVERSITY', ENGT='GUARD TOWER', ENSH='STRONGHOLD')
W, H = 360, 288


def frame(sc):
    """dua may quay vao sat cong trinh, bo qua mat san"""
    cam = sc.camera; bpy.context.view_layer.update()
    R = cam.matrix_world.to_3x3(); right, up = R.col[0], R.col[1]
    pts = [o.matrix_world @ v.co for o in sc.collection.objects if o.type == 'MESH' for v in o.data.vertices if v.co.z > 4]
    xs = [p.dot(right) for p in pts]; ys = [p.dot(up) for p in pts]
    bw, bh = max(xs) - min(xs), max(ys) - min(ys)
    wide = max(bw * .92, min(bh, bw * 1.6) * 1.36)        # thap cao thi cat bot chan, phan do nam duoi dai ten
    cx = (max(xs) + min(xs)) / 2; cy = max(ys) + wide * .025 - wide * .4
    cam.location += right * (cx - cam.location.dot(right)) + up * (cy - cam.location.dot(up))
    cam.data.ortho_scale = wide


def sky(rng):
    y = np.linspace(0, 1, H)[:, None, None]
    a = np.array((14, 26, 62.)) * (1 - y) + np.array((74, 112, 170.)) * y
    a = np.repeat(a, W, 1)
    cloud = np.zeros((H, W))
    for s, k in ((6, .6), (14, .3), (32, .15)):
        small = Image.fromarray((rng.random((s // 2 + 2, s)) * 255).astype(np.uint8))
        cloud += (np.array(small.resize((W, H), Image.BICUBIC), float) / 255 - .5) * k
    return Image.fromarray(np.clip(a + cloud[..., None] * (90, 100, 120), 0, 255).astype(np.uint8))


def make(name, out, tmp):
    fn = B.SITES[name][0]
    sc = B.setup(W, H); fn(); frame(sc)
    sc.render.resolution_x, sc.render.resolution_y = W, H
    for o in sc.collection.objects:                          # nang am, ro khoi hon trong game
        if o.type == 'LIGHT' and o.data.energy > 2: o.data.energy = 4.6; o.data.color = (1, .86, .66)
    sc.render.filepath = tmp + '/a.png'; bpy.ops.render.render(write_still=True)
    fg = Image.open(tmp + '/a.png').convert('RGBA')
    im = sky(np.random.default_rng(len(name) * 13 + ord(name[2]))); im.paste(fg, (0, 0), fg)
    im = ImageEnhance.Contrast(ImageEnhance.Color(im).enhance(1.15)).enhance(1.15)
    im.resize((120, 96), Image.LANCZOS).filter(ImageFilter.UnsharpMask(1, 90, 2)).save(tmp + '/b.png')
    path = os.path.join(out, name.lower() + 'ic.pcx')
    chu.make(tmp + '/b.png', path, NAMES[name])
    a = np.array(Image.open(path).convert('RGB'))
    a[0, :] = a[:, 0] = a[:, -1] = (190, 164, 108); a[-1, :] = (110, 94, 62)
    Image.fromarray(a).quantize(255, method=Image.MEDIANCUT, dither=0).save(path)


if __name__ == '__main__':
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.dirname(HERE)), 'assets', 'buildings')
    os.makedirs(out, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        # cac cong trinh khac dung tranh goc cua goi (ten_cameo.py); o day mac dinh chi dung ruong
        for n in sys.argv[2:] or ['ENFM']: make(n, out, tmp)
    print('xong')
