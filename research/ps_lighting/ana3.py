import numpy as np, glob, os
from PIL import Image
D = 'out/cal'
def L(n): return np.array(Image.open(os.path.join(D, n + '.png')).convert('RGB'), np.float32)
yy, xx = np.mgrid[0:512, 0:512]
def prof(a, cx=256, cy=256, ch=None):
    r = np.hypot(xx + 0.5 - cx, yy + 0.5 - cy)
    out = []
    for r0 in (0, 25, 50, 100, 150, 200, 300):
        m = (r >= r0 - 2) & (r < r0 + 2)
        v = a[m].mean(0) if ch is None else a[m][:, ch].mean()
        out.append(np.round(v, 1).tolist())
    return out
for n in sorted(os.path.basename(p)[:-4] for p in glob.glob(D + '/*.png')):
    a = L(n)
    y, x = np.unravel_index(np.argmax(a.sum(2)), a.shape[:2])
    print('%-18s max@(%3d,%3d) %s | r0,25,50,100,150,200,300: %s' % (n, x, y, a[y, x].astype(int).tolist(),
          [p if isinstance(p, float) else [int(round(q)) for q in p] for p in prof(a)]))
