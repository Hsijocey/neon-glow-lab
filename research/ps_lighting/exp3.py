"""Calibration batch: render many single-variable variations in real Photoshop; outputs in out/cal/."""
import numpy as np, json, os
from lefx import *

ins = {v: flat(v) for v in (32, 64, 128, 192, 255)}
g = ins[128]
P = lambda **kw: light(2, (256, 256, 100), **kw)
jobs = []
# E1 albedo linearity
for v, p in ins.items(): jobs.append((p, desc([P()]), 'alb_%d' % v))
# E2 intensity
for m in (0.25, 0.5, 2.0, 4.0, -1.0): jobs.append((g, desc([P(mult=m)]), 'mult_%g' % m))
# E3 light colour
jobs.append((g, desc([P(rgb=(1, .5, .25))]), 'col_1_05_025'))
# E4 ambience / colorize
for a in (-50, 30, 100): jobs.append((g, desc([P()], AmbB=a), 'amb_%d' % a))
jobs.append((g, desc([], AmbB=50), 'amb50_nolight'))
jobs.append((g, desc([P()], AmbB=50, AmbC=(255, 128, 0)), 'amb50_orange'))
jobs.append((g, desc([P()], AmbC=(255, 128, 0)), 'amb0_orange'))
# E5 exposure
for e in (-50, 50, 100): jobs.append((g, desc([P()], Exps=e), 'exp_%d' % e))
# E6 gloss / metallic
for gl in (-100, 50, 100): jobs.append((g, desc([P()], Glos=gl), 'glos_%d' % gl))
for mt in (-100, 50, 100): jobs.append((g, desc([P()], Mtrl=mt), 'mtrl_%d' % mt))
jobs.append((g, desc([P()], Glos=100, Mtrl=100), 'glos100_mtrl100'))
jobs.append((g, desc([P()], Glos=100, Mtrl=-100), 'glos100_mtrlm100'))
# E7 spot: straight down at centre, vary afpw / FlOf / hots
S = lambda **kw: light(1, (256, 256, 150), tar=(256, 256, 0), **kw)
for a in (1, 3, 10, 30): jobs.append((g, desc([S(afpw=a)]), 'spot_afpw_%g' % a))
for fo in (30, 60): jobs.append((g, desc([S(afpw=3, falloff=fo)]), 'spot_fo_%g' % fo))
for h in (10, 30): jobs.append((g, desc([S(afpw=3, hots=h)]), 'spot_hots_%g' % h))
jobs.append((g, desc([S(afpw=3, afon=False)]), 'spot_afoff'))
jobs.append((g, desc([light(1, (100, 256, 120), tar=(300, 256, 0), afpw=3)]), 'spot_tilt'))
# E8 infinite light directions (target = direction vector)
for nm, dv in [('down', (0, 0, -1)), ('x45', (0.7071, 0, -0.7071)), ('y45', (0, 0.7071, -0.7071))]:
    jobs.append((g, desc([light(3, (0, 0, 0), tar=dv)]), 'inf_' + nm))
# point light height
for z in (25, 200, 400): jobs.append((g, desc([light(2, (256, 256, z))]), 'pt_z%d' % z))
print(len(jobs), 'jobs')
R = render(jobs, 'cal')
print('rendered', len(R))
