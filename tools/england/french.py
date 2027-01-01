"""Don vi Phap va hai xe Town Wagon, dung tren khung xuong va hoat anh cua units.py.

Chay: python tools/england/french.py <unittem.pal> <thu muc ra> <ma ...> [--quick]
    linh va xe Phap:  frma frar frtx frfu frml frpa frch frrm frbc frwg frlc  -> assets/france
    xe Town Wagon:    enmcv frmcv                                        -> assets/wagons
"""
import math, os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import units as U
import bpy
from mathutils import Matrix
from units import V, lerp, polar, keys

U.B.STYLE.update(pale=((236, 228, 210), None, None, .18), palemane=((196, 184, 160), None, None, .15),
                 beard=((176, 88, 34), None, None, .3), hide=((150, 104, 66), (96, 66, 40), (6, 5), .3),
                 clubwood=((104, 66, 34), None, None, .25), mailhi=((116, 122, 138), None, None, .7),
                iron=((112, 118, 130), None, None, .15), gold=((236, 190, 62), None, None, .08))
U.SHINY.update(gold=(.6, .32), iron=(.6, .45))
base_hands, base_weapon, base_soldier, base_down, base_knight = U.hands, U.weapon, U.soldier, U.soldier_down, U.knight
LIKE = dict(frma='enls', frar='enlb', frtx='envil', frfu='enaq')           # cung kieu cam vu khi


def fleur(b, c, axis='f', s=1.0, m='gold'):
    """hoa bach hop: canh giua, hai canh ben cong, dai ngang. axis: mat phang quay ve phia nao"""
    p = (lambda a, z: c + V(0, a * s, z * s)) if axis == 'f' else (lambda a, z: c + V(a * s, 0, z * s))
    b.tube(p(0, -2.6), p(0, .4), .55 * s, .85 * s, m, n=5); b.tube(p(0, .4), p(0, 3.4), .85 * s, .1, m, n=5)
    for k in (-1, 1):
        b.tube(p(0, -.6), p(k * 1.8, 1.1), .6 * s, .55 * s, m, n=5); b.tube(p(k * 1.8, 1.1), p(k * 2.5, -.1), .55 * s, .2 * s, m, n=5)
    b.tube(p(-1.4, -1.0), p(1.4, -1.0), .5 * s, .5 * s, m, n=5)


def heater(b, c, side=False):
    f, l, z = c
    out = lambda a, dz: V(f + a, l, z + dz) if side else V(f, l + a, z + dz)
    pts = [out(-3.8, 4.6), out(3.8, 4.6), out(3.4, -.6), out(0, -5.8), out(-3.4, -.6)]
    b.slab(pts, (0, 1.0, 0) if side else (1.0, 0, 0), 'team')
    for i in range(5): b.tube(pts[i] + (V(0, 1.1, 0) if side else V(1.1, 0, 0)), pts[(i + 1) % 5] + (V(0, 1.1, 0) if side else V(1.1, 0, 0)), .45, .45, 'gold', n=4)
    fleur(b, c + (V(0, 1.4, .2) if side else V(1.4, 0, .2)), 's' if side else 'f', 1.05)


def tower_shield(b, c):
    """khien chu nhat cao: mat mau phe, vien vang, hoa bach hop"""
    pts = [c + V(0, -3.9, 5.0), c + V(0, 3.9, 5.0), c + V(0, 3.9, -6.6), c + V(0, -3.9, -6.6)]
    b.slab(pts, (1.0, 0, 0), 'team')
    for i in range(4): b.tube(pts[i] + V(1.1, 0, 0), pts[(i + 1) % 4] + V(1.1, 0, 0), .55, .55, 'gold', n=4)
    fleur(b, c + V(1.4, 0, -.6), 'f', 1.15)


def battle_axe(b, R, pitch):
    d = polar(pitch); head = R + d * 11; side = V(d.z, 0, -d.x)          # luoi quay ve truoc, theo chieu chem
    b.tube(R - d * 3, head + d * 2.2, .9, .9, 'shaft', n=6); b.ball(R - d * 3.2, 1.2, 1.2, 1.2, 'gold', n=6)
    b.slab([head - d * 1.2, head + d * 1.5, head + d * 4.6 + side * 6.0, head + side * 7.2, head - d * 4.4 + side * 5.6], (0, 1.2, 0), 'blade')
    b.tube(head, head - side * 3.0, .9, .15, 'steel', n=5)                   # mo nhon sau luoi
    b.tube(head - d * 1.2, head + d * 1.2, 1.15, 1.15, 'iron', n=8)


