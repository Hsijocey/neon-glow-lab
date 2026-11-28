"""Presets on a 817x622 photo: test how PS maps the 512x512 preset coordinates to the image."""
import glob, os, sys, json
import numpy as np
from PIL import Image
from ple_desc import load, PLE_DIR
from lerender import render, from_desc_json
sys.path.insert(0, r'C:\Users\Lyu\ClaudeAgent\psd-look\wburns')
from inspect2 import cv
img = np.array(Image.open('../user_color.png').convert('RGB'), np.float32) / 255
H, W = img.shape[:2]
hyp = {'sx,sy,sz=W/512,H/512,?': None}
res = {}
for f in sorted(glob.glob(os.path.join(PLE_DIR, '*.ple'))):
    key = 'preset_' + os.path.basename(f)[:-4].replace(' ', '_').replace("'", '')
    ref = np.array(Image.open('out/presets/%s.png' % key).convert('RGB'), np.float32) / 255
    D = load(f); d = cv(D)
    import struct
    for i, Lo in enumerate(D[b'k3DLights']):
        rd = Lo[b'key3DMatrix'][b'key3DMatrixData']; rb = rd.value if hasattr(rd, 'value') else bytes(rd)
        d['k3DLights'][i]['key3DMatrix']['key3DMatrixDataFloats'] = struct.unpack('<16f', bytes(rb)[:64])
    kw = from_desc_json(d)
    s = W / 512
    mp = lambda p: (W / 2 + (p[0] - 256) * s, H / 2 + (p[1] - 256) * s, p[2] * s)
    for L in kw['lights']:
        if L['type'] != 'infinite':
            L['pos'] = mp(L['pos'])
            if 'tar' in L: L['tar'] = mp(L['tar'])
    out = render(img, **kw)
    e = np.abs(out - ref) * 255
    res[key] = e.mean()
    print('%-34s MAE %.2f  p95 %.1f  max %.0f' % (key, e.mean(), np.percentile(e, 95), e.max()))
    if key in ('preset_Default', 'preset_RGB_Lights', 'preset_Five_Lights_Down', 'preset_Crossing'):
        Image.fromarray((np.concatenate([ref, out, np.clip(np.abs(out - ref) * 8, 0, 1)], 1) * 255).astype(np.uint8)).save('cmp_%s.png' % key)
print('mean MAE %.2f' % np.mean(list(res.values())))