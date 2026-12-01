// Stereoscopic 3D settings for the graphics tab. The rendering itself lives in
// RT64 (patches/rt64_stereo.patch). The options, their ranges, defaults and
// descriptions follow oneup03/BanjoRecomp3D so settings carry over between the
// two ports.
#include "stereo.hpp"

#include <algorithm>
#include <atomic>
#include <cmath>
#include <variant>
#include <vector>

#include "recompui/config.h"
#include "recompui/renderer.h"

namespace {
    using StereoMode = RT64::UserConfiguration::StereoMode;

    namespace keys {
        const char *const mode = "stereo_mode";
        const char *const separation = "stereo_separation";
        const char *const convergence = "stereo_convergence";
        const char *const hud_depth = "stereo_hud_depth";
        const char *const auto_convergence = "stereo_auto_convergence";
        const char *const comfort_target = "stereo_comfort_target";
        const char *const ghost_contrast = "stereo_ghost_contrast";
        const char *const ghost_black_floor = "stereo_ghost_black_floor";
    }

    // Written by the config callbacks, read by the game thread's culling hook.
    std::atomic<float> current_frustum_margin{1.0f};

    // The temporary value follows a slider while it is dragged, before Apply.
    template <typename T>
    T option_value(recomp::config::Config &config, const char *key) {
        return std::get<T>(config.get_temp_option_value(key));
    }

    uint32_t whole_number(recomp::config::Config &config, const char *key) {
        return static_cast<uint32_t>(std::max(std::lround(option_value<double>(config, key)), 0L));
    }
}

void tooie::stereo::push_config_to_renderer() {
    recomp::config::Config &config = recompui::config::get_graphics_config();
    const StereoMode mode = static_cast<StereoMode>(option_value<uint32_t>(config, keys::mode));
    const uint32_t separation = std::min(whole_number(config, keys::separation), 50U);
    // Convergence steps in tenths, so it is sent in tenths.
    const uint32_t convergence = static_cast<uint32_t>(std::max(
        std::lround(option_value<double>(config, keys::convergence) * 10.0), 1L));
    // The comfort target is signed and travels biased by +50.
    const long comfort = std::lround(option_value<double>(config, keys::comfort_target));
    const uint32_t comfort_biased = static_cast<uint32_t>(std::clamp(comfort, -50L, 60L) + 50L);

    // Each separation point shifts each eye's projection by 0.002 of the half
    // width of the view. The margin is double that to leave some slack for the
    // lateral camera offset, which matters for nearby objects.
    current_frustum_margin.store(mode == StereoMode::Off ? 1.0f : 1.0f + 2.0f * 0.002f * float(separation));

    recompui::renderer::set_stereo_config(mode, separation, convergence,
        whole_number(config, keys::hud_depth),
        option_value<bool>(config, keys::auto_convergence),
        comfort_biased,
        whole_number(config, keys::ghost_contrast),
        whole_number(config, keys::ghost_black_floor));
}

float tooie::stereo::frustum_margin() {
    return current_frustum_margin.load();
}

