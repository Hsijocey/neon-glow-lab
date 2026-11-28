"""Reimplementation of Photoshop Lighting Effects (CC), reverse-engineered against PS 2021 renders.
out = clip( albedo*AmbB/100*AmbC + (1+Exps/100) * sum_lights mult*color*spot*( albedo*max(N.L,0) + specAmp*(N.H)^2*specColor ) )
  specAmp = 34/255 * (Glos+100)/200, specColor = mix(white, albedo, (Mtrl+100)/200)
  spot = cos(pi/2*(theta/(FlOf/2))^afpw) inside the cone, 0 outside
  N = normalize(-k*dh/dx, -k*dh/dy, 1), k = 0.39*BmpA, h = texture channel 0..1, central differences
  camera at (W/2, H/2, max(W,H)/2/tan(15deg)); PS light coords: x right, y up (image y = H - Y)."""
import numpy as np

CAM_TAN = np.tan(np.radians(15))


def render(img, lights, Glos=0, Mtrl=0, Exps=0, AmbB=0, AmbC=(255, 255, 255), BmpA=0, bump=None, scale=(1, 1, 1)):
    """img: HxWx3 float 0..1. lights: dicts with type ('point'|'spot'|'infinite'), pos (x,y,z in PS coords), tar, rgb (0..1), mult, afpw, FlOf.
    scale: (sx, sy, sz) applied to PS coordinates (descriptor Wdth/Hght -> image size)."""
    H, W = img.shape[:2]
    xx, yy = np.meshgrid(np.arange(W) + 0.5, np.arange(H) + 0.5)
    P = np.stack([xx, H - yy, np.zeros_like(xx)], -1)
    # normals
    if bump is not None and BmpA:
        k = 0.39 * BmpA
        gx = (np.roll(bump, -1, 1) - np.roll(bump, 1, 1)) / 2      # edges wrap around (measured in PS)
        gy = (np.roll(bump, -1, 0) - np.roll(bump, 1, 0)) / 2
        N = np.stack([-k * gx, k * gy, np.ones_like(bump)], -1)
        N /= np.linalg.norm(N, axis=-1, keepdims=True)
    else:
        N = np.zeros((H, W, 3)); N[..., 2] = 1
    cam = np.array([W / 2, H / 2, max(W, H) / 2 / CAM_TAN])
    V = cam - P; V /= np.linalg.norm(V, axis=-1, keepdims=True)
    acc = np.zeros_like(img)
    specAmp = 34 / 255 * (Glos + 100) / 200
    mt = (Mtrl + 100) / 200
    specCol = (1 - mt) + mt * img
    s = np.array(scale, float)
    for L in lights:
        col = np.array(L.get('rgb', (1, 1, 1)), float) * L.get('mult', 1.0)
        if L['type'] == 'infinite':
            d = np.array(L.get('dir', L.get('tar')), float); d /= np.linalg.norm(d)
            Lv = np.broadcast_to(-d, P.shape).copy(); spot = 1.0
        else:
            lp = np.array(L['pos'], float) * s
            Lv = lp - P; Lv /= np.linalg.norm(Lv, axis=-1, keepdims=True)
            spot = 1.0
            if L['type'] == 'spot':
                ax = np.array(L['tar'], float) * s - lp if 'tar' in L else np.array(L['dir'], float) * s; ax = ax / np.linalg.norm(ax)
                c = np.clip(-(Lv @ ax), -1, 1); th = np.degrees(np.arccos(c))
                tc = L.get('FlOf', 90) / 2
                t = th / tc
                spot = np.where(t < 1, np.cos(np.pi / 2 * np.clip(t, 0, 1) ** L.get('afpw', 3.0)), 0)[..., None]
        NL = np.clip((N * Lv).sum(-1, keepdims=True), 0, None)
        Hh = Lv + V; Hh /= np.linalg.norm(Hh, axis=-1, keepdims=True)
        NH = np.clip((N * Hh).sum(-1, keepdims=True), 0, None)
        acc += col * spot * (img * NL + specAmp * NH ** 2 * specCol * (NL > 0))
    amb = img * (AmbB / 100) * (np.array(AmbC, float) / 255)
    return np.clip(amb + (1 + Exps / 100) * acc, 0, 1)


def from_desc_json(d):
    """convert a parsed .ple/Fltr descriptor dict (cv output) to render kwargs"""
    T = {1: 'spot', 2: 'point', 3: 'infinite'}
    lights = []
    for L in d['k3DLights']:
        if not L.get('ison', True): continue
        M = L['key3DMatrix'].get('key3DMatrixDataFloats')
        if M is None:
            import struct; raw = L['key3DMatrix']['key3DMatrixData']
            raw = raw if isinstance(raw, bytes) else raw.encode('latin1')
            M = struct.unpack('<16f', raw[:64])
        pos = tuple(M[12:15]); axis = tuple(-np.array(M[8:11]))
        tar = (L['tarx'], L['tary'], L['tarz'])
        lights.append(dict(type=T[L['Type']], pos=pos, dir=axis, **({'tar': tar} if T[L['Type']] == 'spot' else {}), rgb=(L['Rd  '], L['Grn '], L['Bl  ']),
                           mult=L['mult'], afpw=L['afpw'] if L.get('afon', True) else 1.0, FlOf=L['FlOf']))
    return dict(lights=lights, Glos=d['Glos'], Mtrl=d['Mtrl'], Exps=d['Exps'], AmbB=d['AmbB'],
                AmbC=(d['AmbC']['Rd  '], d['AmbC']['Grn '], d['AmbC']['Bl  ']), BmpA=d['BmpA'])
