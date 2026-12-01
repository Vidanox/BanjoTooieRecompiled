#!/usr/bin/env python3
"""Turns a zip of Rice-named PNGs into a Banjo-Tooie .rtz texture pack.

  python zip_to_rtz.py "pack.zip" "output.rtz" ["path\\to\\realesrgan-ncnn-vulkan.exe"]

The whole pack is converted; the game needs live texture pack matching (see old_htc_to_pack.py).
Give the Real-ESRGAN path to upscale 4x as well. Keep old_htc_to_pack.py, htc_to_rtz.py (and
upscale_pack.py, to upscale) beside this file. The zip is only read. Standard library only.
"""
import collections, os, re, struct, sys, zipfile, zlib

import htc_to_rtz
import old_htc_to_pack as tooie

# <rom>#crc#format#size[#palette]_<suffix>.png ; an _rgb image (colour) and its _a image
# (transparency, as grey) are combined into one.
NAME = re.compile(r"([^#]*#[0-9a-f]{8}#\d#\d(?:#[0-9a-f]{8})?)_(all|cibyrgba|allcibyrgba|rgb|a)\.png", re.I)


def read_png(data):
    """(width, height, RGBA bytearray) of a PNG, interlaced or not."""
    if data[:8] != b"\x89PNG\r\n\x1a\n":
        raise ValueError("not a PNG")
    at, idat, palette, trns = 8, b"", b"", b""
    while at + 8 <= len(data):
        size, tag = struct.unpack(">I4s", data[at:at + 8])
        body = data[at + 8:at + 8 + size]
        at += 12 + size
        if tag == b"IHDR":
            width, height, depth, kind, _, _, interlace = struct.unpack(">IIBBBBB", body)
        elif tag == b"PLTE":
            palette = body
        elif tag == b"tRNS":
            trns = body
        elif tag == b"IDAT":
            idat += body
        elif tag == b"IEND":
            break
    channels = {0: 1, 2: 3, 3: 1, 4: 2, 6: 4}[kind]
    step = max(1, channels * depth // 8)
    raw, out, start = zlib.decompress(idat), bytearray(width * height * 4), 0
    # Each pass: first column, first row, column step, row step. Interlaced (Adam7) has seven.
    passes = [(0, 0, 8, 8), (4, 0, 8, 8), (0, 4, 4, 8), (2, 0, 4, 4), (0, 2, 2, 4), (1, 0, 2, 2),
              (0, 1, 1, 2)] if interlace else [(0, 0, 1, 1)]
    for x0, y0, dx, dy in passes:
        columns, rows = len(range(x0, width, dx)), len(range(y0, height, dy))
        if not columns or not rows:
            continue
        stride = (columns * channels * depth + 7) // 8
        previous = bytearray(stride)
        for y in range(y0, height, dy):
            method, row = raw[start], bytearray(raw[start + 1:start + 1 + stride])
            start += stride + 1
            for i in range(stride):
                left = row[i - step] if i >= step else 0
                up = previous[i]
                corner = previous[i - step] if i >= step else 0
                if method == 1:
                    add = left
                elif method == 2:
                    add = up
                elif method == 3:
                    add = (left + up) // 2
                elif method == 4:
                    guess = left + up - corner
                    add = min((left, up, corner), key=lambda v: abs(guess - v))
                else:
                    add = 0
                row[i] = (row[i] + add) & 255
            previous = row
            if depth == 16:
                values = row[0::2]
            elif depth == 8:
                values = row
            else:
                mask = (1 << depth) - 1
                values = [(row[i * depth // 8] >> (8 - depth - i * depth % 8)) & mask for i in range(columns)]
            for n_x, x in enumerate(range(x0, width, dx)):
                v = values[n_x * channels:(n_x + 1) * channels]
                if kind == 3:
                    n = v[0]
                    pixel = palette[n * 3:n * 3 + 3] + bytes((trns[n] if n < len(trns) else 255,))
                else:
                    if depth < 8:
                        v = [v[0] * 255 // ((1 << depth) - 1)]
                    if kind in (0, 4):
                        pixel = bytes((v[0], v[0], v[0], v[1] if kind == 4 else 255))
                    else:
                        pixel = bytes((v[0], v[1], v[2], v[3] if kind == 6 else 255))
                at = (y * width + x) * 4
                out[at:at + 4] = pixel
    return width, height, out


def write_png(width, height, rgba):
    stride = width * 4
    raw = b"".join(b"\x00" + bytes(rgba[y * stride:(y + 1) * stride]) for y in range(height))

    def chunk(tag, body):
        return struct.pack(">I", len(body)) + tag + body + struct.pack(">I", zlib.crc32(tag + body))

    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(raw, 6)) + chunk(b"IEND", b""))


def combine(colour, alpha):
    """The _rgb image with its transparency taken from the _a image (opaque without one)."""
    width, height, pixels = read_png(colour)
    if alpha is None:
        pixels[3::4] = b"\xff" * (width * height)
    else:
        aw, ah, mask = read_png(alpha)
        if (aw, ah) != (width, height):
            raise ValueError("colour and transparency sizes differ")
        pixels[3::4] = mask[0::4]
    return write_png(width, height, pixels)


def convert_zip(source, out):
    skipped, textures, written = collections.Counter(), {}, 0
    with zipfile.ZipFile(source) as z:
        for info in z.infolist():
            name = info.filename.replace("\\", "/").split("/")[-1]
            if not name.lower().endswith(".png"):
                continue
            match = NAME.fullmatch(name)
            if not match:
                skipped["unrecognised name"] += 1
                continue
            key = match.group(1).split("#", 1)[1].lower()
            kind = match.group(2).lower()
            kind = kind if kind in ("rgb", "a") else "whole"
            textures.setdefault(key, {}).setdefault(kind, info)
        print(f"{len(textures)} textures in the zip.")

        for at, (key, parts) in enumerate(textures.items(), 1):
            if at % 500 == 0:
                print(f"  {at}/{len(textures)}...", flush=True)
            if "whole" in parts:
                data = z.read(parts["whole"])
            elif "rgb" in parts:
                alpha = z.read(parts["a"]) if "a" in parts else None
                try:
                    data = combine(z.read(parts["rgb"]), alpha)
                except (ValueError, KeyError, IndexError, zlib.error, struct.error) as error:
                    print(f"  couldn't combine {key}: {error}")
                    skipped["couldn't combine"] += 1
                    continue
            else:
                skipped["transparency without colour"] += 1
                continue
            with open(os.path.join(out, tooie.file_name(key)), "wb") as f:
                f.write(data)
            written += 1
    if skipped:
        print("Skipped:", dict(skipped))
    if not written:
        sys.exit("No textures could be converted. Are they Rice-named PNGs?")
    tooie.write_database(out)
    print(f"{written} textures converted.")


def main():
    if len(sys.argv) not in (3, 4):
        sys.exit(__doc__)
    source, rtz = (os.path.abspath(a) for a in sys.argv[1:3])
    exe = os.path.abspath(sys.argv[3]) if len(sys.argv) == 4 else None
    htc_to_rtz.check_arguments(source, rtz, exe)
    htc_to_rtz.build_rtz(rtz, exe, lambda folder: convert_zip(source, folder))


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        sys.exit("\nStopped. Run the same command again to resume.")
