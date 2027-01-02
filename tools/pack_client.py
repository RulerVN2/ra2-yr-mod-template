"""Dong goi client kieu Mental Omega: phan chay cua CnCNet client (GPL-3) + cau hinh va giao dien cua mod trong launcher/.
Kho ma nguon chi giu launcher/; file .exe, .dll va ban do lay tu bo goc github.com/Starkku/cncnet-client-mod-base luc dong goi.
Chay: python3 tools/pack_client.py --base <cncnet-client-mod-base> --out <thu_muc_trong> [--spawner <thu muc co CnCNet-Spawner.dll va LICENSE.md>] [--no-maps]
"""
import argparse, os, re, shutil, sys
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
# cncnet5.dll bi bo: no moc cung cho voi CnCNet-Spawner.dll. ThemeDefault va nhac bi bo: co do hoa va nhac cua EA
SKIP = {'cncnet5.dll', 'YRLauncherUnix.sh'}
SKIP_RES = {'BinariesNET8', 'ThemeDefault', 'clientugl.sh', 'MainMenuTheme.wma', 'MainMenuTheme.xnb', 'SpriteFont0.xnb', 'SpriteFont1.xnb', 'cursor.png'}
SKIP_ANY = ('.pdb',)

def copy(a, b): os.makedirs(os.path.dirname(b), exist_ok=True); shutil.copyfile(a, b)

def wanted(p, maps=True):
    d = p.split('/')
    if d[0] in SKIP or d[0] in ('Map Editor', 'Map Renderer', 'Client') or (d[0] == 'Maps' and not maps): return False
    if d[0] == 'Resources' and (d[1] in SKIP_RES or d[1:3] in (['Binaries', 'arm64'], ['Compatibility', 'Unix'], ['Translations', 'ru'])): return False
    if p.startswith('INI/Game Options/') and d[-1] in ('NavalCombat.ini', 'NoSpawnPreview.ini', 'StolenTech.ini'): return False
    return not d[-1].endswith(SKIP_ANY) and not d[-1].endswith('.dylib')

# vi tri trong Sides= cua GameOptions.ini; mod chi co quan cho Phap (2) va Anh (4)
CAM_PHE = '0,1,3,5,6,7,8,9'

def chi_anh_phap(out):
    """Sanh chi cho chon Anh, Phap: cam cac nuoc khac o moi che do choi, bo nut phe ngau nhien kieu Dong minh / Xo viet."""
    def sua(p, f):
        p = os.path.join(out, p)
        if not os.path.exists(p): return
        t = open(p, encoding='latin1', newline='').read(); open(p, 'w', encoding='latin1', newline='').write(f(t))
    def cheDo(t):
        ds = re.search(r'(?ms)^\[GameModes\][ \t]*\r?\n(.*?)(?=^\[|\Z)', t)
        for ten in re.findall(r'(?m)^\d+=([^;\r\n]+)', ds.group(1) if ds else ''):
            t = re.sub(r'(?m)^(\[%s\][^\r\n]*)(\r?\n)' % re.escape(ten.strip()), lambda m: m[1] + m[2] + 'DisallowedPlayerSides=' + CAM_PHE + m[2], t)
        return t
    sua('INI/MPMaps.ini', cheDo)
    sua('Resources/GameOptions.ini', lambda t: re.sub(r'(?m)^Random (Allies|Soviets)=.*(\r?\n|$)', '', t))

def pack(base, out, spawner=None, maps=True):
    if os.path.isdir(out) and os.listdir(out): sys.exit(f'{out} khong trong')
    src = os.path.join(base, 'ClientFiles'); n = 0
    for r, _, fs in os.walk(src):
        for f in fs:
            p = os.path.relpath(os.path.join(r, f), src).replace(os.sep, '/')
            if wanted(p, maps): copy(os.path.join(r, f), os.path.join(out, p)); n += 1
    for r, _, fs in os.walk(os.path.join(ROOT, 'launcher')):
        for f in fs: a = os.path.join(r, f); copy(a, os.path.join(out, os.path.relpath(a, os.path.join(ROOT, 'launcher')))); n += 1
    if spawner: copy(os.path.join(spawner, 'CnCNet-Spawner.dll'), os.path.join(out, 'CnCNet-Spawner.dll')); copy(os.path.join(spawner, 'LICENSE.md'), os.path.join(out, 'Resources', 'CnCNet-Spawner.License.md')); n += 1
    lic = os.path.join(base, 'client-LICENSE'); lic = lic if os.path.exists(lic) else os.path.join(base, '..', 'xna-cncnet-client', 'LICENSE')
    if os.path.exists(lic): copy(lic, os.path.join(out, 'Resources', 'CnCNet-Client.License.txt')); n += 1
    else: print('THIEU giay phep GPL-3 cua CnCNet client: them truoc khi gui goi cho nguoi khac')
    chi_anh_phap(out)
    os.makedirs(os.path.join(out, 'Maps', 'Custom'), exist_ok=True); return n

if __name__ == '__main__':
    a = argparse.ArgumentParser(); a.add_argument('--base', required=True); a.add_argument('--out', required=True); a.add_argument('--spawner'); a.add_argument('--no-maps', action='store_true'); o = a.parse_args(); print(pack(o.base, o.out, o.spawner, not o.no_maps), 'file')
