"""Check the structure of a static PNG before embedding the original pixel data."""

import math
import struct
import zlib

from evidence import Invalid

DEPTHS = {0: (1, 2, 4, 8, 16), 2: (8, 16), 3: (1, 2, 4, 8), 4: (8, 16), 6: (8, 16)}
CHANNELS = {0: 1, 2: 3, 3: 1, 4: 2, 6: 4}
ADAM7 = ((0, 0, 8, 8), (4, 0, 8, 8), (0, 4, 4, 8), (2, 0, 4, 4),
         (0, 2, 2, 4), (1, 0, 2, 2), (0, 1, 1, 2))


def scanlines(header):
    w, h, depth, mode, compression, filtering, interlace = header
    if min(w, h) < 1 or max(w, h) > 25000 or math.prod((w, h)) > 80_000_000:
        raise Invalid("Invalid or excessive PNG dimensions")
    if depth not in DEPTHS.get(mode, ()) or compression or filtering or interlace not in (0, 1):
        raise Invalid("Unsupported PNG encoding")
    bits = CHANNELS[mode]*depth
    lengths = []
    for x, y, sx, sy in ADAM7 if interlace else ((0, 0, 1, 1),):
        nx, ny = len(range(x, w, sx)), len(range(y, h, sy))
        if nx and ny:
            lengths.extend([1+(nx*bits+7)//8]*ny)
    return lengths


def verify_pixels(compressed, lengths):
    """Stream inflate with a bounded buffer, checking filter positions and decoded length."""
    decoder = zlib.decompressobj()
    expected = sum(lengths)
    decoded = line = start = 0
    for part in compressed:
        while part:
            try:
                block = decoder.decompress(part, 128*1024)
            except zlib.error as exc:
                raise Invalid("Corrupt PNG image stream") from exc
            part = decoder.unconsumed_tail
            if decoder.unused_data or decoded+len(block) > expected:
                raise Invalid("Unexpected PNG image data")
            while start < decoded+len(block):
                if block[start-decoded] > 4:
                    raise Invalid("Invalid PNG row filter")
                start += lengths[line]
                line += 1
            decoded += len(block)
    if not decoder.eof or decoded != expected or line != len(lengths):
        raise Invalid("Truncated PNG image stream")


def picture_png(path):
    """Validate image structure and omit non-rendering text, EXIF and time fields."""
    if path.suffix.lower() != ".png" or path.stat().st_size > 24*1024**2:
        raise Invalid("Supply a static PNG of at most 24 MiB for each picture")
    src = path.read_bytes()
    if src[:8] != b"\x89PNG\r\n\x1a\n":
        raise Invalid("Unexpected image signature. Export a PNG.")
    pos, out, header = 8, bytearray(src[:8]), None
    compressed, seen_palette, end_data = [], False, False
    while pos+12 <= len(src):
        count, tag = struct.unpack(">I4s", src[pos:pos+8])
        end = pos+12+count
        if end > len(src) or zlib.crc32(src[pos+4:end-4]) != int.from_bytes(src[end-4:end], "big"):
            raise Invalid("Broken PNG chunk or checksum")
        if not tag.isalpha() or (not header and tag != b"IHDR"):
            raise Invalid("Invalid PNG chunk sequence")
        chunk = memoryview(src)[pos+8:end-4]
        if compressed and tag != b"IDAT":
            end_data = True
        if tag == b"IHDR":
            if pos != 8 or count != 13:
                raise Invalid("Invalid PNG header")
            header = struct.unpack(">IIBBBBB", chunk)
            lengths = scanlines(header)
        elif tag == b"PLTE":
            if seen_palette or compressed or not 3 <= count <= 768 or count % 3:
                raise Invalid("Invalid PNG palette")
            seen_palette = True
        elif tag == b"IDAT":
            if end_data or header[3] == 3 and not seen_palette:
                raise Invalid("Invalid PNG pixel or palette order")
            compressed.append(chunk)
        elif tag == b"IEND":
            if count or end != len(src) or not compressed:
                raise Invalid("Unexpected PNG trailer or missing image")
            verify_pixels(compressed, lengths)
            out.extend(src[pos:end])
            return bytes(out), header[:2]
        elif tag in (b"acTL", b"fcTL", b"fdAT"):
            raise Invalid("Export a static PNG frame first")
        elif tag[0] < 97:
            raise Invalid("Unrecognized critical PNG chunk")
        if tag not in {b"tEXt", b"iTXt", b"zTXt", b"eXIf", b"tIME"}:
            out.extend(src[pos:end])
        pos = end
    raise Invalid("PNG is incomplete")
