import os, re, unittest
MOD = os.path.join(os.path.dirname(__file__), "..", "mod", "rulesmod.ini")


class RulesTest(unittest.TestCase):
    def test_dau_dan_chay_can_OnFire(self):
        # thieu [AudioVisual] OnFire=: pha nha bang dau dan Sparky lam game vang tai 00442892
        t = open(MOD, encoding="latin1").read()
        if re.search(r"(?m)^Sparky=yes", t):
            self.assertRegex(t, r"(?ms)^\[AudioVisual\]\s*\n(?:(?!\[).)*?^OnFire=\w+,\w+,\w+")

    def test_nha_chinh_co_radar(self):
        t = open(MOD, encoding="latin1").read()
        for n in ("ENTC", "FRTC"):
            self.assertRegex(t, r"(?m)^\[%s\]\s*\nRadar=yes" % n)

    def test_danh_sach_AI_giu_muc_goc(self):
        # may cua nuoc khong co muc nao trong danh sach -> game vang tai 004F671D luc nap
        t = open(MOD, encoding="latin1").read()
        for k, v in dict(BuildPower="NAPOWR", BuildBarracks="NAHAND", BuildRefinery="NAREFN", BuildTech="NATECH", BuildWeapons="NAWEAP").items():
            self.assertRegex(t, r"(?m)^%s=.*\b%s\b" % (k, v))
