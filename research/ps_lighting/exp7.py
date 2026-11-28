"""Render all 17 built-in presets on a real, non-square photo (texture channel forced to none / red)."""
import glob, os, copy
from ple_desc import load, dump, PLE_DIR
from lefx import render, HERE
img = os.path.join(HERE, '..', 'user_color.png')
jobs = []
for f in sorted(glob.glob(os.path.join(PLE_DIR, '*.ple'))):
    d = load(f)
    nm = d[b'BmpC']._items[0]; nm.value = '无\x00'
    jobs.append((os.path.abspath(img), dump(d), 'preset_' + os.path.basename(f)[:-4].replace(' ', '_').replace("'", '')))
render(jobs, 'presets')
