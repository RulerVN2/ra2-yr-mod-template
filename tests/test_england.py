import os, re, struct, sys, unittest
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
B = os.path.join(ROOT, 'assets', 'buildings')
SIZE = dict(ENFM=(3, 3), ENTC=(3, 3), ENLM=(2, 2), ENWH=(3, 3), ENBR=(3, 3), ENST=(3, 3), ENBS=(2, 2), ENSW=(3, 3), ENUN=(3, 3), ENGT=(1, 1), ENSH=(4, 4))


def shp(name):
    b = open(os.path.join(B, name + '.shp'), 'rb').read()
    _, w, h, n = struct.unpack_from('<4H', b)
    return w, h, [struct.unpack_from('<4H', b, 8 + 24 * i) for i in range(n)]


class England(unittest.TestCase):
    def test_frames_fit_foundation(self):
        for name, (n, m) in SIZE.items():
            w, h, fr = shp(name.lower())
            self.assertEqual(len(fr), 8 if name == 'ENSH' else 6, name)
            for x, y, fw, fh in fr[:len(fr) // 2]:
                self.assertTrue(fw and fh, name)
                bottom = y + fh - h // 2                       # tam anh = goc tren cua nen mong
                self.assertTrue(15 * (n + m) - 10 <= bottom <= 15 * (n + m), (name, bottom))
                self.assertTrue(-30 * m <= x - w // 2 and x + fw - w // 2 <= 30 * n, name)

    def test_buildup(self):
        art = open(os.path.join(ROOT, 'mod', 'artmod.ini'), encoding='utf-8').read()
        for name in SIZE:
            sec = re.search(r'(?ms)^\[' + name + r'\]\r?\n(.*?)(?=^\[|\Z)', art)[1]
            self.assertIn(f'Buildup={name}MK', sec)
            self.assertNotIn('Palette=', sec)
            w, h, fr = shp(name.lower() + 'mk')
            self.assertEqual((w, h), shp(name.lower())[:2])
            self.assertEqual(len(fr), 40, name)

    def test_french_buildup(self):
        art = open(os.path.join(ROOT, 'mod', 'artmod.ini'), encoding='utf-8').read()
        folder = os.path.join(ROOT, 'assets', 'frbuild')
        for name in 'FRTC FRLM FRWH FRBR FRST FRBS FRSW FRUN FRWT FRCA'.split():
            sec = re.search(r'(?ms)^\[' + name + r'\]\r?\n(.*?)(?=^\[|\Z)', art)[1]
            self.assertIn(f'Buildup={name}MK', sec)
            done = open(os.path.join(folder, name.lower() + '.shp'), 'rb').read()
            mk = open(os.path.join(folder, name.lower() + 'mk.shp'), 'rb').read()
            self.assertEqual(struct.unpack_from('<4H', mk)[1:3], struct.unpack_from('<4H', done)[1:3], name)
            self.assertEqual(struct.unpack_from('<4H', mk)[3], 40, name)
            self.assertNotIn('Palette=', sec, name)                # dung bang mau chung nhu nha RA2

    def test_cameo(self):
        for name in SIZE:
            b = open(os.path.join(B, name.lower() + 'ic.pcx'), 'rb').read()
            x0, y0, x1, y1 = struct.unpack_from('<4H', b, 4)
            self.assertEqual((x1 - x0 + 1, y1 - y0 + 1), (60, 48), name)
            self.assertEqual((b[3], b[65]), (8, 1), name)          # 256 mau

    def test_economy(self):
        rules = open(os.path.join(ROOT, 'mod', 'rulesmod.ini'), encoding='utf-8').read()
        def sec(name):
            return re.search(r'(?ms)^\[' + name + r'\]\n(.*?)(?=^\[|\Z)', rules)[1]
        for name in ('ENFM', 'FRFM'):
            self.assertIn('ProduceCashAmount=20\n', sec(name), name)
            self.assertIn('ProduceCashDelay=200\n', sec(name), name)
        for name, slave in (('ENST', 'ENVIL'), ('FRST', 'FRVIL')):
            for line in ('ResourceDestination=yes', f'Enslaves={slave}', 'SlavesNumber=2'):
                self.assertIn(line + '\n', sec(name), name)

    def test_farm_house_and_farmers(self):
        rules = open(os.path.join(ROOT, 'mod', 'rulesmod.ini'), encoding='utf-8').read()
        def sec(name):
            return re.search(r'(?ms)^\[' + name + r'\]\n(.*?)(?=^\[|\Z)', rules)[1]
        farm = os.path.join(ROOT, 'assets', 'farm')
        for p, image, farmer in (('EN', 'ENFH', 'ENSB'), ('FR', 'FRFH', 'FRPE')):
            self.assertIn(f'Image={image}\n', sec(p + 'FM'))
            self.assertIn(f'BuiltAt={p}FM\n', sec(farmer))
            self.assertIn(f'Dock={p}WH,{p}ST\n', sec(farmer))
            for line in ('Factory=UnitType', 'Factory.ExplicitOnly=yes'):
                self.assertIn(line + '\n', sec(p + 'FM'))
            self.assertIn('Refinery=yes\n', sec(p + 'WH'))
            self.assertNotIn('Factory=', sec(p + 'WH'))        # refinery kiem factory: xe khong ra duoc cua
            for suffix, count in (('', 6), ('mk', 50)):
                b = open(os.path.join(farm, image.lower() + suffix + '.shp'), 'rb').read()
                self.assertEqual(struct.unpack_from('<4H', b)[3], count, image + suffix)
            b = open(os.path.join(farm, farmer.lower() + '.shp'), 'rb').read()
            self.assertEqual(struct.unpack_from('<4H', b)[3], 2 * 288, farmer)

    def test_warehouse_does_not_undeploy(self):
        rules = open(os.path.join(ROOT, 'mod', 'rulesmod.ini'), encoding='utf-8').read()
        self.assertIn('SlaveMinerShortScan=60\n', rules)
        self.assertIn('SlaveMinerKickFrameDelay=2000000000\n', rules)

    def test_no_superweapons(self):
        rules = open(os.path.join(ROOT, 'mod', 'rulesmod.ini'), encoding='utf-8').read()
        for name in 'GATECH GACSPH GAWEAT AMRADR NARADR NATECH NAIRON NAMISL NAPSIS YATECH YAGNTC YAPPET CAAIRP GADUMY'.split():
            sec = re.search(r'(?ms)^\[' + name + r'\]\n(.*?)(?=^\[|\Z)', rules)[1]
            self.assertIn('SuperWeapon=none\n', sec, name)

    def test_militia(self):
        rules = open(os.path.join(ROOT, 'mod', 'rulesmod.ini'), encoding='utf-8').read()
        for line in ('+=FRML', 'Prerequisite=FRBR', 'Primary=FRMLW', 'Warhead=FRMLWH'):
            self.assertIn(line + '\n', rules)
        b = open(os.path.join(ROOT, 'assets', 'france', 'frml.shp'), 'rb').read()
        ma = open(os.path.join(ROOT, 'assets', 'france', 'frma.shp'), 'rb').read()
        self.assertEqual(struct.unpack_from('<4H', b)[3], struct.unpack_from('<4H', ma)[3])

    def test_docks_replace_stock_yard(self):
        rules = open(os.path.join(ROOT, 'mod', 'rulesmod.ini'), encoding='utf-8').read()
        self.assertNotRegex(rules, r'(?m)^Prerequisite=.*GAYARD')
        self.assertRegex(rules, r'(?m)^\[GAYARD\]\nTechLevel=-1$')
        for code in ('ENDK', 'FRDK'):
            self.assertIn(f'+={code}\n', rules)
            name = code.lower()
            for f in (name + '.shp', name + 'ic.pcx'):
                self.assertTrue(os.path.isfile(os.path.join(ROOT, 'assets', 'docks', f)), f)

    def test_units(self):
        sys.path.insert(0, os.path.join(ROOT, 'tools'))
        from make_hud_xoviet import doc_shp
        art = open(os.path.join(ROOT, 'mod', 'artmod.ini'), encoding='utf-8').read()
        folders = dict(england='envil enls enlb enxb enab eneg enkt enaq enbm enww enos enwc enmr',
                       france='frma frar frtx frfu frpa frch frrm frbc frwg frlc', wagons='enmcv frmcv')
        for folder, code in [(f, c) for f, codes in folders.items() for c in codes.split()]:
            frames = doc_shp(open(os.path.join(ROOT, 'assets', folder, code + '.shp'), 'rb').read())[2]
            sec = re.search(r'(?ms)^\[' + code.upper() + r'\]\r?\n(.*?)(?=^\[|\Z)', art)[1]
            self.assertNotIn('Palette=', sec)
            self.assertTrue(any(((f >= 16) & (f < 32)).any() for f in frames[:len(frames) // 2]), code)     # mau phe
            if 'Sequence=' in sec:
                name = re.search(r'Sequence=(\w+)', sec)[1]
                seq = re.search(r'(?ms)^\[' + name + r'\]\r?\n(.*?)(?=^\[|\Z)', art)[1]
                last = max(a + (b * (8 if c else 1)) for a, b, c in
                           (map(int, v.split(',')) for v in re.findall(r'=(\d+,\d+,\d+)', seq)))
                self.assertEqual(len(frames), 2 * last, code)
                for facing in range(8):
                    for start in (8, 56, 150):                          # di, ban, bo
                        poses = {frames[start + facing * 6 + k].tobytes() for k in range(6)}
                        self.assertGreaterEqual(len(poses), 4, (code, facing, start))
            elif code.endswith('mcv'):                                   # xe keo: khong co khung ban
                self.assertIn('WalkFrames=4', sec, code)
                self.assertEqual(len(frames), 2 * (32 + 32 * 4), code)              # nua sau la bong
            else:
                key = lambda n: int(re.search(n + r'=(\d+)', sec)[1])
                self.assertEqual(len(frames), 2 * (key('StartFiringFrame') + 32 * key('FiringFrames')), code)
                self.assertEqual(key('StartFiringFrame'), key('StartWalkFrame') + 32 * key('WalkFrames'), code)


if __name__ == '__main__': unittest.main()
