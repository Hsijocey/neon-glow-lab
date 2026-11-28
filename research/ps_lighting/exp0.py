import numpy as np, os
from lefx import *
from ple_desc import stream_from_ple, load, dump
g = flat(128)
raw = stream_from_ple(os.path.join(PLE_DIR, 'Blue Omni.ple'))
n = int.from_bytes(raw[0:0], 'big') if False else None
rt = dump(load(os.path.join(PLE_DIR, 'Blue Omni.ple')))
print('raw len', len(raw), 'roundtrip len', len(rt), 'same prefix', raw[:len(rt)] == rt)
R = render([(g, raw[:len(rt)], 'blue_raw'), (g, rt, 'blue_rt')], 'raw')
for k, a in R.items(): print(k, a.reshape(-1, 3).mean(0).round(1), a.max(axis=(0, 1)))