def goedendag(b, R, pitch):
    """giao cua dan quan theo tranh cameo: can go dai, co sat tan dinh, mui thep hinh thoi to"""
    d = polar(pitch); butt = R - d * 11; neck = R + d * 13
    b.tube(butt, neck, .8, 1.0, 'clubwood', n=8)
    b.ball(butt, 1.1, 1.1, 1.1, 'iron', n=6)
    b.tube(neck - d * .4, neck + d * 2.6, 1.7, 1.5, 'steel', n=10)
    b.tube(neck + d * .6, neck + d * 1.2, 1.95, 1.95, 'iron', n=10)
    b.tube(neck + d * 2.6, neck + d * 5.4, .8, 2.3, 'blade', n=4)
    b.tube(neck + d * 5.4, neck + d * 12.0, 2.3, .1, 'blade', n=4)


def militia_hands(j, act, t):
    """dung va di: giao dung thang, lech ra ngoai than; danh: dam hai tay"""
    c = j['chest']; sway = math.sin(t) * 1.4 if act == 'walk' else 0
    L, R = c + V(1.2 - sway, 6.0, -5.2), c + V(2.6 + sway * .4, -7.4, -3.0); pitch = 82
    if act == 'fire':
        reach = keys(t, 1, -3, -2, 7, 8, 3)
        R = c + V(reach, -4.4, -4.0); L = R + V(6.0, 6.6, .6); pitch = keys(t, 40, 10, 5, 0, 0, 22)
    if act == 'cheer': R = c + V(1, -6.4, 4 + 1.5 * math.sin(t * 6.3)); pitch = 88
    if j['prone']: L, R, pitch = V(13, 2.0, 3.4), V(8, -4.4, 3.0), 7
    return L, R, dict(pitch=pitch)


def militia_head(b, j):
    """mat ro, luoi xich sang om co va vai, mu sat vanh doi cao co dai tan dinh"""
    h = j['head']
    U.face(b, j)
    b.ball(h + V(-1.4, 0, -.5), 2.7, 3.3, 3.1, 'mailhi')                      # mu luoi om gay va ma
    b.ball(h + V(2.0, 0, -.5), 1.4, 2.0, 2.0, 'skin', n=10)                   # mat nho ra khoi mu luoi
    for k in (-1, 1): b.ball(h + V(3.2, k * .9, .1), .55, .55, .5, 'black', n=6)
    b.tube(j['neck'] + V(0, 0, -1.4), j['neck'] + V(0, 0, .6), 3.6, 2.7, 'mailhi', n=12, caps=False)   # khan xich phu vai
    b.tube(h + V(-.5, 0, 3.0), h + V(-.5, 0, 3.7), 5.2, 3.6, 'steel', n=14, caps=False, smooth=False)  # vanh
    b.tube(h + V(-.5, 0, 3.7), h + V(-.5, 0, 4.6), 3.4, 3.2, 'black', n=12, caps=False, smooth=False)  # dai tan dinh
    b.tube(h + V(-.5, 0, 4.6), h + V(-.5, 0, 7.2), 3.2, .3, 'steel', n=12)                             # chop nhon
    b.ball(h + V(-.5, 0, 7.2), .6, .6, .6, 'steel', n=6)


def militia_body(b, j, wave):
    """ao bong trang, ao khoac mau phe co dai den"""
    c, p = j['chest'], j['pelvis']
    U.torso(b, j, 'team', belt='leather')
    down = (p - c).normalized()
    b.tube(lerp(p, c, .1), p + down * 6.4, 3.3, 4.6, 'pale', n=12, caps=False, smooth=False)    # vat ao bong lo duoi ao khoac
    b.tube(lerp(p, c, .15), p + down * 5.0, 3.6, 4.9, 'team', n=12, caps=False, smooth=False)
    b.ball(lerp(p, c, .18), 3.8, 3.9, .9, 'leather', n=12)
    for s in (1, -1):                                        # dai den cheo truoc va sau lung
        b.tube(c + V(3.8 * s, 4.0, 2.6), p + V(3.2 * s, -3.6, 1.2), 1.35, 1.35, 'black', n=6)
    militia_head(b, j)


def militia_arm(b, j, side, hand):
    """tay ao bong day co duong chan, gang da"""
    sh = j['sh' + side]; e = U.elbow(sh, hand, 1 if side == 'L' else -1)
    b.limb(sh, e, 2.65, 2.2, 'pale'); b.limb(e, lerp(e, hand, .68), 2.2, 1.7, 'pale')
    b.limb(lerp(e, hand, .66), hand, 1.75, 1.35, 'leather'); b.ball(hand, 1.55, 1.55, 1.55, 'leather', n=8)
    for a, z, r in ((sh, e, 2.25), (e, hand, 1.9)):
        for u in (.3, .7):                                   # duong chan bong
            q = lerp(a, z, u); step = (z - a).normalized() * .25
            b.tube(q - step, q + step, r * 1.12, r * 1.12, 'leather', n=8, caps=False)


