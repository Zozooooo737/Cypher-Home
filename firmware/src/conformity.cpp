#include <Arduino.h>
#include <ArduinoJson.h>

#include "conformity.h"
#include "board_config.h"
#include "pins.h"
#include "components/leds.h"
#include "components/mqtt.h"

constexpr char EVENTS_TOPIC[] = "cypherhome/events";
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

static const char *conformity_event_type(State from, State to) {
    if (to == STATE_CRITICAL) {
        return "critical";
    }
    if (to == STATE_OK) {
        return "back_in_tolerance";
    }
    return from == STATE_OK ? "out_of_tolerance" : nullptr;
}

static void conformity_publish_event(int param, State from, State to, float value, float setpoint, const char *utc) {
    const char *type = conformity_event_type(from, to);
    if (type == nullptr || utc == nullptr) {
        return;
    }
    JsonDocument doc;
    doc["at"] = utc;
    doc["type"] = type;
    doc["param"] = PARAM_NAMES[param];
    doc["value"] = serialized(String(value, 2));
    if (to != STATE_OK) {
        doc["details"] = value > setpoint ? "high" : "low";
    }
    char payload[128];
    serializeJson(doc, payload);
    mqtt_publish(EVENTS_TOPIC, payload);
}

void conformity_update(const float values[], const char *utc) {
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
            conformity_publish_event(i, state.confirmed, raw, values[i], config->params[i][CONFIG_SETPOINT], utc);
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
