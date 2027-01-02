import importlib.util, os, re, unittest
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def muc(ten):
    return open(os.path.join(ROOT, "mod", ten), encoding="latin1").read()


class TrungLapTest(unittest.TestCase):
    def test_khai_bao_du_va_co_anh(self):
        rules, art = muc("neutral_rules.ini"), muc("neutral_art.ini")
        codes = re.findall(r"(?m)^\+=(K[NP]\w+)", rules)
        self.assertEqual((sum(c.startswith("KN") for c in codes), sum(c.startswith("KP") for c in codes)), (100, 24))
        for c in codes:
            self.assertRegex(art, r"(?m)^\[%s\]\s*\nFoundation=\dx\d" % c)
            with open(os.path.join(ROOT, "assets", "neutral", c.lower() + ".shp"), "rb") as f:
                self.assertEqual(int.from_bytes(f.read(8)[6:8], "little"), 6, c)      # 3 trang thai + 3 bong

    def test_mod_nap_file_trung_lap(self):
        for ten, them in (("rulesmod.ini", "neutral_rules.ini"), ("artmod.ini", "neutral_art.ini")):
            self.assertRegex(muc(ten), r"(?m)^\[#include\]\s*\n\+=%s" % them)