def lunge(j, t):
    """dam: nguoi lui lay da roi lao ve truoc, chan trai buoc len"""
    d = keys(t, 0, -1.2, -.6, 2.8, 2.8, 1.0)
    for k in ('chest', 'neck', 'head', 'shL', 'shR'): j[k] = j[k] + V(d, 0, -.25 * max(0, d))
    j['pelvis'] = j['pelvis'] + V(d * .5, 0, 0); j['kneeL'] = j['kneeL'] + V(d * .9, 0, 0); j['footL'] = j['footL'] + V(d * 1.3, 0, 0)


def hands(code, j, act, t):
    if code == 'frml': return militia_hands(j, act, t)
    return base_hands(LIKE.get(code, code), j, act, t)


def weapon(b, code, j, L, R, info):
    if code == 'frml':
        goedendag(b, R, info['pitch'])
    elif code == 'frma':
        battle_axe(b, R, info['pitch'])
        tower_shield(b, L + V(1.8, .4, .2) if not j['prone'] else V(10.5, 3.8, 5.2))
    elif code == 'frtx':                                     # riu nem hai luoi
        d = polar(info['pitch']); head = R + d * 10; side = V(-d.z, 0, d.x)
        b.tube(R - d * 3, head + d * 1.8, .85, .85, 'shaft', n=6); b.ball(head, 1.4, 1.4, 1.4, 'gold', n=6)
        for k in (-1, 1):
            b.slab([head - d * 1.1, head + d * 1.1, head + d * 3.8 + side * (k * 5.6), head + side * (k * 6.6), head - d * 3.8 + side * (k * 5.6)],
                   (0, 1.1, 0), 'blade')
    else:
        base_weapon(b, LIKE.get(code, code), j, L, R, info)


def soldier(code, j, act, t, b):
    if not code.startswith('fr'): return base_soldier(code, j, act, t, b)
    if code == 'frml' and act == 'fire' and not j['prone']: lunge(j, t)
    L, R, info = hands(code, j, act, t)
    c, p = j['chest'], j['pelvis']
    wave = math.sin(t) if act == 'walk' else 0
    U.legs_mesh(b, j, hose='hose', armour=code == 'frma')
    if code == 'frma':
        U.cape(b, j, wave)
        U.torso(b, j, 'team', skirt='mail', shoulders='steel'); fleur(b, c + V(3.9, 0, -1.8), s=.8)
        U.helm(b, j, 'kettle'); sleeve, glove = 'mail', 'steel'
    elif code == 'frar':
        U.torso(b, j, 'team', skirt='team', shoulders='leather'); fleur(b, c + V(3.8, 0, -1.8), s=.75)
        U.face(b, j); h = j['head']
        b.ball(h + V(-.8, 0, .7), 3.2, 3.2, 3.1, 'team'); b.limb(h + V(-2.4, 0, .6), h + V(-4.4, 0, -2.2), 1.9, .5, 'team')
        sleeve, glove = 'white', 'leather'
    elif code == 'frml':                                     # dan quan theo tranh cameo
        militia_body(b, j, wave)
        for side, hand in (('L', L), ('R', R)): militia_arm(b, j, side, hand)
        weapon(b, code, j, L, R, info)
        return
    elif code == 'frtx':                                     # tay tran, rau do, dai da
        U.torso(b, j, 'leather', skirt='team', belt='gold')
        U.face(b, j); h = j['head']
        b.ball(h + V(1.4, 0, -2.0), 2.0, 2.7, 2.4, 'beard'); b.limb(h + V(2.2, 0, -2.8), h + V(2.6, 0, -5.2), 1.3, .3, 'beard')
        b.ball(h + V(-.7, 0, 1.4), 3.1, 3.1, 2.5, 'beard'); b.limb(h + V(-2.2, 0, .6), h + V(-3.6, 0, -2.8), 2.0, 1.0, 'beard')
        b.tube(h + V(0, 0, .9), h + V(0, 0, 1.8), 3.1, 3.1, 'team', n=10)
        for s in 'LR': b.ball(j['sh' + s] + V(0, 0, .2), 2.3, 2.3, 2.0, 'skin')
        sleeve, glove = 'skin', 'leather'
    else:                                                    # frfu: mu rong vanh cam long
        U.cape(b, j, wave)
        U.torso(b, j, 'team', skirt='team', belt='leather'); fleur(b, c + V(3.8, 0, -1.8), s=.75)
        b.tube(c + V(3.5, 3.6, 1.8), p + V(2.9, -3.4, 1.4), .9, .9, 'white', n=6)
        U.face(b, j); h = j['head']
        b.tube(h + V(0, 0, 1.6), h + V(0, 0, 2.4), 5.0, 4.6, 'black', n=12); b.ball(h + V(0, 0, 2.9), 2.9, 2.9, 2.1, 'black')
        b.limb(h + V(-1, 2.4, 3.2), h + V(-4.8, 3, 6.4), 1.2, .4, 'white')
        sleeve, glove = 'white', 'leather'
    U.arm(b, j, 'L', L, sleeve, glove); U.arm(b, j, 'R', R, sleeve, glove)
    weapon(b, code, j, L, R, info)


