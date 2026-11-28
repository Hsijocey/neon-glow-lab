from lefx import *
jobs = []
for (W, H) in [(600, 900), (300, 600), (400, 500)]:
    jobs.append((flat(128, W, H), desc([light(2, (100, 400, 60))]), 'map_pt_%dx%d' % (W, H)))
render(jobs, 'map')
