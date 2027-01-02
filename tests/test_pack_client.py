import os, re, sys, tempfile, unittest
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

    def test_moi_giao_dien_co_ini_goc(self):
        # thieu file nay client vang: "Constant 'BUTTON_WIDTH_133' not found"
        res = os.path.join(os.path.dirname(__file__), "..", "launcher", "Resources")
        defs = open(os.path.join(res, "ClientDefinitions.ini"), encoding="latin1").read().split("[Themes]")[1].split("[")[0]
        dirs = [l.split(",")[1].strip() for l in defs.splitlines() if "=" in l and not l.startswith(";")]
        self.assertTrue(dirs)
        for d in dirs:
            p = os.path.join(res, d.strip("/"), "DTACnCNetClient.ini")
            self.assertTrue(os.path.isfile(p), p)
            self.assertIn("BasedOn=..\\GlobalThemeSettings.ini", open(p, encoding="latin1").read())

    def test_sanh_khong_de_nut_va_khong_goi_file_thieu(self):
        t = open(os.path.join(os.path.dirname(__file__), "..", "launcher", "Resources", "GameLobbyBase.ini"), encoding="latin1").read()
        self.assertIn("$Height=getHeight($ParentControl) - (getY($Self) + EMPTY_SPACE_BOTTOM", t)   # khong de len Launch Game
        self.assertNotIn("getY(btnPickRandomMap) - getY($Self)", t)                   # nut khai sau danh sach: client vang
        for f in re.findall(r"(?m)^CustomIniPath=(.+?)\s*$", t):
            self.assertTrue(C.wanted(f), f)                                       # file ma o chon tro toi phai co trong goi
