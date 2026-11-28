#include <Arduino.h>
#include <ArduinoJson.h>

#include "conformity.h"
#include "board_config.h"
#include "pins.h"
#include "components/leds.h"

constexpr uint8_t CONFORMITY_CONFIRM_MEASURES = 2;
constexpr unsigned long CONFORMITY_BLINK_HALF_PERIOD_MS = 500;
constexpr const char *PARAM_NAMES[CONFIG_PARAM_COUNT] = {"temperature", "humidity", "pressure", "gas"};
constexpr int8_t PARAM_LEDS[CONFIG_PARAM_COUNT] = {LEDS_RED_BIT, LEDS_BLUE_BIT, -1, LEDS_YELLOW_BIT};

enum State : uint8_t { STATE_NONE, STATE_OK, STATE_OUT, STATE_CRITICAL };
constexpr const char *STATE_NAMES[] = {"", "ok", "out", "critical"};

struct ParamState {
    State confirmed;
    State pending;
    uint8_t count;
};

static ParamState s_states[CONFIG_PARAM_COUNT];
static bool s_led_on[CONFIG_PARAM_COUNT];

static State conformity_raw_state(const float field[], float value) {
    if (isnan(field[CONFIG_SETPOINT])) {
        return STATE_NONE;
    }
    if (value <= field[CONFIG_CRITICAL_LOW] || value >= field[CONFIG_CRITICAL_HIGH]) {
        return STATE_CRITICAL;
    }
    if (fabsf(value - field[CONFIG_SETPOINT]) > field[CONFIG_TOLERANCE]) {
        return STATE_OUT;
    }
    return STATE_OK;
}

void conformity_update(const float values[]) {
    const BoardConfig *config = board_config_get();
    for (int i = 0; i < CONFIG_PARAM_COUNT; i++) {
        ParamState &state = s_states[i];
        State raw = config == nullptr ? STATE_NONE : conformity_raw_state(config->params[i], values[i]);
        if (raw == STATE_NONE || state.confirmed == STATE_NONE) {
            state.confirmed = raw == STATE_NONE ? STATE_NONE : STATE_OK;
            state.count = 0;
        }
        if (raw == state.confirmed) {
            state.count = 0;
            continue;
        }
        if (raw != state.pending) {
            state.pending = raw;
            state.count = 0;
        }
        if (++state.count >= CONFORMITY_CONFIRM_MEASURES) {
            state.confirmed = raw;
            state.count = 0;
        }
    }
}

void conformity_add_states(JsonDocument &doc) {
    for (int i = 0; i < CONFIG_PARAM_COUNT; i++) {
        if (s_states[i].confirmed != STATE_NONE) {
            doc["states"][PARAM_NAMES[i]] = STATE_NAMES[s_states[i].confirmed];
        }
    }
}

void conformity_leds_loop() {
    bool blink_on = (millis() / CONFORMITY_BLINK_HALF_PERIOD_MS) % 2 == 0;
    for (int i = 0; i < CONFIG_PARAM_COUNT; i++) {
        State state = s_states[i].confirmed;
        bool on = state == STATE_OUT || (state == STATE_CRITICAL && blink_on);
        if (PARAM_LEDS[i] >= 0 && on != s_led_on[i]) {
            leds_set(PARAM_LEDS[i], on);
            s_led_on[i] = on;
        }
    }
}
