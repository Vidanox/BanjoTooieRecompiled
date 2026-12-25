#ifndef __TOOIE_RECOMP_H__
#define __TOOIE_RECOMP_H__

// Host-side bridge functions referenced from the recompiler config's
// `[[patches.hook]]` entries. Every generated `funcs_*.c` includes this header
// via the config's `recomp_include`, so these declarations must be valid C.

#include <stdint.h>

#include "recomp.h"
#include "tooie_camera_options.h"
#include "tooie_breegull_controls.h"

#ifdef __cplusplus
extern "C" {
#endif

// Boot-stage bridges. Tooie's boot loader places core1 and core2 directly into
// their final RDRAM ranges without a PI DMA the runtime can observe, so both
// sections are registered explicitly; the boot's own PI DMA is routed through
// the runtime's ROM image.
void tooie_boot_pi_raw_start_dma(uint8_t* rdram, recomp_context* ctx);
void tooie_boot_register_core1(uint8_t* rdram, recomp_context* ctx);
void tooie_boot_register_core2(uint8_t* rdram, recomp_context* ctx);

// Supplied for the boot-prefixed copies of libultra whose hardware-facing
// implementations cannot run on the host.
void tooie_rom_read_word(uint8_t* rdram, recomp_context* ctx);

// Supplies the per-overlay relocation XOR key that func_80082088 would
// otherwise read from the cartridge via PI MMIO.
void tooie_overlay_read_relocation_key(uint8_t* rdram, recomp_context* ctx);

// Keep N64ModernRuntime's loaded-function map in sync with Tooie's own overlay
// loader / unloader / heap-defragmentation paths.
void tooie_register_loaded_overlay(uint8_t* rdram, recomp_context* ctx);
void tooie_unregister_loaded_overlay(uint8_t* rdram, recomp_context* ctx);
void tooie_reregister_shifted_overlay(uint8_t* rdram, recomp_context* ctx);

// Keeps the Cheese Wedge at 30 fps (issue #31).
void tooie_hold_frame_divisor(uint8_t* rdram, recomp_context* ctx);

// Bounded diagnostic hook points in the overlay loader path. Currently inert.
void tooie_trace_overlay_loader(uint8_t* rdram, recomp_context* ctx,
                                uint32_t stage);

// TEMPORARY diagnostics (see AGENTS.md "Instrumentation to remove before
// shipping").
void tooie_probe(uint8_t* rdram, recomp_context* ctx, uint32_t id);
void tooie_probe_slot(uint8_t* rdram, recomp_context* ctx, uint32_t id);
void tooie_probe_ret(uint8_t* rdram, recomp_context* ctx, uint32_t id);
void tooie_probe_ptr(uint8_t* rdram, recomp_context* ctx, uint32_t id);
void tooie_probe_ea(uint8_t* rdram, recomp_context* ctx, uint32_t offset);
void tooie_probe_slot_table(uint8_t* rdram, recomp_context* ctx);
void tooie_probe_create(uint8_t* rdram, recomp_context* ctx);
void tooie_probe_actor_setup(uint8_t* rdram, recomp_context* ctx);
void tooie_probe_dispatch(uint8_t* rdram, recomp_context* ctx);
void tooie_probe_kseg1_entry(uint8_t* rdram, recomp_context* ctx);
void tooie_probe_record_free(uint8_t* rdram, recomp_context* ctx);
void tooie_probe_task_dispatch(uint8_t* rdram, recomp_context* ctx,
                               uint32_t id);
void tooie_probe_gate(uint8_t* rdram, recomp_context* ctx);

// Gives the cooperative scheduler a preemption point inside Tooie's
// level-transition cleanup sweep, which otherwise spins forever waiting for a
// sound-object release delivered as an external runtime message.
void tooie_yield_pending_sound(uint8_t* rdram, recomp_context* ctx);

// Gives the cooperative scheduler a preemption point inside the new-game
// intro's wall-clock wait (glintrosyncDll_entrypoint_1), which otherwise
// starves the audio thread for the whole wait (AGENTS.md 6.9).
void tooie_yield_intro_sync(uint8_t* rdram, recomp_context* ctx);

// Clears the runtime's RDP freeze bit when Tooie signals the frame barrier.
void tooie_clear_dp_freeze(uint8_t* rdram, recomp_context* ctx);

// Widens only the camera's horizontal visibility planes for RT64 Expand.
// Called at the end of func_800CAF34 before it restores s0 (the camera).
void tooie_expand_frustum(uint8_t* rdram, recomp_context* ctx);

// Expand-only complete bounds around the shared composite-pickup bowl draw.
void tooie_expand_pickup_scope(uint8_t* rdram, recomp_context* ctx, uint32_t stage);
void tooie_expand_pickup_radius(uint8_t* rdram, recomp_context* ctx);
void tooie_expand_jiggy_tile(uint8_t* rdram, recomp_context* ctx);

// RT64 interpolation metadata. The game emits none of its own, so every
// transform looks new to RT64 and it blends matrices that do not correspond,
// which distorts the player model above the game's own frame rate. These add
// transform-group identities around the player's root and bone matrices
// without touching a single game matrix; see src/recomp_api.cpp.
void tooie_rt64_begin_frame(uint8_t* rdram, recomp_context* ctx);
// Runs just before func_800E7EF4 closes and submits the frame's display list.
void tooie_frame_end(uint8_t* rdram, recomp_context* ctx);
// chintroticker's update, on entry (hold Start to skip a cutscene).
void tooie_cutscene_ticker(uint8_t* rdram, recomp_context* ctx);
// func_800DA3B8 (set a game flag), on entry: a0 = flag, a1 = value.
void tooie_flag_write(uint8_t* rdram, recomp_context* ctx);
void tooie_rt64_player_scope(uint8_t* rdram, recomp_context* ctx,
                             uint32_t stage);
void tooie_rt64_push_player_root(uint8_t* rdram, recomp_context* ctx);
void tooie_rt64_pop_player_root(uint8_t* rdram, recomp_context* ctx);
void tooie_rt64_push_player_bone(uint8_t* rdram, recomp_context* ctx);
void tooie_rt64_pop_player_bone(uint8_t* rdram, recomp_context* ctx);
void tooie_rt64_sky_scope(uint8_t* rdram, recomp_context* ctx, uint32_t stage);
void tooie_rt64_sky_layer(uint8_t* rdram, recomp_context* ctx);
void tooie_rt64_tag_projection(uint8_t* rdram, recomp_context* ctx,
                               uint32_t kind, uint32_t cursor_address);
void tooie_dump(uint8_t* rdram, uint32_t addr);

int32_t tooie_note_total_before_pickup(uint8_t* rdram, recomp_context* ctx);
void tooie_on_note_collected(uint8_t* rdram, recomp_context* ctx, int32_t previous_notes);
int32_t tooie_final_jamjars_move(uint8_t* rdram, recomp_context* ctx, uint32_t table, uint32_t index);
void tooie_on_jamjars_move_learned(uint8_t* rdram, recomp_context* ctx, int32_t final_move);

// Snapshot of the current game location (for debug coordinate display and repro capture).
typedef struct {
    uint32_t map;
    uint32_t frame;
    uint32_t has_player;
    float player_x;
    float player_y;
    float player_z;
    float player_yaw;
    uint32_t has_camera;
    float cam_x;
    float cam_y;
    float cam_z;
    float cam_yaw;
    float cam_pitch;
    float cam_fov;
} TooieReproSnapshot;

int tooie_get_latest_repro(TooieReproSnapshot* out);

// TEMPORARY: report every indirect dispatch with the host caller, so a
// `Failed to find function at <vram>` can be attributed to the generated
// function that made the call. Callers are symbolized against the linker map.
recomp_func_t* tooie_lookup_func(int32_t vram);

#ifdef __cplusplus
}
#endif

#undef LOOKUP_FUNC
#define LOOKUP_FUNC(val) tooie_lookup_func((int32_t)(val))

#endif
