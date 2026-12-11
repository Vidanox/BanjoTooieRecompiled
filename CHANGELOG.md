# Changelog

Every release is built and published by `.github/workflows/build.yml` from the
commit named in its notes. Entries below describe what changed for players; the
per-fix evidence (measured before/after, A/B switches) is in
[`docs/fixes/`](docs/fixes/) and `AGENTS.md`.

## Unreleased

Merged since `v1.0.1` (2026-10-25): #28, #27, #22.

### Texture packs

- **`.rtz` texture packs now appear in the mod list.** The runtime only opens a
  `mods/` file whose type has been registered, and `.rtz` was not, so packs such
  as BT Reloaded were silently skipped. Anything containing `rt64.json` is now
  recognised and `.rtz` is registered as a container, the same way BanjoRecomp
  does it. Fixes #25. (#28, @Buzbee)

### Controls (both off by default, new Controls settings)

- **Camera**: horizontal inversion and a manual-rotation speed multiplier
  (1×–4×), applied while the game is running. Modes the game controls itself —
  cutscenes, first person — are left alone. (#27, @chrisfort201)
- **Modern Breegull Blaster**: left stick moves and strafes, right stick looks,
  with configurable vertical sensitivity and inversion. The original layout
  remains available. (#27, @chrisfort201)

### High-refresh interpolation (144 Hz and above)

- Camera cuts, abrupt rolls and one-frame FOV snaps no longer smear across
  scene changes; smooth pans and post-fall follow movement still interpolate.
- The attract demo no longer plays ~1.5× too fast, and its enemies stop hitching.
- The intro no longer freezes for seconds at scene changes or drifts out of sync
  with the music.
- A map load no longer leaves a scene stuck at 20 fps.
- RSP completion is reported after RT64 has read the frame's display lists and
  vertex buffers, so a reused buffer can no longer be overwritten mid-read.
- Scenes are paired between frames by structure before raw matrix difference, so
  running past the Gloomy Caverns bars or looking around above Mayahem Temple no
  longer snaps the camera for a frame.
- Characters: the player's transform-id slots no longer leak over a long
  session (this is the "everything shears after a while" report), Grunty's body
  interpolates through blinks and mouth changes, and mouths, eyelids and
  swapped face parts stop cracking or stepping.
- **Expand**: rooms and cliffs no longer drop out for a few frames in Mumbo's
  hut or during the intro's lightning, the Mayahem sky hole above the sun is
  gone, and frustum-culled sky panels no longer blend into each other.

### Optional graphics (Graphics tab)

Improved Shadows, Soft Shadows, Blend Sky/Texture/Character Seams, Smooth
Animated Faces and Smooth 2D UI. Everything is an option; the defaults keep
closer to the original where the change is a preference rather than a fix.

### Quality of life (General tab)

Hold Start to skip a cutscene sequence, any button during the logos/title/demo
to go straight to the file select, a chime when a level reaches 100 notes, and
a Jamjars message once every move in a world has been learned. (#22)

### Developer tooling

Env-gated test harness (`BT_WARP`, `BT_POKE`, `BT_POS`, `BT_CAM`, `BT_AUTOPAD`),
`BT_RT64_UNCAP`, `BT_RT64_FRAMEDUMP`, an F8 debug-coordinates overlay and F9
repro-line capture (both developer-mode only), and a DPI-aware
`tools/capture.py`. Not part of normal play. (#22)

### Build and CI

- The Windows CI job is pinned to a runner image whose MSVC and Clang are
  compatible. `windows-latest` moved to MSVC 14.52 on 2026-11-19, which requires
  Clang 22 while the image ships 20.1.8, so every Windows build failed with
  STL1000 before compiling this project's own code
  (actions/runner-images#15367, #15368).
- The dependency patches now apply cleanly to their pinned submodules after a
  fresh checkout: `patches/N64ModernRuntime.patch` and `patches/rt64.patch`
  were rebased onto the merged tree, and still contain every earlier fix.

### Still open

#31 (Cheese Wedge runs fast / crashes), #30 and #26 (controller mapping),
#20 (extra languages), #14 and #7 (Terrydactyland framerate), #12 (Linux ROM
picker — fixed in `v1.0.1`, pending confirmation), #10 (Mac port), #9 (Mayahem
Temple CTD on Linux), #8 (Cheato flapping), #5 (Ordnance Storage CTD — fixed in
`v1.0.1` by #15, pending confirmation), #6 (vertex jitter after a long
session), #4 (jigsaw hover jitter), #3 (Jinjo Village framerate).

