"""Texture channel + Height: bump test pattern; infinite light from the left at 45 deg and a point light; vary BmpA."""
import numpy as np, os
from PIL import Image
from lefx import *
H = W = 512
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
h = np.zeros((H, W), np.float32)
h += np.exp(-((xx - 128) ** 2 + (yy - 128) ** 2) / (2 * 30 ** 2))          # gaussian bump
h[64:192, 300:460] = np.clip((xx[64:192, 300:460] - 300) / 160, 0, 1)       # horizontal ramp (constant slope)
h[300:460, 60:200] = (xx[300:460, 60:200] > 130).astype(np.float32)         # hard step
h += 0.0 * xx
v = (np.clip(h, 0, 1) * 255).round().astype(np.uint8)
img = np.dstack([v, v, v])
p = os.path.join(HERE, 'in_bump.png'); Image.fromarray(img).save(p)
# second pattern: flat colour 128 with bump only in red channel -> isolates normal effect from albedo
img2 = np.dstack([v, np.full_like(v, 128), np.full_like(v, 128)])
p2 = os.path.join(HERE, 'in_bump_r.png'); Image.fromarray(img2).save(p2)
inf_left = lambda: light(3, (0, 0, 0), tar=(0.7071, 0, -0.7071))
jobs = []
for a in (0, 1, 5, 10, 25, 50, 100):
    jobs.append((p, desc([inf_left()], BmpA=a, BmpC='红'), 'bump_inf_a%d' % a))
for a in (0, 10, 50):
    jobs.append((p2, desc([inf_left()], BmpA=a, BmpC='红'), 'bumpR_inf_a%d' % a))
jobs.append((p, desc([inf_left()], BmpA=10, BmpC='None'), 'bump_inf_none'))
jobs.append((p, desc([light(3, (0, 0, 0), tar=(0, 0, -1))], BmpA=50, BmpC='红'), 'bump_down_a50'))
jobs.append((p, desc([light(2, (256, 256, 120))], BmpA=25, BmpC='红', Glos=100), 'bump_pt_a25_glos'))
render(jobs, 'bump')
