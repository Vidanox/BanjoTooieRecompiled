#ifndef __TOOIE_STEREO_HPP__
#define __TOOIE_STEREO_HPP__

#include "librecomp/config.hpp"

namespace tooie::stereo {
    // Adds the stereoscopic 3D options to the graphics tab. Call between
    // create_graphics_tab() and recompui::config::finalize().
    void add_graphics_options(recomp::config::Config &config);

    // Sends the current settings to the renderer. Call once after finalize() so
    // the saved settings apply from the first frame.
    void push_config_to_renderer();

    // Extra widening for the game's frustum culling planes so that objects seen
    // by only one eye aren't culled. 1.0 when stereo is off. Safe to call from
    // any thread.
    float frustum_margin();
}

#endif
