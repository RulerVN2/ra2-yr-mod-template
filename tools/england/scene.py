#!/usr/bin/env python3
"""Mo mot tran thu voi san toan bo don vi va cong trinh Anh, khong can bam trong game.

    python tools/england/scene.py <thu muc game thu>            # dung canh va mo game
    python tools/england/scene.py <thu muc game thu> --danh     # them linh dich de xem di va ban
    python tools/england/scene.py <thu muc game thu> --restore  # tra lai cau hinh cu

Thu muc game thu phai co san spawn.ini va spawnmap.ini. Script sao luu spawn.ini,
RA2MD.ini roi ghi them spawnbg.ini; --restore tra hai tep ve nhu truoc.
"""
import re
import shutil
import subprocess
import sys
from pathlib import Path

# (r, d): r sang phai, d xuong duoi tren man hinh, tinh tu diem xuat phat cua nguoi choi
BUILDINGS = [('ENTC', -8, -8), ('ENBR', -3, -9), ('ENST', 2, -9), ('ENUN', 7, -8),
             ('ENLM', -9, -2), ('ENBS', -5, -3), ('ENGT', 4, -3), ('ENSH', 8, -2),
             ('ENWH', -8, 6), ('ENFM', -2, -3), ('ENSW', 8, 6)]
INFANTRY = [('ENLS', -5), ('ENLB', -3), ('ENXB', -1), ('ENEG', 1), ('ENKT', 3),
            ('ENAQ', 5), ('ENBM', 7)]
VEHICLES = [('ENOS', -4), ('ENWW', -1), ('ENWC', 2), ('ENMR', 5)]
OWNER = '<Player @ A>'
ENEMY = '<Player @ B>'


def cell(start, r, d):
    return start[0] + (r + d) // 1, start[1] + (d - r) // 1


def sections(start, fight=False):
    mission = 'Hunt' if fight else 'Guard'
    out = ['[Structures]']
    for i, (code, r, d) in enumerate(BUILDINGS):
        x, y = cell(start, r, d)
        out.append(f'{i}={OWNER},{code},256,{x},{y},0,None,0,0,1,0,0,None,None,None,0,0')
    out += ['', '[Infantry]']
    for i, (code, r) in enumerate(INFANTRY):
        x, y = cell(start, r, 4)
        out.append(f'{i}={OWNER},{code},256,{x},{y},0,{mission},96,None,0,-1,0,0,0')
    out += ['', '[Units]']
    for i, (code, r) in enumerate(VEHICLES):
        x, y = cell(start, r, 8)
        out.append(f'{i}={OWNER},{code},256,{x},{y},96,{mission},None,0,-1,0,-1,0,0')
    if fight:  # linh dich dung duoi hang xe de quan Anh tu di toi va ban
        n = len(INFANTRY)
        for i, r in enumerate(range(-8, 9, 2)):
            x, y = cell(start, r, 11)
            out.insert(out.index('[Units]') - 1, f'{n + i}={ENEMY},E2,256,{x},{y},0,Guard,0,None,0,-1,0,0,0')
    return '\r\n'.join(out) + '\r\n'


def edit(path, key, value):
    text = path.read_bytes().decode('latin-1')
    new, n = re.subn(rf'(?mi)^{key}=[^\r\n]*', f'{key}={value}', text)
    if not n:
        raise SystemExit(f'{path.name}: khong thay {key}=')
    path.write_bytes(new.encode('latin-1'))


def _files(game):
    return [game / 'spawn.ini', next(p for p in game.iterdir() if p.name.lower() == 'ra2md.ini')]


def restore(game):
    for f in _files(game):
        bak = f.with_name(f.name + '.truoccanh')
        if bak.exists():
            shutil.move(bak, f)
    (game / 'spawnbg.ini').unlink(missing_ok=True)


def prepare(game, fight=False):
    """sao luu, dung canh, tra ve dong lenh mo game"""
    files = _files(game)
    for f in files:
        bak = f.with_name(f.name + '.truoccanh')
        if not bak.exists():
            shutil.copy2(f, bak)
    base = (game / 'spawnmap.ini').read_bytes().decode('latin-1')
    n = int(re.search(r'(?m)^0=(\d+)', base.split('[Waypoints]')[1]).group(1))
    start = (n % 1000, n // 1000)
    (game / 'spawnbg.ini').write_bytes((base.rstrip() + '\r\n\r\n' + sections(start, fight)).encode('latin-1'))
    edit(files[0], 'Scenario', 'spawnbg.ini')
    edit(files[1], 'ScreenWidth', 1024)
    edit(files[1], 'ScreenHeight', 768)
    # Syringe doi ten game nam trong ngoac kep, nen truyen nguyen chuoi lenh
    return f'"{game / "Syringe.exe"}" "gamemd.exe" -SPAWN -LOG -win'


def main():
    game = Path(sys.argv[1]).resolve()
    if '--restore' in sys.argv:
        restore(game)
        print('Da tra lai cau hinh')
        return
    p = subprocess.Popen(prepare(game, '--danh' in sys.argv), cwd=game)
    print('Syringe pid', p.pid)


if __name__ == '__main__':
    main()
