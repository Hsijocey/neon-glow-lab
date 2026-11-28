"""Portrait test of texture + height: same settings in real Photoshop and in the reimplementation."""
import os, math
import numpy as np
from PIL import Image
from lefx import desc, light, render, HERE
from lerender import render as myrender

src = Image.open(r'C:\Users\Lyu\ClaudeAgent\psd-look\refs\pairs\burns_57_src.png').convert('RGBA')
src = src.resize((640, round(640 * src.height / src.width)), Image.LANCZOS)
bg = Image.new('RGBA', src.size, (64, 64, 64, 255)); bg.alpha_composite(src)
inp = os.path.join(HERE, 'in_portrait.png'); bg.convert('RGB').save(inp)
az, el = 135, 35
s = (math.cos(math.radians(el)) * math.cos(math.radians(az)), math.cos(math.radians(el)) * math.sin(math.radians(az)), math.sin(math.radians(el)))
dirv = tuple(-v for v in s)
MULT, AMB = 45 / 25, 15
HEIGHTS = (0, 15, 40, 100)
jobs = [(inp, desc([light(3, (0, 0, 0), tar=dirv, mult=MULT)], AmbB=AMB, BmpA=h, BmpC='红' if h else 'None'), 'por_h%d' % h) for h in HEIGHTS]
R = render(jobs, 'portrait')
img = np.array(Image.open(inp).convert('RGB'), np.float32) / 255
rows = []
for h in HEIGHTS:
    ps = np.array(Image.open(os.path.join(HERE, 'out', 'portrait', 'por_h%d.png' % h)).convert('RGB'), np.float32) / 255
    me = myrender(img, [dict(type='infinite', dir=dirv, mult=MULT)], AmbB=AMB, BmpA=h, bump=img[..., 0] if h else None)
    e = np.abs(me - ps) * 255
    print('height %3d: mine vs PS  MAE %.2f  p99 %.1f  max %.0f' % (h, e.mean(), np.percentile(e, 99), e.max()))
    rows.append((ps, me))
np.save(os.path.join(HERE, 'portrait_dir.npy'), np.array(dirv))
