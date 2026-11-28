"""Open Lighting Effects (with dialog) on a smart object so Photoshop stores the exact filter descriptor in the PSD.
Blocks until the user/agent clicks OK in Photoshop's Lighting Effects workspace."""
import os, sys
import win32com.client
HERE = os.path.dirname(os.path.abspath(__file__))
desc = os.path.join(HERE, sys.argv[1] if len(sys.argv) > 1 else 'default.desc').replace('\\', '/')
out = os.path.join(HERE, sys.argv[2] if len(sys.argv) > 2 else 'sf_capture.psd').replace('\\', '/')
jsx = r'''
#target photoshop
function rd(p){ var f=File(p); f.encoding='BINARY'; f.open('r'); var s=f.read(); f.close(); return s; }
var doc = app.documents.add(512, 512, 72, 'le_capture', NewDocumentMode.RGB, DocumentFill.WHITE);
var c = new SolidColor(); c.rgb.red = 128; c.rgb.green = 128; c.rgb.blue = 128;
doc.selection.selectAll(); doc.selection.fill(c); doc.selection.deselect();
doc.activeLayer.isBackgroundLayer = false;
executeAction(stringIDToTypeID('newPlacedLayer'), undefined, DialogModes.NO);
var d = new ActionDescriptor(); d.fromStream(rd('%s'));
var r = 'ok';
try { executeAction(stringIDToTypeID('lightFilterLightingEffects'), d, DialogModes.ALL); } catch (e) { r = 'ERR ' + e; }
var o = new PhotoshopSaveOptions(); doc.saveAs(File('%s'), o, true);
doc.close(SaveOptions.DONOTSAVECHANGES);
r;
''' % (desc, out)
p = os.path.join(HERE, 'tmp', 'capture.jsx'); os.makedirs(os.path.dirname(p), exist_ok=True)
open(p, 'w', encoding='utf-8').write(jsx)
print(win32com.client.Dispatch('Photoshop.Application').DoJavaScriptFile(p))
