#include <Arduino.h>

#include "ui.h"
#include "config.h"
#include "screen.h"
#include "measure.h"
#include "conformity.h"
#include "surveillance.h"
#include "board_config.h"
#include "components/mq2.h"
#include "components/mqtt.h"
#include "components/wifi.h"

constexpr unsigned long UI_STATUS_READ_MS = 1000;

static bool s_shown = false;
static unsigned long s_status_ms = 0;
static bool s_online = false;
static int16_t s_minute = -1;

static void ui_read_status() {
    if (millis() - s_status_ms < UI_STATUS_READ_MS) {
        return;
    }
    s_status_ms = millis();
    s_online = mqtt_connected();
    time_t now;
    s_minute = wifi_utc(now) ? (now + UI_UTC_OFFSET_S) / 60 % 1440 : -1;
}

void ui_loop() {
    ui_read_status();
    if (!s_shown) {
        screen_idle();
        s_shown = true;
    }
    screen_header(s_online, surveillance_enabled(), s_minute);

    const float *values = measure_values();
    for (uint8_t i = 0; i < CONFIG_PARAM_COUNT; i++) {
        char text[8] = "--";
        if (values != nullptr) {
            snprintf(text, sizeof(text), i == CONFIG_TEMPERATURE ? "%.1f" : "%.0f", values[i]);
        }
        screen_tile(i, text, conformity_state(i));
    }

    char footer[28] = "Fum\x82" "e : normal";
    if (!mq2_ready()) {
        snprintf(footer, sizeof(footer), "Fum\x82" "e : pr\x82" "chauffage %lu min",
                 (MQ2_PREHEAT_S * 1000UL - millis() + 59999) / 60000);
    }
    screen_footer(footer);
}
