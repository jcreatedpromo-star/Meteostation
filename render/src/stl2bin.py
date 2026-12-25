# ASCII STL -> binary STL (в 4–5 раз меньше)
import struct, sys, re
for src in sys.argv[1:]:
    t = open(src).read()
    v = [tuple(map(float, m)) for m in re.findall(r'vertex\s+(\S+)\s+(\S+)\s+(\S+)', t)]
    n = [tuple(map(float, m)) for m in re.findall(r'facet normal\s+(\S+)\s+(\S+)\s+(\S+)', t)]
    assert len(v) == 3 * len(n)
    out = bytearray(b'meteo'.ljust(80, b' ')) + struct.pack('<I', len(n))
    for i, nn in enumerate(n):
        out += struct.pack('<12fH', *nn, *v[3 * i], *v[3 * i + 1], *v[3 * i + 2], 0)
    open(src.replace('.stl', '.bin.stl'), 'wb').write(out)
    print(src, len(n), 'tris', len(out), 'bytes')
