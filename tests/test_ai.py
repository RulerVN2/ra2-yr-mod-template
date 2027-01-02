import os, re, sys, unittest
ROOT = os.path.join(os.path.dirname(__file__), "..")
sys.path.insert(0, os.path.join(ROOT, "tools"))
import make_ai as A


def muc(t):
    d, s = {}, None
    for l in t.splitlines():
        l = l.split(";")[0].strip()
        m = re.match(r"\[([^\]]+)\]", l)
        if m: s = d.setdefault(m[1], {})
        elif s is not None and "=" in l: k, v = l.split("=", 1); s[k.strip()] = v.strip()
    return d


class AiTest(unittest.TestCase):
    def setUp(self):
        self.r = muc(open(os.path.join(ROOT, "mod", "rulesmod.ini"), encoding="latin1").read())

    def test_aimod_khop_voi_make_ai(self):
        self.assertEqual(open(os.path.join(ROOT, "mod", "aimod.ini"), encoding="ascii").read(), A.sinh())

    def test_doi_quan_dung_phe(self):
        for nuoc, teams in A.TEAMS.items():
            for _, can, quan, _, _, _ in teams:
                for ma in [can] + [u for _, u in quan]:
                    self.assertEqual(self.r[ma]["Owner"], nuoc, ma)

    def test_may_duoc_phep_xay(self):
        for khoa in ("BuildPower", "BuildRefinery", "BuildBarracks", "BuildTech", "BuildWeapons", "BuildRadar"):
            for ma in [m for m in self.r["AI"][khoa].split(",") if m[:2] in ("EN", "FR")]:   # muc goc nam o INI nen
                self.assertEqual(self.r[ma]["AIBuildThis"], "yes", ma)
                self.assertEqual(self.r[ma]["AIBasePlanningSide"], "0" if ma[:2] == "EN" else "1", ma)