void tooie::stereo::add_graphics_options(recomp::config::Config &config) {
    static const std::vector<recomp::config::ConfigOptionEnumOption> mode_options = {
        {StereoMode::Off, "Off", "Off"},
        {StereoMode::SideBySide, "SideBySide", "SbS"},
        {StereoMode::TopAndBottom, "TopAndBottom", "TaB"},
        {StereoMode::RowInterlaced, "RowInterlaced", "RowInt"},
        {StereoMode::ColumnInterlaced, "ColumnInterlaced", "ColInt"},
        {StereoMode::Checkerboard, "Checkerboard", "Checker"},
        {StereoMode::Anaglyph, "Anaglyph", "Anaglyph"},
    };
    config.add_enum_option(
        keys::mode,
        "Stereoscopic 3D",
        "Renders the world from two viewpoints and packs them into a single frame for stereo-capable displays."
        "<br /><br /><recomp-color primary>SbS</recomp-color> and <recomp-color primary>TaB</recomp-color> are for 3D TVs, VR injectors and AR glasses. "
        "<recomp-color primary>RowInt</recomp-color>, <recomp-color primary>ColInt</recomp-color> and <recomp-color primary>Checker</recomp-color> alternate the eyes per row, column or pixel cell for passive 3D displays, and work best at the display's native resolution. "
        "<recomp-color primary>Anaglyph</recomp-color> is for red/cyan glasses."
        "<br /><br />Stereo rendering roughly doubles GPU cost. MSAA is turned off while stereo is on.",
        mode_options,
        StereoMode::Off
    );
    config.add_number_option(
        keys::separation,
        "Stereo Separation",
        "Controls depth strength: how far apart the two eyes see the horizon, as a fraction of the screen width. Each point is 0.2% of the screen, so the default <recomp-color primary>10</recomp-color> is a comfortable 2% and the maximum <recomp-color primary>50</recomp-color> is 10% — roughly the most an average pair of eyes can still fuse on a 27-inch monitor, and too much on anything larger. Higher values give a stronger effect at the cost of eye strain.",
        0, 50, 1, 0, false, 10
    );
    config.add_number_option(
        keys::convergence,
        "Stereo Convergence",
        "Sets the distance to the zero-parallax plane (where geometry sits exactly on the screen). Lower values bring the plane toward the camera so more of the scene pops out of the display; higher values push it away so more of the scene sits behind the display. It no longer changes the overall depth strength — that is <recomp-color primary>Stereo Separation</recomp-color> alone. Steps in tenths below <recomp-color primary>1</recomp-color>, where the plane is close enough to the camera to put essentially the whole scene behind the display.",
        0.1, 50, 0.1, 1, false, 20
    );
    config.add_number_option(
        keys::hud_depth,
        "HUD Depth",
        "Where the HUD, dialog, and text sit in stereo space. <recomp-color primary>50</recomp-color> places them flat on the screen plane. Lower values push the HUD behind the screen, higher values pop it out toward the viewer.",
        0, 100, 1, 0, false, 35
    );
    config.add_bool_option(
        keys::auto_convergence,
        "Auto Convergence",
        "Measures the nearest thing on screen every frame and pulls the screen plane in when it would pop out further than <recomp-color primary>Comfort Target</recomp-color> allows. Stereo Convergence stays the farthest it goes.",
        true,
        false
    );
    config.add_number_option(
        keys::comfort_target,
        "Comfort Target",
        "How far the nearest thing on screen may pop out before <recomp-color primary>Auto Convergence</recomp-color> pulls the screen plane in, in tenths of a percent of screen width. <recomp-color primary>0</recomp-color> puts the screen plane right on the nearest object; <recomp-color primary>negative</recomp-color> values push it in front of that, so the whole scene sits behind the screen with no pop-out at all; positive values allow more pop-out.",
        -20, 30, 1, 0, false, 0
    );
    config.add_number_option(
        keys::ghost_contrast,
        "Ghost Reduction: Contrast",
        "Reduces <recomp-color primary>ghosting</recomp-color> (a faint copy of the other eye bleeding through) by squeezing the image's contrast before it reaches the display. How visible a display's crosstalk is depends on the brightness difference between the two eyes, so compressing the range shrinks the leak directly. Costs contrast across the whole image. <recomp-color primary>100</recomp-color> is off; try <recomp-color primary>90</recomp-color> first and go lower only if edges still ghost.",
        50, 100, 1, 0, false, 100
    );
    config.add_number_option(
        keys::ghost_black_floor,
        "Ghost Reduction: Black Floor",
        "Raises the black level, leaving white alone. Displays that cancel crosstalk themselves (some autostereoscopic panels) subtract part of the opposite eye, which drives dark pixels below zero where they clip — and the clipped part is what you still see as a ghost. Lifting the floor gives that subtraction room to work. Costs black level rather than contrast, and only helps on displays that actually cancel. <recomp-color primary>0</recomp-color> is off; try <recomp-color primary>2</recomp-color>–<recomp-color primary>5</recomp-color>, blacks go grey fast above that.",
        0, 20, 1, 0, false, 0
    );
    static const char *const mode_dependents[] = {
        keys::separation, keys::convergence, keys::hud_depth, keys::auto_convergence,
        keys::comfort_target, keys::ghost_contrast, keys::ghost_black_floor
    };
    for (const char *dependent : mode_dependents) {
        config.add_option_hidden_dependency(dependent, keys::mode, StereoMode::Off);
    }

    // The comfort target only does something with auto convergence on. This is a
    // disable dependency because a second hidden dependency on the same option
    // would override the first one.
    std::vector<recomp::config::ConfigValueVariant> auto_convergence_off = { false };
    config.add_option_disable_dependency(keys::comfort_target, keys::auto_convergence, auto_convergence_off);

    const auto on_change = [](recomp::config::ConfigValueVariant, recomp::config::ConfigValueVariant, recomp::config::OptionChangeContext) {
        push_config_to_renderer();
    };
    static const char *const all_options[] = {
        keys::mode, keys::separation, keys::convergence, keys::hud_depth, keys::auto_convergence,
        keys::comfort_target, keys::ghost_contrast, keys::ghost_black_floor
    };
    for (const char *key : all_options) {
        config.add_option_change_callback(key, on_change);
    }
}
