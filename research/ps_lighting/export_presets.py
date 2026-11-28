"""Export the 17 PS presets as JS data (512x512 PS coordinates, y up) with UI-space values."""
import glob, os, json, struct, sys, math
import numpy as np
from ple_desc import load, PLE_DIR
sys.path.insert(0, r'C:\Users\Lyu\ClaudeAgent\psd-look\wburns')
from inspect2 import cv
ZH = {"2 O'clock Spotlight": '两点钟方向点光', 'Blue Omni': '蓝色全光源', 'Circle Of Light': '圆形光', 'Crossing Down': '向下交叉光', 'Crossing': '交叉光',
      'Default': '默认', 'Five Lights Down': '五处下射光', 'Five Lights Up': '五处上射光', 'Flashlight': '手电筒', 'Flood Light': '喷涌光',
      'Parallel Directional': '平行光', 'RGB Lights': 'RGB 光', 'Soft Direct Lights': '柔化直接光', 'Soft Omni': '柔化全光源', 'Soft Spotlight': '柔化点光',
      'Three Down': '三处下射光', 'Triple Spotlight': '三处点光'}
T = {1: 'spot', 2: 'point', 3: 'infinite'}
hot = lambda a: round(math.log((a - 1) / 0.6464 + 1) / 0.032, 3) if a > 1 else 0
out = []
for f in sorted(glob.glob(os.path.join(PLE_DIR, '*.ple'))):
    D = load(f); d = cv(D); name = os.path.basename(f)[:-4]
    Ls = []
    for i, L in enumerate(d['k3DLights']):
        rd = D[b'k3DLights'][i][b'key3DMatrix'][b'key3DMatrixData']; rb = rd.value if hasattr(rd, 'value') else bytes(rd)
        M = struct.unpack('<16f', bytes(rb)[:64])
        e = dict(type=T[L['Type']], on=bool(L['ison']), color='#%02x%02x%02x' % tuple(int(round(max(0, min(1, L[k])) * 255)) for k in ('Rd  ', 'Grn ', 'Bl  ')),
                 intensity=round(L['mult'] * 25, 3), hotspot=hot(L['afpw']) if L.get('afon', True) else 0)
        if e['type'] == 'infinite': e['dir'] = [round(-v, 5) for v in M[8:11]]
        else: e['pos'] = [round(v, 2) for v in M[12:15]]
        if e['type'] == 'spot': e['tar'] = [round(L['tarx'], 2), round(L['tary'], 2), round(L['tarz'], 2)]
        Ls.append(e)
    c = d['AmbC']
    out.append(dict(name=ZH.get(name, name), en=name, lights=Ls, gloss=d['Glos'], metallic=d['Mtrl'], exposure=d['Exps'], ambience=d['AmbB'],
                    colorize='#%02x%02x%02x' % tuple(int(round(c[k])) for k in ('Rd  ', 'Grn ', 'Bl  ')), height=d['BmpA']))
order = ['Default'] + [o['en'] for o in out if o['en'] != 'Default']
out.sort(key=lambda o: order.index(o['en']))
js = '/* Photoshop 2021 自带的 17 个光照效果预设（Presets/Lighting Effects/*.ple 解析），PS 坐标：512×512、y 向上；强度/聚光已换成界面数值 */\nconst LE_PRESETS = ' + json.dumps(out, ensure_ascii=False) + ';\n'
open(r'C:\Users\Lyu\ClaudeAgent\neon-glow-lab\lighting_presets.js', 'w', encoding='utf-8').write(js)
for o in out: print(o['name'], o['en'], [(L['type'], L['intensity'], L['hotspot']) for L in o['lights']], o['gloss'], o['metallic'], o['exposure'], o['ambience'], o['height'])
