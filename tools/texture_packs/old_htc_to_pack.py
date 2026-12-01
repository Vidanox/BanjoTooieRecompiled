#!/usr/bin/env python3
"""Turns a GLideN64/GlideHQ .htc cache (old or current format) into a Banjo-Tooie texture pack folder.

  python old_htc_to_pack.py "pack.htc" "output folder"

The game must have live texture pack matching (patches/rt64_rice.patch): it works out each
texture's GLideN64 (Rice) name as it loads, so nothing has to be dumped. Old caches don't record
the N64 format and size, so their textures are named with "x" for both, which matches any.

htc_to_rtz.py, zip_to_rtz.py and upscale_pack.py go beside this file: the first two use it.
Standard library only.
"""
import gzip, json, os, struct, sys, zlib

ROM_NAME = "BANJO TOOIE"
HASH_VERSION = 5
HEADER = struct.Struct("<QiiIHHBi")  # checksum, w, h, gl format, texture format, pixel type, hires, bytes
CURRENT_VERSION, GZ_FLAG, UNSIGNED_BYTE, BGRA = 0x08000000, 0x80000000, 0x1401, 0x80E1


# --- Writing the pack --------------------------------------------------------

def png(width, height, rgba):
    stride = width * 4
    raw = b"".join(b"\x00" + rgba[y * stride:(y + 1) * stride] for y in range(height))

    def chunk(tag, body):
        return struct.pack(">I", len(body)) + tag + body + struct.pack(">I", zlib.crc32(tag + body))

    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(raw, 6)) + chunk(b"IEND", b""))


def file_name(key):
    """The pack's file name for a Rice key (crc#format#size[#palette])."""
    return f"{ROM_NAME}#{'#'.join(p if p == 'x' else p.upper() for p in key.split('#'))}_all.png"


def write_database(out):
    """rt64.json and mod.json: textures are found by their file names, so none are listed."""
    with open(os.path.join(out, "rt64.json"), "w", encoding="utf-8") as f:
        json.dump({"configuration": {"autoPath": "rice", "configurationVersion": 3, "hashVersion": HASH_VERSION},
                   "textures": [], "operationFilters": [], "shiftFilters": [], "extraFiles": []}, f, indent=4)
    pack_id = "".join(c if c.isalnum() else "_" for c in os.path.basename(out))
    with open(os.path.join(out, "mod.json"), "w", encoding="utf-8") as f:
        json.dump({"game_id": "bt", "id": pack_id, "version": "1.0.0",
                   "display_name": os.path.basename(out), "authors": ["Unknown"],
                   "minimum_recomp_version": "0.1.0"}, f, indent=4)


# --- Reading a .htc ----------------------------------------------------------

def is_current_format(source):
    with gzip.open(source, "rb") as f:
        return f.read(4) == struct.pack("<i", CURRENT_VERSION)


def convert_htc(source, out):
    """Old or current .htc to a pack folder."""
    current = is_current_format(source)
    # The current format's header is the old one plus the N64 format and size.
    header = struct.Struct("<QIIIHHBHI") if current else HEADER
    total, written, skipped = 0, set(), 0
    with gzip.open(source, "rb") as f:
        if len(f.read(8 if current else 4)) < 4:
            sys.exit("The file is empty.")
        while True:
            try:
                head = f.read(header.size)
                if len(head) < header.size:
                    break
                fields = header.unpack(head)
                checksum, width, height, gl_format, tex_format, pixel_type = fields[:6]
                size = fields[-1]
                if not (0 < width <= 8192 and 0 < height <= 8192 and 0 < size <= 8192 * 8192 * 4):
                    sys.exit(f"Unrecognised layout after {total} textures "
                             f"(width {width}, height {height}, bytes {size}). Stopping.")
                data = f.read(size)
            except EOFError:
                print("The file ends early; keeping what was read.")
                break
            if len(data) != size:
                print("The file ends early; keeping what was read.")
                break
            total += 1
            if total % 500 == 0:
                print(f"  read {total} textures...", flush=True)
            if gl_format & GZ_FLAG:
                data = zlib.decompress(data)
            if pixel_type != UNSIGNED_BYTE or len(data) != width * height * 4:
                skipped += 1
                continue
            if not current and tex_format == BGRA:  # swap red and blue
                data = bytearray(data)
                data[0::4], data[2::4] = data[2::4], data[0::4]
                data = bytes(data)
            crc, palette = checksum & 0xFFFFFFFF, checksum >> 32
            n64 = "#%d#%d" % (fields[7] & 0xFF, fields[7] >> 8) if current else "#x#x"
            key = "%08x" % crc + n64 + ("#%08x" % palette if palette else "")
            with open(os.path.join(out, file_name(key)), "wb") as p:
                p.write(png(width, height, data))
            written.add(key)
    print(f"{total} textures in the {'current' if current else 'old'}-format cache.")
    if skipped:
        print(f"{skipped} textures are in a format this can't read (not RGBA8) and were left out.")
    if not written:
        sys.exit("No textures could be converted.")
    write_database(out)
    print(f"{len(written)} textures converted.")


def main():
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    source, out = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
    if not os.path.isfile(source):
        sys.exit(f"Not found: {source}")
    if os.path.isdir(out) and os.listdir(out):
        sys.exit(f"{out} isn't empty: choose a new folder.")
    os.makedirs(out, exist_ok=True)
    convert_htc(source, out)
    print(f"Pack written to {out}")


if __name__ == "__main__":
    main()
