"""More bump data for fitting the height->normal model: bumpR pattern (albedo constant in G/B), several BmpA, two image sizes."""
import numpy as np, os
from PIL import Image
from lefx import *
p2 = os.path.join(HERE, 'in_bump_r.png')
a = np.array(Image.open(p2))
p3 = os.path.join(HERE, 'in_bump_r256.png'); Image.fromarray(a[::2, ::2]).save(p3)
inf_left = lambda: light(3, (0, 0, 0), tar=(0.7071, 0, -0.7071))
inf_top = lambda: light(3, (0, 0, 0), tar=(0, -0.7071, -0.7071))   # direction -y in PS space (= towards image bottom?)
jobs = []
for A in (1, 3, 5, 25, 100):
    jobs.append((p2, desc([inf_left()], BmpA=A, BmpC='红'), 'bR_a%d' % A))
for A in (10, 50):
    jobs.append((p3, desc([inf_left()], BmpA=A, BmpC='红', W=256, H=256), 'bR256_a%d' % A))
jobs.append((p2, desc([inf_top()], BmpA=25, BmpC='红'), 'bR_top_a25'))
jobs.append((p2, desc([inf_left()], BmpA=25, BmpC='绿'), 'bR_green_a25'))
render(jobs, 'bump2')
