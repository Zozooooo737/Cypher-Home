#include <Arduino.h>

#include "ui.h"
#include "screen.h"

static bool s_shown = false;

void ui_loop() {
    if (!s_shown) {
        screen_idle();
        s_shown = true;
    }
}
