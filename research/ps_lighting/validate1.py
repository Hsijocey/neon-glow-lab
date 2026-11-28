"""Compare the Python reimplementation against every calibration render (same parameters)."""
import numpy as np, os
from PIL import Image
from lerender import render
def ld(p): return np.array(Image.open(p).convert('RGB'), np.float32) / 255
def flatimg(v): a = np.zeros((512, 512, 3), np.float32); a[:] = np.array(v, np.float32) / 255; return a
pt = lambda **kw: dict(type='point', pos=(256, 256, 100), **kw)
spot = lambda **kw: dict(type='spot', pos=(256, 256, 150), tar=(256, 256, 0), **kw)
cases = []
for v in (32, 64, 128, 192, 255): cases.append(('cal/alb_%d' % v, flatimg(v), dict(lights=[pt()])))
g = flatimg(128)
for m in (0.25, 0.5, 2.0, 4.0, -1.0): cases.append(('cal/mult_%g' % m, g, dict(lights=[pt(mult=m)])))
cases.append(('cal/col_1_05_025', g, dict(lights=[pt(rgb=(1, .5, .25))])))
for a in (-50, 30, 100): cases.append(('cal/amb_%d' % a, g, dict(lights=[pt()], AmbB=a)))
cases.append(('cal/amb50_orange', g, dict(lights=[pt()], AmbB=50, AmbC=(255, 128, 0))))
for e in (-50, 50, 100): cases.append(('cal/exp_%d' % e, g, dict(lights=[pt()], Exps=e)))
for gl in (-100, 50, 100): cases.append(('cal/glos_%d' % gl, g, dict(lights=[pt()], Glos=gl)))
for mt in (-100, 50, 100): cases.append(('cal/mtrl_%d' % mt, g, dict(lights=[pt()], Mtrl=mt)))
for a in (1, 3, 10, 30): cases.append(('cal/spot_afpw_%g' % a, g, dict(lights=[spot(afpw=a)])))
for fo in (30, 60): cases.append(('cal/spot_fo_%g' % fo, g, dict(lights=[spot(afpw=3, FlOf=fo)])))
cases.append(('cal/spot_tilt', g, dict(lights=[dict(type='spot', pos=(100, 256, 120), tar=(300, 256, 0), afpw=3)])))
for nm, dv in [('down', (0, 0, -1)), ('x45', (0.7071, 0, -0.7071)), ('y45', (0, 0.7071, -0.7071))]:
    cases.append(('cal/inf_' + nm, g, dict(lights=[dict(type='infinite', dir=dv)])))
for z in (25, 200, 400): cases.append(('cal/pt_z%d' % z, g, dict(lights=[dict(type='point', pos=(256, 256, z))])))
alb = {'g64': flatimg(64), 'g192': flatimg(192), 'c': flatimg((200, 100, 50))}
for an, ap in alb.items():
    for gl in (-100, 0, 100):
        for mt in (-100, 0, 100): cases.append(('gm/gm_%s_g%d_m%d' % (an, gl, mt), ap, dict(lights=[pt()], Glos=gl, Mtrl=mt)))
for gl in (-100, 0, 100):
    for mt in (-100, 0, 100): cases.append(('gm/gmL_c_g%d_m%d' % (gl, mt), alb['c'], dict(lights=[pt(rgb=(0.3, 0.6, 1.0))], Glos=gl, Mtrl=mt)))
cases.append(('gm/exp50_amb30', alb['g192'], dict(lights=[pt()], Exps=50, AmbB=30)))
cases.append(('gm/mult05_glos100', alb['g192'], dict(lights=[pt(mult=0.5)], Glos=100)))
bimg = ld('in_bump_r.png'); bh = bimg[..., 0]
for A in (1, 3, 5, 25, 100): cases.append(('bump2/bR_a%d' % A, bimg, dict(lights=[dict(type='infinite', dir=(0.7071, 0, -0.7071))], BmpA=A, bump=bh)))
cases.append(('bump2/bR_top_a25', bimg, dict(lights=[dict(type='infinite', dir=(0, -0.7071, -0.7071))], BmpA=25, bump=bh)))
worst = []
for name, img, kw in cases:
    ref = ld(os.path.join('out', name + '.png'))
    out = render(img, **kw)
    e = np.abs(out - ref) * 255
    worst.append((e.mean(), name))
    print('%-26s MAE %.2f  p99 %.1f  max %.0f' % (name, e.mean(), np.percentile(e, 99), e.max()))
print('overall MAE %.3f' % np.mean([w[0] for w in worst]))
