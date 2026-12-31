"""Cong cu nho cho MIX va SHP cua RA2.

  python3 tools/mixshp.py list   file.mix
  python3 tools/mixshp.py extract file.mix thu_muc            (MIX khong ma hoa)
  python3 tools/mixshp.py build  thu_muc file.mix
  python3 tools/mixshp.py shp2png file.shp bang_mau.pal thu_muc
  python3 tools/mixshp.py png2shp bang_mau.pal file.shp khung0.png khung1.png ...
"""
import glob, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pack_mod import LMD, build_mix, read_mix


def main(argv=None):
    a = sys.argv[1:] if argv is None else argv
    if len(a) < 2: raise SystemExit(__doc__)
    lenh, *a = a
    if lenh == 'list':
        for n, b in sorted(read_mix(open(a[0], 'rb').read()).items()): print(f'{len(b):>9}  {n}')
    elif lenh == 'extract':
        os.makedirs(a[1], exist_ok=True)
        for n, b in read_mix(open(a[0], 'rb').read()).items():
            if n != LMD: open(os.path.join(a[1], os.path.basename(n)), 'wb').write(b)
    elif lenh == 'build':
        files = {os.path.basename(p): open(p, 'rb').read() for p in glob.glob(os.path.join(a[0], '*')) if os.path.isfile(p)}
        open(a[1], 'wb').write(build_mix(files))
    elif lenh in ('shp2png', 'png2shp'):
        from PIL import Image
        import make_hud_xoviet as H
        if lenh == 'shp2png':
            P = H.bang_mau(open(a[1], 'rb').read()); os.makedirs(a[2], exist_ok=True)
            import numpy as np
            for i, k in enumerate(H.doc_shp(open(a[0], 'rb').read())[2]):
                Image.fromarray(np.dstack([P[k], np.where(k, 255, 0)]).astype(np.uint8), 'RGBA').save(os.path.join(a[2], f'{i:03d}.png'))
        else:
            P = H.bang_mau(open(a[0], 'rb').read()); ks = [H.chi_so(Image.open(p), P) for p in a[2:]]
            if len({k.shape for k in ks}) != 1: raise SystemExit('Cac khung phai cung co')
            open(a[1], 'wb').write(H.ghi_shp(ks))
    else: raise SystemExit(__doc__)
    return 0


if __name__ == '__main__': sys.exit(main())
