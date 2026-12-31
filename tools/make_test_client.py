"""Rap client choi thu "Kingdoms": phan chay CnCNet va ban do lay tu hai goi client da co cua ra2-yr-mod,
giao dien lay tu launcher/, phe choi va file mod cua repo nay. Khong dua file chay vao repo.

Chay: python -I tools/make_test_client.py --program client-1-chuong-trinh.zip --maps client-2-ban-do.zip
          --release dist/<ten>/release --out dist/<thu muc trong>
"""
import argparse, glob, os, re, shutil, sys, zipfile
from PIL import Image, ImageDraw

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# phe trong sanh -> so thu tu nuoc trong rulesmd (Americans 0, French 2, Germans 3, British 4, Russians 8, Yuri 9)
SIDES = (('England', 4), ('France', 2), ('America', 0), ('Germany', 3), ('Russia', 8), ('Yuri', 9))
ICONS = dict(America='United Statesicon.png', Germany='European Coalitionicon.png', Russia='Russiaicon.png', Yuri='Yuriicon.png')


def edit(path, fn):
    text = open(path, encoding='utf-8-sig', newline='').read()
    nl = '\r\n' if '\r\n' in text else '\n'
    open(path, 'w', encoding='utf-8', newline='').write(fn(text.replace('\r\n', '\n')).replace('\n', nl))


def flag(path, size, field, mark, cross):
    im = Image.new('RGBA', size, field); d = ImageDraw.Draw(im); w, h = size
    if cross:
        d.rectangle((w // 2 - w // 10, 0, w // 2 + w // 10, h), fill=mark); d.rectangle((0, h // 2 - h // 8, w, h // 2 + h // 8), fill=mark)
    else:
        for x, y in ((w * .25, h * .3), (w * .75, h * .3), (w * .5, h * .72)):
            r = h * .16; d.polygon([(x, y - r * 1.5), (x + r * .7, y), (x, y + r), (x - r * .7, y)], fill=mark)
    d.rectangle((0, 0, w - 1, h - 1), outline=(20, 20, 24, 255)); im.save(path)


def main():
    a = argparse.ArgumentParser()
    for x in ('program', 'maps', 'release', 'out'): a.add_argument('--' + x, required=True)
    o = a.parse_args()
    if os.path.isdir(o.out) and os.listdir(o.out): sys.exit(o.out + ' khong trong')
    for z in (o.program, o.maps):
        with zipfile.ZipFile(z) as f: f.extractall(o.out)                # extractall tu chan duong dan "..".
    res = os.path.join(o.out, 'Resources')
    old_icons = {n: open(os.path.join(res, p), 'rb').read() for n, p in ICONS.items()}
    size = Image.open(os.path.join(res, 'Russiaicon.png')).size
    for d in glob.glob(os.path.join(res, 'Theme*')): shutil.rmtree(d)
    for p in glob.glob(os.path.join(res, '*icon.png')): os.remove(p)
    shutil.copytree(os.path.join(ROOT, 'launcher'), o.out, dirs_exist_ok=True)
    for n, b in old_icons.items(): open(os.path.join(res, n + 'icon.png'), 'wb').write(b)
    flag(os.path.join(res, 'Englandicon.png'), size, (232, 232, 226, 255), (190, 30, 34, 255), True)
    flag(os.path.join(res, 'Franceicon.png'), size, (26, 52, 132, 255), (232, 190, 66, 255), False)
    for n in ('Random Medieval', 'Random Modern'):
        shutil.copy(os.path.join(res, 'randomicon.png'), os.path.join(res, n + 'icon.png'))

    def options(s):
        s = re.sub(r'(?m)^Sides=.*$', 'Sides=' + ','.join(n for n, _ in SIDES), s)
        s = re.sub(r'(?m)^InternalSideIndices=.*$', 'InternalSideIndices=' + ','.join(str(i) for _, i in SIDES), s)
        return re.sub(r'(?ms)^\[RandomSelectors\]\n.*?(?=^;|^\[)', '[RandomSelectors]\nRandom Medieval=0,1\nRandom Modern=2,3,4,5\n\n', s)
    edit(os.path.join(res, 'GameOptions.ini'), options)

    def lobby(s):                                                     # bo hai o chi danh cho mod cu
        for box in ('chkTestButtons', 'chkFastPowers'):
            s = re.sub(r'(?m)^\$CC\d+=%s:.*\n' % box, '', s)
            s = re.sub(r'(?ms)^\[%s\]\n.*?(?=^\[|^;)' % box, '', s)
        s = s.replace('getX(chkFastPowers)', 'getX(chkIdleAI) + 180').replace('getBottom(chkFastPowers) + GAME_OPTION_ROW_SPACING', '30')
        return s
    edit(os.path.join(res, 'GameLobbyBase.ini'), lobby)
    # ban do hop tac cu cam phe theo so thu tu cua mod cu
    edit(os.path.join(o.out, 'INI', 'MPMaps.ini'), lambda s: re.sub(r'(?m)^DisallowedPlayerSides=.*\n', '', s))
    for n in ('NoTestButtons', 'FastPowers'):
        p = os.path.join(o.out, 'INI', 'Game Options', n + '.ini')
        if os.path.exists(p): os.remove(p)
    for n in ('expandmd50.mix', 'expandmd51.mix'): shutil.copy(os.path.join(o.release, n), o.out)
    print('xong:', o.out)


if __name__ == '__main__': main()
