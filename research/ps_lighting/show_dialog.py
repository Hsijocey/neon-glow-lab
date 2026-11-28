"""Open the Lighting Effects dialog with a given descriptor so its UI values can be read; cancel afterwards (Esc)."""
import os, sys
import win32com.client
from lefx import desc, light, flat
HERE = os.path.dirname(os.path.abspath(__file__))
mult, afpw = float(sys.argv[1]), float(sys.argv[2])
extra = dict(Glos=int(sys.argv[3]), Mtrl=int(sys.argv[4]), Exps=int(sys.argv[5]), AmbB=int(sys.argv[6])) if len(sys.argv) > 6 else {}
dp = os.path.join(HERE, 'tmp', 'show.desc'); open(dp, 'wb').write(desc([light(1, (256, 256, 150), tar=(256, 256, 0), mult=mult, afpw=afpw)], **extra))
g = flat(128).replace('\\', '/')
jsx = r'''
#target photoshop
function rd(p){ var f=File(p); f.encoding='BINARY'; f.open('r'); var s=f.read(); f.close(); return s; }
var doc = app.open(File('%s'));
var d = new ActionDescriptor(); d.fromStream(rd('%s'));
var r = 'ok'; try { executeAction(stringIDToTypeID('lightFilterLightingEffects'), d, DialogModes.ALL); } catch (e) { r = 'cancel ' + e; }
doc.close(SaveOptions.DONOTSAVECHANGES); r;
''' % (g, dp.replace('\\', '/'))
p = os.path.join(HERE, 'tmp', 'show.jsx'); open(p, 'w', encoding='utf-8').write(jsx)
print(win32com.client.Dispatch('Photoshop.Application').DoJavaScriptFile(p))
