"""Fit height->normal scale k(BmpA) from bumpR renders (G channel = constant albedo 128, infinite light from the left 45deg)."""
import numpy as np, glob, os
from PIL import Image
from scipy.optimize import minimize_scalar
h = np.array(Image.open('in_bump_r.png'), np.float32)[..., 0] / 255
L = np.array([-0.7071, 0, 0.7071])
def shade(k, kind='central', h=h):
    if kind == 'central':
        gx = np.zeros_like(h); gx[:, 1:-1] = (h[:, 2:] - h[:, :-2]) / 2
        gy = np.zeros_like(h); gy[1:-1] = (h[2:] - h[:-2]) / 2
    elif kind == 'forward':
        gx = np.zeros_like(h); gx[:, :-1] = h[:, 1:] - h[:, :-1]
        gy = np.zeros_like(h); gy[:-1] = h[1:] - h[:-1]
    elif kind == 'sobel':
        import cv2
        gx = cv2.Sobel(h, cv2.CV_32F, 1, 0, ksize=3) / 8; gy = cv2.Sobel(h, cv2.CV_32F, 0, 1, ksize=3) / 8
    nx, ny, nz = -k * gx, k * gy, np.ones_like(h)      # image y down -> PS y up
    n = np.sqrt(nx ** 2 + ny ** 2 + nz ** 2)
    return np.clip((nx * L[0] + ny * L[1] + nz * L[2]) / n, 0, None) / 0.7071
for f in sorted(glob.glob('out/bump2/bR_a*.png')) + ['out/bump/bumpR_inf_a10.png', 'out/bump/bumpR_inf_a50.png']:
    G = np.array(Image.open(f).convert('RGB'), np.float32)[..., 1]
    r = G / np.median(G)
    m = np.zeros_like(G, bool); m[40:220, 40:220] = True; m[70:186, 300:460] = True    # gaussian + ramp
    for kind in ('central', 'sobel'):
        res = minimize_scalar(lambda k: np.mean((shade(k, kind)[m] - r[m]) ** 2), bounds=(0, 400), method='bounded')
        k = res.x; e = np.sqrt(res.fun)
        st = shade(k, kind)[380, 128:132]
        print('%-22s %-8s k=%7.2f rmse %.4f | step model %s obs %s' % (os.path.basename(f)[:-4], kind, k, e, (st * np.median(G)).round().astype(int).tolist(), G[380, 128:132].astype(int).tolist()))
