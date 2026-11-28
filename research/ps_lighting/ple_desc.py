"""Read / modify / write the Photoshop Lighting Effects descriptor (class lightFilterLightingEffects) stored in .ple presets.
The stream (version 16 + descriptor) is what ActionDescriptor.fromStream() takes in ExtendScript."""
import io, struct, glob, os
from psd_tools.psd.descriptor import Descriptor

PLE_DIR = r'C:\Program Files\Adobe\Adobe Photoshop 2021\Presets\Lighting Effects'


def stream_from_ple(path):
    b = open(path, 'rb').read()
    i = b.find(b'lightFilterLightingEffects')
    # layout: ... uint32 length, uint32 version(16), unicode name, classID(len+str) ...
    # walk back: classID length (4 bytes) precedes the name; unicode name = len(4) + 2*len bytes
    j = i - 4                                         # classID length field
    # find version 16 before the unicode name
    k = b.rfind(b'\x00\x00\x00\x10', 0, j)
    return b[k:]                                      # version + descriptor (+ trailing junk is ok for parsing)


def load(path):
    s = stream_from_ple(path)
    d = Descriptor.read(io.BytesIO(s[4:]))
    return d


def dump(d):
    out = io.BytesIO(); out.write(struct.pack('>I', 16)); d.write(out)
    return out.getvalue()


if __name__ == '__main__':
    d = load(os.path.join(PLE_DIR, 'Default.ple'))
    print(d.classID, list(d.keys()))
    s = dump(d)
    open(os.path.join(os.path.dirname(__file__), 'default.desc'), 'wb').write(s)
    print('bytes', len(s))
