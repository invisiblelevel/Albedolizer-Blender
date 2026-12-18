"""Tiny dependency-free PNG helper for CLI integration tests."""

import math
import struct
import zlib


def _chunk(kind, data):
    body = kind + data
    return struct.pack(">I", len(data)) + body + struct.pack(">I", zlib.crc32(body) & 0xFFFFFFFF)


def write_test_png(path, width=64, height=64):
    """Write a small, colorful, non-uniform RGB PNG."""
    rows = []
    for y in range(height):
        row = bytearray([0])  # PNG filter type: None
        fy = y / max(1, height - 1)
        for x in range(width):
            fx = x / max(1, width - 1)
            r = 0.5 + 0.28 * math.sin(fx * 11.0) * math.cos(fy * 7.0)
            g = 0.35 + 0.22 * math.sin((fx + fy) * 9.0)
            b = 0.22 + 0.18 * math.cos(fx * 8.0) * math.sin(fy * 6.0)
            row.extend((
                max(0, min(255, int(r * 255))),
                max(0, min(255, int(g * 255))),
                max(0, min(255, int(b * 255))),
            ))
        rows.append(bytes(row))

    png = b"\x89PNG\r\n\x1a\n"
    png += _chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0))
    png += _chunk(b"IDAT", zlib.compress(b"".join(rows), 9))
    png += _chunk(b"IEND", b"")
    with open(path, "wb") as handle:
        handle.write(png)
    return path


def read_png_bit_depth(path):
    with open(path, "rb") as handle:
        header = handle.read(26)
    if header[:8] != b"\x89PNG\r\n\x1a\n" or header[12:16] != b"IHDR":
        raise ValueError(f"Not a PNG file: {path}")
    return header[24]
