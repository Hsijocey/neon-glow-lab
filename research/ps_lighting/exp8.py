"""How PS maps preset light coords to other canvas sizes: flat gray, a single known point light (and spot) in a 512-space descriptor."""
from lefx import *
jobs = []
for (W, H) in [(512, 512), (256, 256), (1024, 512), (512, 1024), (817, 622)]:
    g = flat(128, W, H)
    jobs.append((g, desc([light(2, (100, 400, 60))]), 'map_pt_%dx%d' % (W, H)))                 # descriptor says 512x512
    jobs.append((g, desc([light(2, (100, 400, 60))], W=W, H=H), 'map_ptWH_%dx%d' % (W, H)))     # descriptor says W x H
    jobs.append((g, desc([light(1, (150, 350, 120), tar=(300, 200, 0), afpw=3)]), 'map_spot_%dx%d' % (W, H)))
render(jobs, 'map')
