#!/usr/bin/env python3
"""Build a sterilised CyDrums 1.1.84 image for a Lofi-12 XT.
Recipe: github.com/seawaffle/smpltrek-re/issues/1
Usage: python3 cydrums_to_xt.py CyDrums_v1.1.84.zip   (or CyDrums.bin)
Writes "Lofi-12 XT.bin" only if input and output hashes both match."""
import hashlib, struct, sys, zipfile, zlib
from pathlib import Path

SRC = "e297d23e98b336d40d3e7445a3c98cf4434e9122824793833970cbba0b6e2155"
OUT = "69a3eec958b85696537d6dd7d454e51d0b8ad6118e5457878d99d44e9d5851f4"

def crc(d, off, size, seed):  # image CRC with its own +8..+11 zeroed
    c = zlib.crc32(d[off:off+8], seed)
    c = zlib.crc32(bytes(4), c)
    return zlib.crc32(d[off+12:off+size], c)

def load(p):
    if p.suffix.lower() != ".zip":
        return p.read_bytes()
    with zipfile.ZipFile(p) as z:
        for n in z.namelist():
            if n.lower().endswith(".bin") and not n.startswith("__MACOSX/"):
                b = z.read(n)
                if b[:4] == b"cmtd":
                    return b
    sys.exit("No firmware .bin found in zip")

if len(sys.argv) != 2:
    sys.exit(__doc__)
d = bytearray(load(Path(sys.argv[1])))
if hashlib.sha256(d).hexdigest() != SRC:
    sys.exit("Not the official CyDrums 1.1.84 file; nothing written")
assert d[0xACBF8:0xACBFC] == bytes.fromhex("f7367795")
d[0xACBF8:0xACBFC] = bytes.fromhex("2606efa1")      # disable settings writer
struct.pack_into("<I", d, 0x10, 12)                 # family: Lofi-12 XT
off, size = struct.unpack_from("<2I", d, 24 + 16)   # system image
assert d[off:off+4] == b"mmtd"
struct.pack_into("<I", d, off+8, crc(d, off, size, 0x2929E2B7))
struct.pack_into("<I", d, 8, crc(d, 0, len(d), 0x8061B03E))
h = hashlib.sha256(d).hexdigest()
if h != OUT:
    sys.exit("Output hash mismatch (%s); nothing written" % h)
with open("Lofi-12 XT.bin", "xb") as f:             # never overwrites
    f.write(d)
print("Wrote 'Lofi-12 XT.bin', SHA-256", h)
