"""Gloss / Metallic grid: albedo x light colour x gloss x metallic (point light at centre, z=100)."""
from lefx import *
alb = {'g64': flat(64), 'g192': flat(192), 'c': flat((200, 100, 50), name='in_c_200_100_50.png')}
jobs = []
for an, ap in alb.items():
    for gl in (-100, -50, 0, 50, 100):
        for mt in (-100, 0, 100):
            jobs.append((ap, desc([light(2, (256, 256, 100))], Glos=gl, Mtrl=mt), 'gm_%s_g%d_m%d' % (an, gl, mt)))
for gl in (-100, 0, 100):
    for mt in (-100, 0, 100):
        jobs.append((alb['c'], desc([light(2, (256, 256, 100), rgb=(0.3, 0.6, 1.0))], Glos=gl, Mtrl=mt), 'gmL_c_g%d_m%d' % (gl, mt)))
# exposure + ambience interaction, gloss + mult interaction
jobs.append((alb['g192'], desc([light(2, (256, 256, 100))], Exps=50, AmbB=30), 'exp50_amb30'))
jobs.append((alb['g192'], desc([light(2, (256, 256, 100), mult=0.5)], Glos=100), 'mult05_glos100'))
jobs.append((alb['g192'], desc([], Exps=50, AmbB=30), 'exp50_amb30_nolight'))
print(len(jobs))
render(jobs, 'gm')
