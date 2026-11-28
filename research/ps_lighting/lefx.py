"""Build arbitrary Lighting Effects descriptors (from the Default preset as template) and render them in Photoshop."""
import copy, os, struct, io
import numpy as np
from PIL import Image
from ple_desc import load, dump, PLE_DIR
import psrun

HERE = os.path.dirname(os.path.abspath(__file__))
TEMPLATE = load(os.path.join(PLE_DIR, 'Default.ple'))
K = lambda s: s.encode() if isinstance(s, str) else s


def setv(d, key, v):
    key = K(key); old = d[key]
    d[key] = type(old)(v)


def matrix(pos, tar):
    p, t = np.array(pos, float), np.array(tar, float)
    z = p - t; n = np.linalg.norm(z); z = z / n if n > 1e-9 else np.array([0, 0, 1.0])
    up = np.array([0, 0, 1.0]) if abs(z[2]) < 0.99 else np.array([0, 1.0, 0])
    x = np.cross(up, z); x /= np.linalg.norm(x); y = np.cross(z, x)
    M = np.array([[*x, 0], [*y, 0], [*z, 0], [*p, 1]], np.float32)
    return M.astype('<f4').tobytes()


def light(typ=2, pos=(256, 256, 100), tar=None, rgb=(1, 1, 1), mult=1.0, afpw=3.0, hots=2.0, falloff=90.0, on=True, afon=None):
    L = copy.deepcopy(TEMPLATE[b'k3DLights'][0])
    if tar is None: tar = (pos[0], pos[1], pos[2] - 1)
    setv(L, 'Type', typ); setv(L, 'ison', on); setv(L, 'mult', mult)
    for k, v in zip(['Rd  ', 'Grn ', 'Bl  '], rgb): setv(L, k, float(v))
    for k, v in zip(['X   ', 'Y   ', 'Z   '], pos): setv(L, k, float(v))
    for k, v in zip(['tarx', 'tary', 'tarz'], tar): setv(L, k, float(v))
    setv(L, 'hots', hots); setv(L, 'FlOf', falloff); setv(L, 'afpw', afpw)
    setv(L, 'afon', (typ == 1) if afon is None else afon)
    m = L[b'key3DMatrix']; md = m[b'key3DMatrixData']
    m[b'key3DMatrixData'] = type(md)(matrix(pos, tar))
    return L


def desc(lights, Glos=0, Mtrl=0, Exps=0, AmbB=0, AmbC=(255, 255, 255), BmpA=0, BmpC='None', W=512, H=512):
    d = copy.deepcopy(TEMPLATE)
    d[b'k3DLights']._items = list(lights)
    for k, v in [('Glos', Glos), ('Mtrl', Mtrl), ('Exps', Exps), ('AmbB', AmbB), ('BmpA', BmpA)]: setv(d, k, v)
    for k, v in zip(['Rd  ', 'Grn ', 'Bl  '], AmbC): setv(d[b'AmbC'], k, float(v))
    set_bump(d, '无' if BmpC == 'None' else BmpC)
    setv(d, 'Wdth', float(W)); setv(d, 'Hght', float(H))
    return dump(d)


def set_bump(d, name):
    nm = d[b'BmpC']._items[0]
    nm.value = name + '\x00'


def render(jobs, tag):
    """jobs: list of (input_png, desc_bytes, name) -> dict name -> float array"""
    outdir = os.path.join(HERE, 'out', tag); os.makedirs(outdir, exist_ok=True)
    pj = [(inp, ds, os.path.join(outdir, nm + '.png')) for inp, ds, nm in jobs]
    log = psrun.run(pj)
    bad = [l for l in str(log).split('\n') if l.startswith('ERR')]
    if bad: print('\n'.join(bad))
    res = {}
    for _, _, o in pj:
        if os.path.exists(o): res[os.path.basename(o)[:-4]] = np.array(Image.open(o).convert('RGB'), np.float32)
    return res


def flat(v, W=512, H=512, name=None):
    p = os.path.join(HERE, name or 'in_flat_%d_%dx%d.png' % (v if np.isscalar(v) else hash(tuple(v)) % 999, W, H))
    a = np.zeros((H, W, 3), np.uint8); a[:] = v
    Image.fromarray(a).save(p); return p
