#!/usr/bin/env python3
"""Fetch the runtime dependencies and apply the patches the port needs.

The submodules under `lib/` carry local patches: fixes the game requires
(without them it either fails to boot or renders the skybox black), the
stereoscopic 3D support and live matching of Rice-named texture packs. Upstream does not carry them (see README
"Dependencies"), so they live in `patches/` and are applied to the submodule
working trees here. A dependency may have several patches, applied in order.

    python tools/setup_deps.py            # fetch + patch
    python tools/setup_deps.py --check    # report state, change nothing

Idempotent: a patch that is already applied is left alone, and a patch that
neither applies nor reverse-applies is reported as a conflict rather than
forced. Run this after cloning, and again after any `git submodule update`
that moves a dependency off its pinned commit.
"""
import argparse
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PATCHES = os.path.join(ROOT, "patches")

# (submodule path, patch files in the order they apply).
DEPS = [
    ("lib/N64ModernRuntime", ["N64ModernRuntime.patch"]),
    ("lib/rt64", ["rt64.patch", "rt64_stereo.patch", "rt64_rice.patch"]),
    ("lib/rt64/src/contrib/plume", ["plume_stereo.patch"]),
    ("lib/N64Recomp", ["N64Recomp.patch"]),
    ("lib/RecompFrontend", ["RecompFrontend_stereo.patch"]),
]


def git(args, cwd=ROOT, check=True):
    p = subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True,
                       errors="ignore")
    if check and p.returncode != 0:
        raise RuntimeError("git %s failed in %s:\n%s%s"
                           % (" ".join(args), cwd, p.stdout, p.stderr))
    return p


def applies(dep_dir, patch, reverse=False):
    args = ["apply", "--check"] + (["--reverse"] if reverse else [])
    return git(args + [patch], cwd=dep_dir, check=False).returncode == 0


def applied_count(dep_dir, patches):
    """How many of the stacked patches are already in the working tree.

    A later patch can change lines an earlier one added, after which the
    earlier one no longer reverse-applies. So look for the last patch that does:
    everything before it must be in place too.
    """
    for i in range(len(patches) - 1, -1, -1):
        if applies(dep_dir, patches[i], reverse=True):
            return i + 1
    return 0


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--check", action="store_true",
                    help="report the state of each dependency and exit")
    opts = ap.parse_args()

    if not opts.check:
        print("Fetching submodules (this clones ~1 GB on a fresh checkout)...")
        try:
            git(["submodule", "update", "--init", "--recursive"])
        except RuntimeError as e:
            print(e, file=sys.stderr)
            return 1

    failed = False
    width = max(len(dep) for dep, _ in DEPS) + 2
    for dep, names in DEPS:
        dep_dir = os.path.join(ROOT, dep)
        label = dep.ljust(width)
        if not os.path.exists(os.path.join(dep_dir, ".git")):
            print("%sMISSING -- run without --check to fetch" % label)
            failed = True
            continue

        paths = [os.path.join(PATCHES, name) for name in names]
        done = applied_count(dep_dir, paths)

        if done == len(paths):
            print("%sok (%s already applied)" % (label, ", ".join(names)))
            continue

        for name, path in zip(names[done:], paths[done:]):
            if not applies(dep_dir, path):
                print("%sCONFLICT -- %s neither applies nor reverse-applies.\n"
                      "%sThe submodule is probably not at the commit the patch was "
                      "generated against; check `git submodule status`."
                      % (label, name, " " * width), file=sys.stderr)
                failed = True
                break

            if opts.check:
                print("%sPATCH NOT APPLIED (%s)" % (label, name))
                failed = True
                break

            git(["apply", path], cwd=dep_dir)
            print("%spatched with %s" % (label, name))

    if failed:
        print("\nDependencies are not in the required state.", file=sys.stderr)
        return 1
    print("\nAll dependencies ready. Build with:\n"
          "    cmake -S . -B build-cmake -G Ninja -DCMAKE_BUILD_TYPE=Release \\\n"
          "        -DCMAKE_C_COMPILER=clang-cl -DCMAKE_CXX_COMPILER=clang-cl\n"
          "    cmake --build build-cmake --target BanjoTooieRecompiled\n"
          "or on Windows, `cmake_configure.bat` then `build_bt.bat`.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