def soldier_down(code, j, b, flail, u):
    if not code.startswith('fr'): return base_down(code, j, b, flail, u)
    c = j['chest']
    U.legs_mesh(b, j, armour=code == 'frma')
    body = 'leather' if code == 'frtx' else 'team'
    U.torso(b, j, body, skirt='team', shoulders='steel' if code == 'frma' else None)
    if code == 'frma': U.helm(b, j, 'kettle')
    elif code == 'frml': militia_head(b, j)
    elif code == 'frfu': U.face(b, j); b.ball(j['head'] + V(0, 0, 2.6), 3.6, 3.6, 2.0, 'black')
    else: U.face(b, j); b.ball(j['head'] + V(-.6, 0, 1), 3.2, 3.2, 2.8, 'beard' if code == 'frtx' else 'team')
    L = c + V(1 + 3 * flail, 5 + 2 * flail, -4 + 7 * flail); R = c + V(1 + 2 * flail, -5 - 2 * flail, -4 + 9 * flail)
    glove = 'skin' if code == 'frtx' else 'leather'
    sleeve = 'skin' if code == 'frtx' else 'mail' if code == 'frma' else 'white'
    if code == 'frml': militia_arm(b, j, 'L', L); militia_arm(b, j, 'R', R)
    else: U.arm(b, j, 'L', L, sleeve, glove); U.arm(b, j, 'R', R, sleeve, glove)
    if u < .5:
        if code == 'frma': battle_axe(b, R, 70)
        elif code == 'frml': goedendag(b, R, 70)
        else: d = polar(70); b.tube(R - d * 2, R + d * 11, .8, .5, 'shaft', n=6)
    if code == 'frma': tower_shield(b, L + V(1, 1, -1))


# ---------------------------------------------------------------- ky binh
def knight(j, act, t, b, code='enkt'):
    if not code.startswith('fr'): return base_knight(j, act, t, b)
    paladin = code == 'frpa'
    gait = t if act == 'walk' else None
    body = U.horse(b, gait, t, act, *(('pale', 'palemane') if paladin else ('horse', 'mane')),
                   emblem=lambda k, body: [fleur(b, body + V(f, k * 6.2, -1.2), 's', 1.0) for f in (-6, 4)])
    seat = body + V(-.5, 0, 5.4)
    lean = .22 if act == 'walk' else 0
    pitch, thrust = (68 if paladin else 74), 0
    if act == 'fire':
        lean = keys(t, 0, .2, .35, .4, .2, 0)
        pitch = keys(t, 80, 125, 95, 5, -35, 40) if paladin else keys(t, 60, 15, 0, -6, 4, 45)
        thrust = keys(t, -2, -3, 3, 7, 3, 0)
    chest = seat + V(math.sin(lean) * 8, 0, math.cos(lean) * 8)
    k_ = dict(pelvis=seat, chest=chest, neck=chest + V(math.sin(lean) * 2, 0, 1.6), head=chest + V(math.sin(lean) * 2 + .4, 0, 4.6), prone=0.0)
    for k, side in ((1, 'L'), (-1, 'R')):
        k_['sh' + side] = chest + V(0, k * 4.6, .2); k_['hip' + side] = seat + V(0, k * 2.6, 0)
        k_['knee' + side] = seat + V(4.6, k * 5.8, -2.6); k_['foot' + side] = seat + V(2.6, k * 6.4, -8.4)
    U.legs_mesh(b, k_, hose='mail', boots='steel', armour=True)
    U.torso(b, k_, 'team', skirt='team', shoulders='gold' if paladin else 'steel'); fleur(b, chest + V(3.9, 0, -1.6), s=.85)
    wave = math.sin(t * 2) if act == 'walk' else 0
    U.cape(b, dict(k_, pelvis=seat + V(-1, 0, 1)), wave)
    h = k_['head']
    if paladin:
        U.helm(b, k_, 'great')
        b.tube(h + V(0, 0, 2.2), h + V(0, 0, 3.4), 3.5, 3.6, 'gold', n=10, caps=False, smooth=False)
        for i in range(5):
            a = 2 * math.pi * i / 5
            b.tube(h + V(3.3 * math.cos(a), 3.3 * math.sin(a), 3.2), h + V(3.8 * math.cos(a), 3.8 * math.sin(a), 5.6), .8, .1, 'gold', n=4)
        U.plume(b, k_)
    else:
        U.helm(b, k_, 'sallet'); U.plume(b, k_, 'white')
    d = polar(pitch)
    R = seat + V(2.5 + thrust, -5.4, 4.2 + (3 if paladin else 0))
    if act == 'cheer': R = chest + V(1, -5.4, 4 + 1.5 * math.sin(t * 6.3)); d = polar(84)
    if paladin:
        b.tube(R - d * 2, R + d * .6, .7, .7, 'leather'); b.tube(R + d * .8 + V(0, -2.6, 0), R + d * .8 + V(0, 2.6, 0), .7, .7, 'gold')
        b.tube(R + d * 1.1, R + d * 14, 1.1, .85, 'blade', n=6, smooth=False); b.tube(R + d * 14, R + d * 17, .85, .05, 'blade', n=6)
    else:
        b.tube(R - d * 7, R + d * 3, 1.0, .85, 'shaft', n=8)
        for i in range(8):                                   # giao soc xanh trang
            b.tube(R + d * (3 + i * 2.2), R + d * (5.2 + i * 2.2), .85 - i * .04, .81 - i * .04, 'team' if i % 2 else 'white', n=8)
        b.tube(R + d * 2.4, R + d * 4.6, 2.0, .9, 'steel', n=8); b.tube(R + d * 20.6, R + d * 24, .95, .05, 'blade', n=4)
    L = chest + V(3.6, 4.6, -4)
    heater(b, chest + V(.6, 5.6, -2.4), side=True)
    U.arm(b, k_, 'L', L, 'mail', 'steel'); U.arm(b, k_, 'R', R, 'mail', 'steel')


