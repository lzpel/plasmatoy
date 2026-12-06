"""Put a transparent PNG (as written by the schematic renderer) on a white background.

    <kicad python> gen/flatten.py a.png [b.png ...]     (needs numpy; rewrites the files in place)
"""
import struct
import sys
import zlib

import numpy as np


def read(path):
    b = open(path, 'rb').read()
    pos, chunks = 8, []
    while pos < len(b):
        n, t = struct.unpack('>I4s', b[pos:pos + 8])
        chunks.append((t, b[pos + 8:pos + 8 + n]))
        pos += 12 + n
    w, h, depth, ctype = struct.unpack('>IIBB', chunks[0][1][:10])
    assert depth == 8 and ctype == 6, (depth, ctype)
    raw = np.frombuffer(zlib.decompress(b''.join(d for t, d in chunks if t == b'IDAT')), dtype=np.uint8)
    raw = raw.reshape(h, 1 + w * 4)
    out = np.zeros((h, w * 4), dtype=np.uint8)
    prev = np.zeros(w * 4, dtype=np.int32)
    for y in range(h):
        f, line = int(raw[y, 0]), raw[y, 1:].astype(np.int32)
        if f == 0:
            cur = line
        elif f == 2:
            cur = (line + prev) & 255
        else:
            cur = np.zeros(w * 4, dtype=np.int32)
            for i in range(w * 4):
                a = cur[i - 4] if i >= 4 else 0
                c = prev[i - 4] if i >= 4 else 0
                bb = prev[i]
                if f == 1:
                    p = a
                elif f == 3:
                    p = (a + bb) >> 1
                else:
                    pa, pb, pc = abs(bb - c), abs(a - c), abs(a + bb - 2 * c)
                    p = a if pa <= pb and pa <= pc else (bb if pb <= pc else c)
                cur[i] = (line[i] + p) & 255
        out[y] = cur
        prev = cur
    return out.reshape(h, w, 4)


def write(path, rgb):
    h, w, _ = rgb.shape
    raw = np.zeros((h, 1 + w * 3), dtype=np.uint8)
    raw[:, 1:] = rgb.reshape(h, w * 3)

    def chunk(t, d):
        return struct.pack('>I', len(d)) + t + d + struct.pack('>I', zlib.crc32(t + d) & 0xffffffff)

    with open(path, 'wb') as f:
        f.write(b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, 2, 0, 0, 0))
                + chunk(b'IDAT', zlib.compress(raw.tobytes(), 9)) + chunk(b'IEND', b''))


for p in sys.argv[1:]:
    im = read(p).astype(np.float32)
    a = im[:, :, 3:4] / 255.0
    write(p, (im[:, :, :3] * a + 255.0 * (1 - a)).round().astype(np.uint8))
    print('flattened', p)
