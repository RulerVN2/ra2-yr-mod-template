import os, sys, tempfile, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "tools"))
import pack_client as C


class ClientTest(unittest.TestCase):
    def test_chi_anh_phap(self):
        with tempfile.TemporaryDirectory() as d:
            os.makedirs(os.path.join(d, "INI")); os.makedirs(os.path.join(d, "Resources"))
            m, g = os.path.join(d, "INI", "MPMaps.ini"), os.path.join(d, "Resources", "GameOptions.ini")
            open(m, "w", newline="").write("[GameModes]\r\n0=Standard\r\n1=Land Rush\r\n[Standard]\r\nA=1\r\n[Land Rush]\r\n[Khac]\r\n")
            open(g, "w", newline="").write("[RandomSelectors]\r\nRandom Allies=0,1\r\nRandom Soviets=5,6\r\n[MPColors]\r\n")
            C.chi_anh_phap(d)
            t = open(m, newline="").read(); cam = "DisallowedPlayerSides=" + C.CAM_PHE + "\r\n"
            self.assertIn("[Standard]\r\n" + cam, t); self.assertIn("[Land Rush]\r\n" + cam, t); self.assertEqual(t.count(cam), 2)
            self.assertEqual(open(g, newline="").read(), "[RandomSelectors]\r\n[MPColors]\r\n")
