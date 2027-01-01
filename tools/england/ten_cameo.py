"""Gan ten len cameo goc cua goi Britons (ve tay), khong doi tranh.

Chay: python tools/england/ten_cameo.py

Anh goc lay tu commit nhap goi (GOC) nen chay lai bao nhieu lan cung ra mot ket qua.
Ban tinh nhue (..ac) lay hai vach vang cua ban goc va chuyen len goc tren phai cho khoi de ten.
"""
import importlib.util, io, os, subprocess
import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
GOC = '40cf5b2'
spec = importlib.util.spec_from_file_location('ten', os.path.join(ROOT, 'tools', 'cameo.py'))
T = importlib.util.module_from_spec(spec); spec.loader.exec_module(T)

BUILDINGS = dict(entc='TOWN CENTER', enlm='LUMBER MILL', enwh='WAREHOUSE', enbr='BARRACKS', enst='SETTLEMENT',
                 enbs='BLACKSMITH', ensw='SIEGE SHOP', enun='UNIVERSITY', engt='GUARD TOWER', ensh='STRONGHOLD')
UNITS = dict(enls='SWORDSMAN', enlb='LONGBOW', enxb='CROSSBOW', enab='ARBALESTER', eneg='ENGINEER', enkt='KNIGHT', enaq='ARQUEBUS',
             enbm='BILLMAN', enww='TREBUCHET', enos='OIL SMITHY', enwc='WAR COG', enmr='MARY ROSE')


FR_BUILDINGS = dict(frtc='TOWN CENTER', frlm='LUMBER MILL', frwh='WAREHOUSE', frbr='BARRACKS', frst='SETTLEMENT',
                    frbs='BLACKSMITH', frsw='SIEGE SHOP', frun='UNIVERSITY', frwt='WATCHTOWER', frca='CASTLE')
FR_UNITS = dict(frma='MAN AT ARMS', frml='MILITIA', frar='ARCHER', frtx='AXEMAN', frfu='FUSILIER', frpa='PALADIN', frch='CHEVALIER',
                frrm='RAM', frbc='BOMBARD', frwg='WAR GALLEY', frlc='LA COURONNE')
WAGONS = dict(enmcvi='TOWN WAGON', frmcvi='TOWN WAGON')
DOCKS = dict(endkic='DOCK', frdkic='DOCK')


def french(name):
    """tranh goc goi Phap va xe Town Wagon, de trong art-goc/"""
    return np.array(Image.open(os.path.join(ROOT, 'art-goc', name + '.pcx')).convert('RGB'), np.float32)


def elite_mark(plain, elite):
    mark = np.abs(elite - plain).sum(2) > 60
    mark[:24], mark[:, :40] = False, False
    return mark


def original(path):
    data = subprocess.run(['git', 'show', f'{GOC}:{path}'], cwd=ROOT, capture_output=True, check=True).stdout
    return np.array(Image.open(io.BytesIO(data)).convert('RGB'), np.float32)


def named(a, name):
    b = a.copy()
    T.band(b); T.label(b, name)
    b[:, 0], b[:, -1], b[-1] = a[:, 0], a[:, -1], a[-1]          # giu vien cua anh goc
    return b


def save(a, path):
    Image.fromarray(a.clip(0, 255).astype(np.uint8)).quantize(255, method=Image.MEDIANCUT, dither=0).save(os.path.join(ROOT, path))


def main():
    for code, name in BUILDINGS.items():
        path = f'assets/buildings/{code}ic.pcx'
        save(named(original(path), name), path)
    for code, name in UNITS.items():
        if code == 'enab':                                      # tranh nguoi dung gui, de trong art-goc/
            plain, elite = french(code + 'ic'), french(code + 'ac')
        else:
            plain, elite = (original(f'assets/england/{code}{k}.pcx') for k in ('ic', 'ac'))
        mark = np.abs(elite - plain).sum(2) > 60                 # hai vach tinh nhue
        mark[:24], mark[:, :40] = False, False
        out = named(plain, name)
        save(out, f'assets/england/{code}ic.pcx')
        ys, xs = np.nonzero(mark)
        if len(ys):
            out[ys - ys.min() + 2, xs] = elite[ys, xs]
        save(out, f'assets/england/{code}ac.pcx')
    for code, name in FR_BUILDINGS.items():
        save(named(french(code + 'ic'), name), f'assets/frbuild/{code}ic.pcx')
    for code, name in FR_UNITS.items():
        plain, elite = french(code + 'ic'), french(code + 'ac')
        out = named(plain, name)
        save(out, f'assets/france/{code}ic.pcx')
        ys, xs = np.nonzero(elite_mark(plain, elite))
        if len(ys):
            out[ys - ys.min() + 2, xs] = elite[ys, xs]
        save(out, f'assets/france/{code}ac.pcx')
    for code, name in WAGONS.items():
        save(named(french(code), name), f'assets/wagons/{code}.pcx')
    for code, name in DOCKS.items():
        save(named(french(code), name), f'assets/docks/{code}.pcx')
    print('xong Anh, Phap, Town Wagon')


if __name__ == '__main__':
    main()
