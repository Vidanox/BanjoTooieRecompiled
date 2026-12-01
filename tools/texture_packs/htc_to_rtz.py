#!/usr/bin/env python3
"""Turns a .htc texture cache (old or current format) into a Banjo-Tooie .rtz texture pack.

  python htc_to_rtz.py "pack.htc" "output.rtz" ["path\\to\\realesrgan-ncnn-vulkan.exe"]

The whole pack is converted; the game needs live texture pack matching (see old_htc_to_pack.py).
Give the Real-ESRGAN path to upscale 4x as well. Keep old_htc_to_pack.py (and upscale_pack.py,
to upscale) beside this file. The .htc is only read.
"""
import os, shutil, subprocess, sys, zipfile

import old_htc_to_pack as tooie

HERE = os.path.dirname(os.path.abspath(__file__))


def check_arguments(source, rtz, exe):
    """Fails early, before any long work."""
    if not rtz.lower().endswith(".rtz"):
        sys.exit("The output name must end in .rtz")
    if os.path.exists(rtz):
        sys.exit(f"{rtz} already exists: delete it or choose another name.")
    needed = [source] + ([os.path.join(HERE, "upscale_pack.py"), exe] if exe else [])
    for path in needed:
        if not os.path.isfile(path):
            sys.exit(f"Not found: {path}")


def build_rtz(rtz, exe, convert):
    """convert(folder) fills a pack folder, which is upscaled if wanted and zipped."""
    stem = os.path.splitext(os.path.basename(rtz))[0]
    build = os.path.join(HERE, "rtz_build", stem)
    base = os.path.join(build, "original")
    shutil.rmtree(build, ignore_errors=True)
    os.makedirs(base)
    convert(base)

    pack = base
    if exe:
        pack = os.path.join(build, stem + "_x4")
        upscaler = os.path.join(HERE, "upscale_pack.py")
        if subprocess.run([sys.executable, upscaler, base, pack, exe]).returncode != 0:
            sys.exit("Upscaling didn't finish. Run the same command again to resume.")

    names = sorted(n for n in os.listdir(pack) if n.lower().endswith(".png") or n == "rt64.json")
    size = sum(os.path.getsize(os.path.join(pack, n)) for n in names)
    free = shutil.disk_usage(os.path.dirname(rtz)).free
    print(f"Writing the .rtz: about {size / 1e6:.0f} MB ({free / 1e9:.1f} GB free)...", flush=True)
    if size * 1.02 > free:
        sys.exit(f"Not enough free space. The converted folder is kept in {pack}")
    try:
        with zipfile.ZipFile(rtz, "x", zipfile.ZIP_STORED) as z:
            for name in names:
                z.write(os.path.join(pack, name), name)
    except BaseException:
        if os.path.exists(rtz):
            os.remove(rtz)  # don't leave half a pack
        raise
    shutil.rmtree(build, ignore_errors=True)
    if exe:  # the finished images were only kept in case this needed to run again
        shutil.rmtree(os.path.join(HERE, "upscale_work", "tooie"), ignore_errors=True)
    print(f"Created {rtz}")


def main():
    if len(sys.argv) not in (3, 4):
        sys.exit(__doc__)
    source, rtz = (os.path.abspath(a) for a in sys.argv[1:3])
    exe = os.path.abspath(sys.argv[3]) if len(sys.argv) == 4 else None
    check_arguments(source, rtz, exe)
    build_rtz(rtz, exe, lambda folder: tooie.convert_htc(source, folder))


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        sys.exit("\nStopped. Run the same command again.")