# ---------------------------------------------------------------- xe va thuyen
def scaled(build, k):
    """phong to phan may (nguoi di cung them sau, giu co linh bo)"""
    before = set(bpy.context.scene.collection.objects)
    build()
    for o in set(bpy.context.scene.collection.objects) - before:
        o.data.transform(Matrix.Scale(k, 4))


def walking(anim, k):
    return (-math.pi / 8 * k, .5 if k % 2 else 0, 2 * math.pi * k / 4) if anim == 'walk' else (0, 0, None)


def ram(b, anim, k):
    spin, jolt, phase = walking(anim, k)
    swing = keys(k / 5, 0, -6, -8, 9, 5, 0) if anim == 'fire' else 0

    def build():
        U.wagon(b, 17, 8.5, 8 + jolt, 6, spin)
        z = 10 + jolt
        for f in (-15, -1, 13):
            for side in (-1, 1): b.tube(V(f, side * 8, z), V(f, side * 7, z + 14), 1.2, 1.2, 'shaft', n=6)
        for side in (-1, 1):                                 # mai da hai doc
            b.slab([V(-19, side * 10.5, z + 11), V(18, side * 10.5, z + 11), V(18, 0, z + 23), V(-19, 0, z + 23)], (0, 0, 1.4), 'hide')
            for f in range(-17, 19, 7): b.tube(V(f, side * 10.8, z + 11.6), V(f, 0, z + 24.4), .7, .7, 'iron', n=5)
            b.box(V(-.5, side * 10.8, z + 10.5), 37, .9, 3.4, 'team')
            fleur(b, V(-9, side * 11.6, z + 10.4), 's', .85); fleur(b, V(8, side * 11.6, z + 10.4), 's', .85)
        b.tube(V(-19.5, 0, z + 23.6), V(18.5, 0, z + 23.6), 1.3, 1.3, 'shaft', n=6)
        tip = V(21 + swing, 0, z + 7)
        b.tube(tip + V(-34, 0, 0), tip, 3.0, 3.0, 'shaft', n=10)
        b.tube(tip + V(-1, 0, 0), tip + V(5, 0, 0), 3.8, 3.4, 'iron', n=10); b.ball(tip + V(5.4, 0, 0), 2.6, 3.4, 3.4, 'iron')
        for f in (-9, 7): b.tube(V(f + swing, 0, z + 9), V(f, 0, z + 21), .45, .45, 'rope', n=4)
        U.pennant(b, V(-17, 0, z + 23), 13, 9, phase or 1)
    scaled(build, 1.0)
    for f, l in ((-26, 5), (-26, -5)):
        at = V(f + 5, l, 0); U.crewman(b, at, at + V(7, 0, 13), 'kettle', .3)


