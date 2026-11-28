import numpy as np
from lefx import *
g = flat(128)
jobs = [(g, desc([light(2, (100, 150, 50))]), 'pt_100_150_50'),
        (g, desc([light(2, (100, 150, 50))], AmbB=0), 'pt_dup'),
        (g, desc([light(2, (400, 300, 100))]), 'pt_400_300_100'),
        (g, desc([]), 'nolight'),
        (g, desc([light(2, (256, 256, 100), on=False)]), 'off')]
R = render(jobs, 'coords')
for k, a in R.items():
    L = a[..., 0]; y, x = np.unravel_index(np.argmax(L), L.shape)
    print(k, 'min %.0f max %.0f at (x=%d,y=%d)' % (L.min(), L.max(), x, y), 'corner', L[0, 0], L[-1, -1], 'row profile', L[y, ::64].astype(int).tolist())
