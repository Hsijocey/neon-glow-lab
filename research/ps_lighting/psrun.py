"""Render Lighting Effects in the real Photoshop (2021, via COM + ExtendScript).
jobs = [(input_png, desc_bytes, output_png)]. Each job opens the input, applies the descriptor, saves PNG, closes without saving.
Never touches documents the user already has open."""
import os, subprocess, tempfile, json
import win32com.client

HERE = os.path.dirname(os.path.abspath(__file__))
JSX = r'''
#target photoshop
app.displayDialogs = DialogModes.NO;
function rd(p){ var f=File(p); f.encoding='BINARY'; f.open('r'); var s=f.read(); f.close(); return s; }
var jobs = %s;
var log = [];
for (var i = 0; i < jobs.length; i++) {
  var J = jobs[i], doc = null;
  try {
    doc = app.open(File(J[0]));
    if (doc.mode != DocumentMode.RGB) doc.changeMode(ChangeMode.RGB);
    if (doc.bitsPerChannel != BitsPerChannelType.EIGHT) doc.bitsPerChannel = BitsPerChannelType.EIGHT;
    var d = new ActionDescriptor(); d.fromStream(rd(J[1]));
    executeAction(stringIDToTypeID('lightFilterLightingEffects'), d, DialogModes.ALL);
    var o = new PNGSaveOptions(); o.compression = 1;
    doc.saveAs(File(J[2]), o, true, Extension.LOWERCASE);
    log.push('ok ' + J[2]);
  } catch (e) { log.push('ERR ' + J[2] + ' ' + e); }
  if (doc) doc.close(SaveOptions.DONOTSAVECHANGES);
}
log.join('\n');
'''


def _presser(stop):
    import ctypes, time
    u = ctypes.windll.user32
    pid = ctypes.c_ulong()
    import psutil
    ps = {p.pid for p in psutil.process_iter(['name']) if (p.info['name'] or '').lower() == 'photoshop.exe'}
    while not stop.is_set():
        time.sleep(1.2)
        h = u.GetForegroundWindow(); u.GetWindowThreadProcessId(h, ctypes.byref(pid))
        if pid.value in ps:
            u.keybd_event(0x0D, 0, 0, 0); u.keybd_event(0x0D, 0, 2, 0)


def run(jobs):
    tmp = os.path.join(HERE, 'tmp'); os.makedirs(tmp, exist_ok=True)
    js_jobs = []
    for k, (inp, desc, outp) in enumerate(jobs):
        dp = os.path.join(tmp, 'job%03d.desc' % k); open(dp, 'wb').write(desc)
        js_jobs.append([inp.replace('\\', '/'), dp.replace('\\', '/'), outp.replace('\\', '/')])
    src = JSX % json.dumps(js_jobs)
    jp = os.path.join(tmp, 'run.jsx'); open(jp, 'w', encoding='utf-8').write(src)
    import threading, pythoncom
    stop = threading.Event(); t = threading.Thread(target=_presser, args=(stop,), daemon=True); t.start()
    try:
        app = win32com.client.Dispatch('Photoshop.Application')
        return app.DoJavaScriptFile(jp)
    finally:
        stop.set()


if __name__ == '__main__':
    import numpy as np
    from PIL import Image
    gray = os.path.join(HERE, 'in_gray.png')
    Image.fromarray(np.full((512, 512, 3), 128, np.uint8)).save(gray)
    desc = open(os.path.join(HERE, 'default.desc'), 'rb').read()
    print(run([(gray, desc, os.path.join(HERE, 'out_default.png'))]))