def bombard(b, anim, k):
    spin, jolt, phase = walking(anim, k)
    back = keys(k / 5, 0, 0, 4.5, 3, 1.5, 0) if anim == 'fire' else 0

    def build():
        for side in (-1, 1):
            U.wheel(b, 2 - back, side * 9.5, 9, 9, spin, 10)
            b.slab([V(14 - back, side * 5.4, 9 + jolt), V(14 - back, side * 5.4, 14 + jolt), V(-6 - back, side * 5.4, 12 + jolt),
                    V(-26 - back, side * 5.4, 2), V(-19 - back, side * 5.4, 2)], (0, side * 2, 0), 'shaft')
            b.box(V(4 - back, side * 7.6, 12 + jolt), 13, .8, 5.4, 'team'); fleur(b, V(4 - back, side * 8.4, 12 + jolt), 's', .8)
        b.tube(V(2 - back, -9.5, 9), V(2 - back, 9.5, 9), 1.1, 1.1, 'iron', n=8)
        a, m = V(-12 - back, 0, 15 + jolt), V(23 - back, 0, 20 + jolt)
        b.tube(a, m, 5.6, 4.6, 'iron', n=14)
        d = (m - a).normalized()
        for s, r in ((1, 6.0), (10, 5.6), (20, 5.2), (32, 5.4)):
            b.tube(a + d * s, a + d * (s + 2.2), r, r, 'gold', n=14)
        b.ball(a - d * .5, 3.6, 5.2, 5.2, 'iron'); b.ball(a - d * 4.4, 1.6, 1.6, 1.6, 'gold')
        b.tube(m - d * .2, m + d * .4, 3.0, 3.0, 'black', n=12)
        if anim == 'fire' and k in (2, 3):
            b.ball(m + d * 6, 7, 4.6, 4.6, 'flash', smooth=False, n=8); b.ball(m + d * 13, 5, 2.6, 2.6, 'flash', n=7)
        if anim == 'fire' and k >= 3:
            for i, (df, dl, dz, r) in enumerate(((8, 0, 2, 4.4), (13, 3, 5, 5.2), (10, -4, 7, 4.0), (17, -1, 9, 3.6))):
                b.ball(m + d * df + V(0, dl, dz + (k - 3) * 2), r + (k - 3), r + (k - 3), r + (k - 3), 'smoke', smooth=False, n=7)
        for f, l in ((-15, 10), (-10, 11.5), (-12.5, 10.8)): b.ball(V(f, -l, 3 if f != -12.5 else 7), 3, 3, 3, 'iron', n=9)
        U.pennant(b, V(-22 - back, 7, 2), 30, 11, phase or 1)
    scaled(build, 1.0)
    at = V(-18, 13, 0); U.crewman(b, at, at + V(8, -5, 12), 'kettle', .15)
    at = V(-26, -6, 0); U.crewman(b, at, at + V(9, 1, 13), 'sallet', .25)


