import os, sys, tempfile, unittest
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
import mixshp
try:
    import numpy as np
    from PIL import Image
except ImportError:
    np = None


class Shell(unittest.TestCase):
    def test_mix_build_extract(self):
        with tempfile.TemporaryDirectory() as d:
            os.mkdir(d + '/in'); open(d + '/in/a.shp', 'wb').write(b'abc')
            mixshp.main(['build', d + '/in', d + '/x.mix']); mixshp.main(['extract', d + '/x.mix', d + '/out'])
            self.assertEqual(os.listdir(d + '/out'), ['a.shp'])

    @unittest.skipIf(np is None, 'can numpy va pillow')
    def test_png_shp_roundtrip(self):
        with tempfile.TemporaryDirectory() as d:
            open(d + '/p.pal', 'wb').write(bytes(v for i in range(256) for v in ((i % 8) * 9, (i // 8 % 8) * 9, (i // 64) * 21)))
            a = np.zeros((10, 12, 4), np.uint8); a[2:8, 3:9] = (255, 0, 0, 255); Image.fromarray(a).save(d + '/f.png')
            mixshp.main(['png2shp', d + '/p.pal', d + '/f.shp', d + '/f.png']); mixshp.main(['shp2png', d + '/f.shp', d + '/p.pal', d + '/o'])
            b = np.array(Image.open(d + '/o/000.png'))
            self.assertEqual(b.shape, (10, 12, 4)); self.assertTrue((b[..., 3] == a[..., 3]).all())

    def test_client_files(self):
        r = os.path.join(ROOT, 'launcher', 'Resources')
        for f in ('ClientDefinitions.ini', 'MainMenu.ini', 'ThemeSteel/MainMenu/mainmenubg.png', 'ThemeSteel/loadingscreen.png', 'button.wav'):
            self.assertTrue(os.path.isfile(os.path.join(r, f)), f)


if __name__ == '__main__': unittest.main()
