#!/usr/bin/env python3
"""Rewrite package identity in an Android binary XML manifest, preserving API-37 attrs."""
import struct
import sys
from pathlib import Path

src, dst, old, new = sys.argv[1:5]
data = bytearray(Path(src).read_bytes())
xml_type, xml_header, xml_size = struct.unpack_from("<HHI", data, 0)
if xml_type != 0x0003 or xml_header != 8 or xml_size != len(data):
    raise SystemExit("Unexpected Android binary XML header")

pos = xml_header
pool_pos = None
while pos < len(data):
    typ, hdr, size = struct.unpack_from("<HHI", data, pos)
    if size < hdr or pos + size > len(data):
        raise SystemExit("Malformed XML chunk")
    if typ == 0x0001:
        pool_pos = pos
        break
    pos += size
if pool_pos is None:
    raise SystemExit("String pool not found")

typ, hdr, size = struct.unpack_from("<HHI", data, pool_pos)
count, style_count, flags, strings_start, styles_start = struct.unpack_from("<IIIII", data, pool_pos + 8)
if style_count:
    raise SystemExit("Styled string pool is unsupported; refusing unsafe rewrite")
utf8 = bool(flags & 0x100)
base = pool_pos + strings_start

def read_len8(buf, p):
    x = buf[p]
    p += 1
    if x & 0x80:
        x = ((x & 0x7f) << 8) | buf[p]
        p += 1
    return x, p

strings = []
for i in range(count):
    off = struct.unpack_from("<I", data, pool_pos + hdr + i * 4)[0]
    p = base + off
    if utf8:
        _, p = read_len8(data, p)
        n, p = read_len8(data, p)
        end = data.index(0, p)
        value = bytes(data[p:end]).decode("utf-8")
    else:
        n = struct.unpack_from("<H", data, p)[0]
        p += 2
        if n & 0x8000:
            n = ((n & 0x7fff) << 16) | struct.unpack_from("<H", data, p)[0]
            p += 2
        value = bytes(data[p:p + 2 * n]).decode("utf-16le")

    # These are explicit runtime action/component class names referenced by DEX.
    # Their class names/actions intentionally remain unchanged; their app package
    # association is supplied separately by PackageManager.
    if value.endswith((".IconAlt", ".IconOrig", ".BMOD_INSTALL")):
        strings.append(value)
    else:
        strings.append(value.replace(old, new))

def enc_len8(n):
    return bytes([n]) if n < 0x80 else bytes([(n >> 8) | 0x80, n & 0xff])

encoded = []
for value in strings:
    if utf8:
        raw = value.encode("utf-8")
        item = enc_len8(len(value.encode("utf-16le")) // 2) + enc_len8(len(raw)) + raw + b"\0"
    else:
        raw = value.encode("utf-16le")
        n = len(raw) // 2
        prefix = struct.pack("<H", n) if n < 0x8000 else struct.pack("<HH", 0x8000 | (n >> 16), n & 0xffff)
        item = prefix + raw + b"\0\0"
    encoded.append(item)

blob = b"".join(encoded)
while len(blob) % 4:
    blob += b"\0"
new_strings_start = hdr + count * 4
new_pool_size = new_strings_start + len(blob)
new_pool = bytearray(struct.pack("<HHI", typ, hdr, new_pool_size))
new_pool += struct.pack("<IIIII", count, style_count, flags, new_strings_start, 0)
offset = 0
for item in encoded:
    new_pool += struct.pack("<I", offset)
    offset += len(item)
new_pool += blob

result = data[:pool_pos] + new_pool + data[pool_pos + size:]
struct.pack_into("<I", result, 4, len(result))
if new not in strings or any(old in value and new not in value and not value.endswith((".IconAlt", ".IconOrig", ".BMOD_INSTALL")) for value in strings):
    raise SystemExit("Package identity rewrite sanity check failed")
Path(dst).write_bytes(result)
print(f"Rewrote manifest package identity {old} -> {new}; preserved DEX-linked aliases/actions.")