def sail(b, f, z, height, yard_w, sail_h, billow, wave, emblem, flag_len):
    """cot buom Phap: buom soc xanh trang, hoa bach hop giua"""
    b.tube(V(f, 0, z), V(f, 0, z + height), 1.7, .8, 'shaft', n=8)
    top = z + height - 6
    co, si = math.cos(.55), math.sin(.55)

    def turn(p): return (f + (p[0] - f) * co - p[1] * si, (p[0] - f) * si + p[1] * co, p[2])
    b.tube(V(*turn((f + 1.4, -yard_w, top))), V(*turn((f + 1.4, yard_w, top))), .9, .9, 'leather', n=6)
    cols, rows = 14, 10

    def pt(i, j):
        u, v = i / cols, j / rows
        return (f + 1.8 + billow * math.sin(math.pi * (.12 + v * .76)) * math.sin(math.pi * (.08 + u * .84)),
                (u * 2 - 1) * yard_w * (1 - .1 * v), top - sail_h * v + (.6 * math.sin(u * 6 + wave) if j == rows else 0))
    for i in range(cols):
        for j in range(rows):
            m = 'team' if (i // 2) % 2 == 0 else 'sail'
            if emblem and 4 <= i < 10 and 2 <= j < 8: m = 'team'
            b.add([b.w(turn(p)) for p in (pt(i, j), pt(i + 1, j), pt(i + 1, j + 1), pt(i, j + 1))], [[0, 1, 2, 3]], m)
    if emblem:
        c = V(*turn((f + 2.6 + billow, 0, top - sail_h * .5)))
        before = set(bpy.context.scene.collection.objects)
        fleur(b, V(f + 2.6 + billow, 0, top - sail_h * .5), 'f', sail_h / 11)
        pivot = b.w((f, 0, 0))
        quay = Matrix.Translation(pivot) @ Matrix.Rotation(.55, 4, 'Z') @ Matrix.Translation(-pivot)
        for o in set(bpy.context.scene.collection.objects) - before: o.data.transform(quay)
    for side in (-1, 1):
        b.tube(V(f, 0, z + height), V(f - 6, side * yard_w * .9, z), .22, .22, 'rope', n=4)
    U.pennant(b, V(f, 0, z + height - 1), 8, flag_len, wave)


def french_ship(b, big, anim, k):
    half, beam, height, lift = (46, 14, 11, 9) if big else (36, 10, 7.5, 7)
    wave = 2 * math.pi * k / 4 if anim == 'walk' else 1
    bob = .9 * math.sin(wave) if anim == 'walk' else 0
    keep = b.warp; b.size = 1.18
    b.warp = lambda p: (p[0], p[1], p[2] + bob * (.4 + p[0] / half * .6))
    U.hull(b, half, beam, height, lift)
    billow = 5.5 + (1.2 * math.sin(wave) if anim == 'walk' else 0)
    U.castle(b, half * .66, half * .34, beam * 1.25, height + 1, 5)
    U.castle(b, -half * .66, half * .42, beam * 1.45, height + 1, 10 if big else 5)
    b.tube(V(half * .92, 0, height + 8), V(half * 1.32, 0, height + 17), 1.0, .6, 'shaft', n=6)
    for side in (-1, 1):
        for i in range(7):                                   # khien tron doc man
            f = -half * .55 + i * half * .18
            w = beam * max(.04, 1 - abs(f / half) ** 2.2)
            b.ball(V(f, side * (w + .8), height + .8), 2.6, .8, 2.6, 'team', n=10); b.ball(V(f, side * (w + 1.5), height + .8), .9, .5, .9, 'gold', n=8)
    if big:
        sail(b, 1, height, 58, 18, 26, billow, wave, True, 15)
        sail(b, 25, height, 45, 12, 19, billow * .8, wave + 1, False, 11)
        sail(b, -25, height + 10, 36, 10, 15, billow * .7, wave + 2, False, 11)
        for side in (-1, 1):
            b.box(V(-half * .9, side * beam * .5, height + 7), 8, 1.4, 7, 'gold')
            for i in range(6):
                f = -22 + i * 8.5; w = beam * max(.04, 1 - abs(f / half) ** 2.2); z = height * .6 + 1
                b.box(V(f, side * w * .97, z), 3.4, 1.2, 3.2, 'black')
                rec = 1.6 if anim == 'fire' and k in (2, 3) else 0
                b.tube(V(f, side * (w - 2), z), V(f, side * (w + 3.4 - rec), z), 1.25, 1.0, 'black', n=7)
                if anim == 'fire' and k >= 1 and i % 2 == 0:
                    if k <= 2: b.ball(V(f, side * (w + 8), z), 3.4, 5.6, 3.4, 'flash', smooth=False, n=7)
                    else:
                        r = 1.6 + (k - 2) * .9
                        b.ball(V(f - (k - 2), side * (w + 7 + (k - 2) * 2.5), z + (k - 2) * 1.4), r, r, r, 'smoke', smooth=False, n=7)
    else:
        sail(b, 0, height, 46, 15, 23, billow, wave, True, 12)
        for side in (-1, 1):                                 # mai cheo
            for i in range(8):
                f = -20 + i * 5.6; w = beam * max(.04, 1 - abs(f / half) ** 2.2)
                s = math.sin(wave + i * .25) if anim == 'walk' else 0
                lift_ = max(0, math.cos(wave)) * 2.5 if anim == 'walk' else 0
                b.tube(V(f, side * w * .8, height - 1), V(f - 5 * s, side * (w + 12), .5 + lift_), .55, .55, 'shaft', n=5)
                b.box(V(f - 5.4 * s, side * (w + 13), .5 + lift_), 2.6, 2.2, .5, 'tan')
        base = V(half * .68, 0, height + 7)                  # no lon o mui
        rec = keys(k / 5, 0, 0, 3.5, 2.4, 1, 0) if anim == 'fire' else 0
        b.tube(base, base + V(0, 0, 3), 1.4, 1.2, 'leather', n=8); head = base + V(-rec, 0, 4)
        b.tube(head + V(-7, 0, 0), head + V(7, 0, 0), 1.2, 1.0, 'shaft', n=6)
        for side in (-1, 1): b.tube(head + V(5, 0, 0), head + V(0, side * 8, 0), .9, .6, 'iron', n=6)
        if anim != 'fire' or k < 2: b.tube(head + V(-5, 0, 1), head + V(10, 0, 1), .6, .6, 'blade', n=5)
        elif k < 5: b.tube(head + V(8 + (k - 2) * 9, 0, 1.5), head + V(20 + (k - 2) * 9, 0, 1.5), .8, .1, 'blade', n=5)
    b.warp = keep
    if anim == 'walk': U.wake(b, half, beam, k)


def town_wagon(b, french, anim, k):
    """xe nha o hai ngua keo, bien thanh Town Center"""
    spin, jolt, phase = walking(anim, k)
    coat, mane = ('pale', 'palemane') if french else ('horse', 'mane')

    def build():
        U.wagon(b, 17, 9, 10 + jolt, 7.5, spin)
        z = 12.4 + jolt
        b.box(V(-3, 0, z + 5), 28, 17, 10, 'tan' if french else 'shaft')
        for side in (-1, 1):
            for f in (-16.6, -7, 3, 10.6): b.box(V(f, side * 8.7, z + 5), 1.4, .7, 10.4, 'leather')
            for f in (-11.5, -2, 7): b.box(V(f, side * 8.7, z + 6), 4, .6, 4, 'black'); b.box(V(f, side * 9, z + 8.4), 5, .8, 1, 'gold')
            b.box(V(-3, side * 9, z + 1), 28, .8, 2.6, 'team')
        b.box(V(11.4, 0, z + 4), .8, 7, 8, 'leather')
        if french:                                           # mui bat vom xanh
            n = 8
            for i in range(n):
                a0, a1 = math.pi * i / n, math.pi * (i + 1) / n
                p = lambda f, a: V(f, -10 * math.cos(a), z + 10 + 10 * math.sin(a))
                b.slab([p(-18, a0), p(12, a0), p(12, a1), p(-18, a1)], (0, 0, .9), 'team')
                for f in (-18, -8, 2, 12): b.tube(p(f, a0), p(f, a1), .8, .8, 'gold', n=5)
            for side in (-1, 1): fleur(b, V(-3, side * 10.4, z + 13.5), 's', 1.5)
        else:                                                # mai ngoi hai doc kieu Anh
            for side in (-1, 1):
                b.slab([V(-19, side * 11, z + 9.5), V(13, side * 11, z + 9.5), V(13, 0, z + 20), V(-19, 0, z + 20)], (0, 0, 1.4), 'team')
                for i in range(1, 4):
                    u = i / 4
                    b.tube(V(-19.2, side * 11 * (1 - u), z + 11 + 10.5 * u), V(13.2, side * 11 * (1 - u), z + 11 + 10.5 * u), .45, .45, 'white', n=4)
            b.tube(V(-19.5, 0, z + 21), V(13.5, 0, z + 21), 1.2, 1.2, 'shaft', n=6)
            for f in (-19, 13): b.slab([V(f, -9, z + 10), V(f, 9, z + 10), V(f, 0, z + 19.5)], (.6, 0, 0), 'shaft')
        b.box(V(-9, 5, z + 21), 3.4, 3.4, 9, 'iron')          # ong khoi
        b.box(V(15.5, 0, z + 2), 5, 14, 1.6, 'leather')       # ghe danh xe
        U.pennant(b, V(-18, -8, z + 9), 18, 10, phase or 1)
        for side in (-1, 1): b.tube(V(17, side * 2.6, 10), V(40, side * 2.6, 12), .8, .8, 'shaft', n=6)
        keep = b.warp
        for side in (-1, 1):
            b.warp = lambda p, side=side: (p[0] * .9 + 36, p[1] * .9 + side * 7.2, p[2] * .9)
            U.horse(b, None if phase is None else phase + (side > 0) * 1.6, 0, 'stand', coat, mane, emblem=None)
        b.warp = keep
        for side in (-1, 1): b.tube(V(19, side * 3, z + 9), V(46, side * 7, 24), .35, .35, 'black', n=4)
    scaled(build, .95)
    at = V(15 * .95, 0, 8)
    U.crewman(b, at, at + V(9, 0, 13), 'kettle', .1)


# ---------------------------------------------------------------- dang ky vao units.py
U.hands, U.weapon, U.soldier, U.soldier_down, U.knight = hands, weapon, soldier, soldier_down, knight
U.MOUNTED.update(('frpa', 'frch'))
U.INFANTRY.update(frml=112, frma=112, frar=112, frtx=112, frfu=112, frpa=144, frch=160)
U.VEHICLES.update(frrm=(208, ram), frbc=(224, bombard), frwg=(256, lambda b, a, k: french_ship(b, False, a, k)),
                  frlc=(288, lambda b, a, k: french_ship(b, True, a, k)),
                  enmcv=(240, lambda b, a, k: town_wagon(b, False, a, k)), frmcv=(240, lambda b, a, k: town_wagon(b, True, a, k)))
U.NOFIRE.update(('enmcv', 'frmcv'))

if __name__ == '__main__': U.main(sys.argv[1:])
