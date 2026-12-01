#!/usr/bin/env python3
"""AI-upscales a Banjo-Tooie texture pack folder into a new one, using Real-ESRGAN.

  python upscale_pack.py "pack folder" "new folder" "path\\to\\realesrgan-ncnn-vulkan.exe"

Each distinct image is upscaled 4x once, then hard-linked under all its names.
Images whose longest side is already 1024 or more are kept as they are.
You can stop it with Ctrl+C and run the same command again to resume. Upscaled images are
kept in upscale_work for later runs; delete that folder to reclaim the space (htc_to_rtz.py and
zip_to_rtz.py do so once they've written the .rtz).
The original pack isn't changed. Standard library only.
"""
import hashlib, json, os, shutil, struct, subprocess, sys, tempfile, time

LIMIT = 1024
BATCH = 20


def link_or_copy(source, target):
    try:
        os.link(source, target)
    except OSError:
        shutil.copyfile(source, target)


def main():
    if len(sys.argv) != 4:
        sys.exit(__doc__)
    source, out, exe = (os.path.abspath(a) for a in sys.argv[1:])
    if not os.path.isfile(os.path.join(source, "rt64.json")):
        sys.exit(f"{source} isn't a texture pack folder (no rt64.json).")
    if not os.path.isfile(exe):
        sys.exit(f"Real-ESRGAN not found at {exe}")
    if os.path.isdir(out) and os.listdir(out):
        sys.exit(f"{out} isn't empty: choose a new folder.")

    print("Reading the pack...", flush=True)
    groups, large = {}, set()
    for name in sorted(os.listdir(source)):
        if not name.lower().endswith(".png"):
            continue
        with open(os.path.join(source, name), "rb") as f:
            data = f.read()
        key = hashlib.sha1(data).hexdigest()
        groups.setdefault(key, []).append(name)
        if max(struct.unpack(">II", data[16:24])) >= LIMIT:
            large.add(key)
    if not groups:
        sys.exit("No PNG textures directly in that folder.")
    print(f"{len(groups)} distinct textures, {len(large)} already large.")

    # Finished images are kept here, named by content, for resuming and later runs.
    work = os.path.join(os.path.dirname(os.path.abspath(__file__)), "upscale_work", "tooie")
    done = os.path.join(work, "done")
    os.makedirs(done, exist_ok=True)

    def finished(key):
        path = os.path.join(done, key + ".png")
        if not os.path.isfile(path):
            return False
        with open(path, "rb") as f:
            return b"IEND" in f.read()[-12:]  # not cut off halfway

    wanted = [k for k in groups if k not in large]
    todo = [k for k in wanted if not finished(k)]
    already = len(wanted) - len(todo)
    print(f"{already} already upscaled, {len(todo)} to go.", flush=True)
    started = time.time()
    for at in range(0, len(todo), BATCH):
        batch = todo[at:at + BATCH]
        with tempfile.TemporaryDirectory() as temp:
            for key in batch:
                shutil.copyfile(os.path.join(source, groups[key][0]), os.path.join(temp, key + ".png"))
            # Run from the program's folder so that it finds its models.
            result = subprocess.run([exe, "-i", temp, "-o", done, "-n", "realesrgan-x4plus", "-f", "png"],
                                    cwd=os.path.dirname(exe), capture_output=True, text=True, errors="replace")
        made = sum(finished(k) for k in batch)
        if result.returncode != 0 or (at == 0 and not made):
            print((result.stdout + result.stderr)[-3000:])
            sys.exit(f"Real-ESRGAN failed (code {result.returncode}).")
        count = at + len(batch)
        left = (time.time() - started) / count * (len(todo) - count) / 60
        print(f"  {already + count}/{len(wanted)}, about {left:.0f} minutes left", flush=True)

    missing = [k for k in wanted if not finished(k)]
    os.makedirs(out, exist_ok=True)
    for key, names in groups.items():
        image = os.path.join(done, key + ".png")
        if key in large or not finished(key):
            image = os.path.join(source, names[0])
        first = os.path.join(out, names[0])
        if image.startswith(done):  # a finished image: link it, so it isn't stored twice
            link_or_copy(image, first)
        else:  # an original: copy it, so the new pack shares nothing with the old one
            shutil.copyfile(image, first)
        for name in names[1:]:
            link_or_copy(first, os.path.join(out, name))
    if missing:
        print(f"{len(missing)} textures failed to upscale; their originals were kept.")

    shutil.copyfile(os.path.join(source, "rt64.json"), os.path.join(out, "rt64.json"))
    pack_id = "".join(c if c.isalnum() else "_" for c in os.path.basename(out))
    with open(os.path.join(out, "mod.json"), "w") as j:
        json.dump({"game_id": "bt", "id": pack_id, "version": "1.0.0",
                   "display_name": os.path.basename(out), "authors": ["Unknown"],
                   "minimum_recomp_version": "0.1.0"}, j, indent=4)
    print(f"Done: {out}")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        sys.exit("\nStopped. Run the same command again to resume.")
