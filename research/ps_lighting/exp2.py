import copy, numpy as np
from lefx import *
g = flat(128)
T = TEMPLATE[b'k3DLights'][0]
def var(f):
    L = copy.deepcopy(T); f(L); return L
jobs = [
 (g, desc([copy.deepcopy(T)]), 'a_template'),
 (g, desc([copy.deepcopy(T)], AmbB=30), 'a_amb30'),
 (g, desc([var(lambda L: setv(L, 'mult', 2.0))]), 'b_mult2'),
 (g, desc([var(lambda L: (setv(L, 'X   ', 200.0), setv(L, 'tarx', 195.7)))]), 'c_pos_nomatrix'),
 (g, desc([var(lambda L: setv(L, 'Rd  ', 0.0))]), 'd_red0'),
]
R = render(jobs, 'bisect')
for k, a in R.items():
    L = a.mean(2); y, x = np.unravel_index(np.argmax(L), L.shape)
    print(k, 'mean', a.reshape(-1, 3).mean(0).round(1), 'max at', x, y, 'corner', a[0, 0])
