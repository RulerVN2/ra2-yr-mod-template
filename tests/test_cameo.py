import os, subprocess, sys, tempfile, unittest
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
try:
    from PIL import Image
    import cameo
except ImportError:
    Image = None


@unittest.skipIf(Image is None, 'can numpy va pillow')
class Cameo(unittest.TestCase):
    def test_size_and_palette(self):
        with tempfile.TemporaryDirectory() as d:
            Image.new('RGB', (300, 200), (90, 30, 30)).save(d + '/a.png')
            cameo.make(d + '/a.png', d + '/a.pcx', 'Longbowman')
            with Image.open(d + '/a.pcx') as im:
                self.assertEqual((im.size, im.mode), ((60, 48), 'P'))

    def test_name_too_long(self):
        with tempfile.TemporaryDirectory() as d:
            Image.new('RGB', (60, 48)).save(d + '/a.png')
            with self.assertRaises(SystemExit):
                cameo.make(d + '/a.png', d + '/a.pcx', 'WARWOLF TREBUCHET')


if __name__ == '__main__': unittest.main()
