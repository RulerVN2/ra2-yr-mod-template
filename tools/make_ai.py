"""Sinh mod/aimod.ini: doi quan va dieu kien tan cong cua may (AI) cho Anh va Phap.
Chay:  python3 tools/make_ai.py        (ghi de mod/aimod.ini; sua doi hinh thi sua bang TEAMS o duoi)
Phan xay can cu (AIBuildThis, [AI] BuildPower...) nam trong mod/rulesmod.ini.
"""
import os

# (ten, cong trinh phai co, [(so luong, don vi)], kieu, so doi toi da, trong so)
TEAMS = {
    'British': [
        ('Giu nha', 'ENBR', [(3, 'ENLS'), (3, 'ENLB')], 'giu', 2, 40),
        ('Dot dau', 'ENBR', [(5, 'ENLS'), (4, 'ENLB')], 'danh', 2, 40),
        ('Ky si', 'ENBS', [(4, 'ENKT'), (4, 'ENXB')], 'danh', 2, 50),
        ('Cong thanh', 'ENSW', [(2, 'ENOS'), (4, 'ENBM')], 'danh', 1, 50),
        ('Nang', 'ENUN', [(4, 'ENAB'), (4, 'ENKT'), (2, 'ENWW')], 'danh', 2, 60),
    ],
    'French': [
        ('Giu nha', 'FRBR', [(3, 'FRMA'), (3, 'FRAR')], 'giu', 2, 40),
        ('Dot dau', 'FRBR', [(3, 'FRMA'), (2, 'FRML'), (4, 'FRAR')], 'danh', 2, 40),
        ('Ky binh', 'FRBS', [(4, 'FRCH'), (4, 'FRTX')], 'danh', 2, 50),
        ('Cong thanh', 'FRSW', [(2, 'FRRM'), (4, 'FRMA')], 'danh', 1, 50),
        ('Nang', 'FRUN', [(3, 'FRPA'), (4, 'FRFU'), (2, 'FRBC')], 'danh', 2, 60),
    ],
}
SIDE = {'British': 1, 'French': 2}                      # cot "phe" cua AITriggerTypes: 1 = GDI, 2 = Nod
SCRIPT = {'giu': ['11,11'], 'danh': ['53,1', '0,2', '0,1']}   # 11 = canh gac; 53 = tap ket gan dich; 0 = tan cong (2 nha, 1 bat ky)


def sinh():
    ds = {k: [] for k in ('TaskForces', 'ScriptTypes', 'TeamTypes')}; triggers, body = [], []
    for ma, dong in SCRIPT.items():
        sid = f'KDSC-{ma.upper()}'; ds['ScriptTypes'].append(sid)
        body += [f'[{sid}]', f'Name=Kingdoms {ma}'] + [f'{i}={d}' for i, d in enumerate(dong)] + ['']
    for nuoc, teams in TEAMS.items():
        for i, (ten, can, quan, kieu, toi_da, w) in enumerate(teams):
            ma = f'KD{nuoc[:2].upper()}{i}'; tf, tm, tr = ma + '-F', ma + '-T', ma + '-R'
            ds['TaskForces'].append(tf); ds['TeamTypes'].append(tm)
            body += [f'[{tf}]', f'Name={nuoc} {ten}'] + [f'{j}={n},{u}' for j, (n, u) in enumerate(quan)] + ['Group=-1', '']
            giu = 'yes' if kieu == 'giu' else 'no'
            body += [f'[{tm}]', f'Name={nuoc} {ten}', f'Max={toi_da}', 'Full=no', f'Group=-1', f'House=<none>',
                     f'Script=KDSC-{kieu.upper()}', f'TaskForce={tf}', 'Priority=5', 'TechLevel=0', 'VeteranLevel=1',
                     'Autocreate=yes', 'Recruiter=no', 'LooseRecruit=yes', 'Reinforce=yes', 'Prebuild=no', 'Aggressive=yes',
                     'Suicide=no', 'Loadable=no', 'Whiner=no', 'Droppod=no', 'Annoyance=no', 'GuardSlower=no',
                     'AvoidThreats=no', 'IonImmune=no', 'OnTransOnly=no', 'UseTransportOrigin=no', 'OnlyTargetHouseEnemy=no',
                     'TransportsReturnOnUnload=no', 'AreTeamMembersRecruitable=yes', 'MindControlDecision=0', f'IsBaseDefense={giu}', '']
            # ten,doi,nuoc,tech,dieu kien 1 = "minh co >= 1 cong trinh",cong trinh,so sanh,trong so,min,max,skirmish,0,phe,giu nha,doi 2,de,vua,kho
            dk = '0100000003000000' + '0' * 48
            triggers.append(f'{tr}={nuoc} {ten},{tm},{nuoc},1,1,{can},{dk},{w}.000000,10.000000,70.000000,1,0,{SIDE[nuoc]},{int(kieu == "giu")},<none>,1,1,1')
    out = ['; File sinh boi tools/make_ai.py, dung sua tay.', '']
    for k, v in ds.items(): out += [f'[{k}]'] + [f'+={x}' for x in v] + ['']
    return '\n'.join(out + ['[AITriggerTypes]'] + triggers + [''] + body)


if __name__ == '__main__':
    p = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'mod', 'aimod.ini')
    open(p, 'w', encoding='ascii', newline='\n').write(sinh())
    print('da ghi', p)
