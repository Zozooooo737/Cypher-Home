#include <Arduino.h>
#include <ArduinoJson.h>

#include "ui.h"
#include "config.h"
#include "screen.h"
#include "self_test.h"
#include "measure.h"
#include "conformity.h"
#include "surveillance.h"
#include "board_config.h"
#include "components/buttons.h"
#include "components/display.h"
#include "components/mq2.h"
#include "components/mqtt.h"
#include "components/wifi.h"

constexpr char INPUT_TOPIC[] = "cypherhome/input";
constexpr char ARM_PAYLOAD[] = "{\"action\":\"arm\"}";
constexpr unsigned long UI_STATUS_READ_MS = 1000;
constexpr int UI_PIN_REPLY_MAX_BYTES = 64;
constexpr uint8_t UI_PIN_LENGTH = 4;
constexpr char PIN_DIGITS[BUTTON_COUNT] = {0, '2', '4', '1', '3'};
constexpr uint8_t UI_LONG_PRESS = bit(BUTTON_COUNT);
constexpr uint8_t UI_ARROWS = bit(BUTTON_RIGHT) | bit(BUTTON_LEFT) | bit(BUTTON_UP) | bit(BUTTON_DOWN);
constexpr uint8_t TILE_GRID[CONFIG_PARAM_COUNT] = {CONFIG_TEMPERATURE, CONFIG_HUMIDITY, CONFIG_GAS, CONFIG_PRESSURE};
constexpr float SETPOINT_STEPS[CONFIG_PARAM_COUNT] = {UI_STEP_TEMP, UI_STEP_HUM, UI_STEP_PRES, UI_STEP_GAS};
constexpr const char *PARAM_NAMES[CONFIG_PARAM_COUNT] = {"temperature", "humidity", "pressure", "gas"};

enum Screen : uint8_t { SCREEN_NONE, SCREEN_IDLE, SCREEN_EDIT, SCREEN_DISARM, SCREEN_DELAY, SCREEN_INTRUSION, SCREEN_SMOKE };
enum PinStep : uint8_t { PIN_ENTRY, PIN_SENT, PIN_REJECTED };

static Screen s_screen = SCREEN_NONE;
static unsigned long s_shown_ms = 0;
static unsigned long s_delay_ms = 0;
static unsigned long s_status_ms = 0;
static bool s_online = false;
static int16_t s_minute = -1;
static bool s_was_pressed[BUTTON_COUNT];
static unsigned long s_center_ms = 0;
static bool s_long_fired = false;
static unsigned long s_key_ms = 0;
static bool s_arming = false;
static unsigned long s_arming_ms = 0;
static int8_t s_cell = -1;
static uint8_t s_edit_param = 0;
static float s_edit_value = 0;
static float s_edit_fields[CONFIG_FIELD_COUNT];
static char s_pin[UI_PIN_LENGTH + 1];
static uint8_t s_pin_count = 0;
static PinStep s_pin_step = PIN_ENTRY;
static unsigned long s_pin_step_ms = 0;
static bool s_pin_rejected = false;
static uint8_t s_lock_s = 0;
static unsigned long s_lock_ms = 0;
static bool s_asleep = false;
static bool s_dim = false;
static State s_alert_states[CONFIG_PARAM_COUNT];
static bool s_smoke_hidden = false;

static void ui_read_status() {
    if (millis() - s_status_ms < UI_STATUS_READ_MS) {
        return;
    }
    s_status_ms = millis();
    s_online = mqtt_connected();
    time_t now;
    s_minute = wifi_utc(now) ? (now + UI_UTC_OFFSET_S) / 60 % 1440 : -1;
}

static uint8_t ui_buttons() {
    buttons_update();
    uint8_t events = 0;
    for (uint8_t i = 0; i < BUTTON_COUNT; i++) {
        bool pressed = buttons_is_pressed(static_cast<Button>(i));
        if (pressed == s_was_pressed[i]) {
            continue;
        }
        s_was_pressed[i] = pressed;
        if (pressed) {
            s_key_ms = millis();
            if (i == BUTTON_CENTER) {
                s_center_ms = millis();
                s_long_fired = false;
            } else {
                events |= bit(i);
            }
        } else if (i == BUTTON_CENTER && !s_long_fired) {
            events |= bit(i);
        }
    }
    if (s_was_pressed[BUTTON_CENTER] && !s_long_fired && millis() - s_center_ms >= UI_LONG_PRESS_MS) {
        s_long_fired = true;
        events |= UI_LONG_PRESS;
    }
    return events;
}

static bool ui_untouched(unsigned long duration_ms) {
    return millis() - s_key_ms >= duration_ms && millis() - s_shown_ms >= duration_ms;
}

static void ui_format(char *buf, size_t len, uint8_t param, float value) {
    snprintf(buf, len, param == CONFIG_TEMPERATURE ? "%.1f" : "%.0f", value);
}

static Screen ui_wanted_screen() {
    if (surveillance_alarm_active()) {
        return surveillance_phase() == PHASE_DELAY ? SCREEN_DELAY : SCREEN_INTRUSION;
    }
    if (mq2_gas_detected() && !s_smoke_hidden && s_screen != SCREEN_DISARM) {
        return SCREEN_SMOKE;
    }
    if (s_screen == SCREEN_EDIT || (s_screen == SCREEN_DISARM && surveillance_enabled())) {
        return s_screen;
    }
    return SCREEN_IDLE;
}

static void ui_show(Screen screen) {
    s_screen = screen;
    s_shown_ms = millis();
    s_pin_count = 0;
    s_pin_step = PIN_ENTRY;
    s_pin_rejected = false;
    unsigned long detected_ms = surveillance_detected_ms();
    s_delay_ms = millis() - detected_ms < UI_DELAY_S * 1000UL ? detected_ms : millis();
    if (screen == SCREEN_IDLE) {
        screen_idle();
    } else if (screen == SCREEN_EDIT) {
        screen_edit(s_edit_param);
    } else if (screen == SCREEN_DISARM) {
        screen_disarm();
    } else if (screen == SCREEN_SMOKE) {
        screen_smoke();
    } else {
        screen_pin(screen == SCREEN_INTRUSION);
    }
}

static bool ui_has_setpoint(uint8_t param) {
    const BoardConfig *config = board_config_get();
    return config != nullptr && !isnan(config->params[param][CONFIG_SETPOINT]);
}

static void ui_select(uint8_t events) {
    if (s_cell < 0) {
        s_cell = 0;
        return;
    }
    if (events & bit(BUTTON_UP)) {
        s_cell &= ~2;
    }
    if (events & bit(BUTTON_DOWN)) {
        s_cell |= 2;
    }
    if (events & bit(BUTTON_LEFT)) {
        s_cell &= ~1;
    }
    if (events & bit(BUTTON_RIGHT)) {
        s_cell |= 1;
    }
}

static void ui_edit_open(uint8_t param) {
    const float *fields = board_config_get()->params[param];
    s_edit_param = param;
    s_edit_value = fields[CONFIG_SETPOINT];
    memcpy(s_edit_fields, fields, sizeof(s_edit_fields));
    s_cell = -1;
    ui_show(SCREEN_EDIT);
}

static void ui_idle_loop(uint8_t events) {
    if (s_arming && (surveillance_enabled() || !s_online || millis() - s_arming_ms >= UI_ARM_WAIT_MS)) {
        s_arming = false;
    }
    if (s_arming) {
        events = 0;
    }
    if ((events & UI_LONG_PRESS) && s_online) {
        s_cell = -1;
        if (surveillance_enabled()) {
            ui_show(SCREEN_DISARM);
            return;
        }
        mqtt_publish(INPUT_TOPIC, ARM_PAYLOAD);
        s_arming = true;
        s_arming_ms = millis();
    }
    if ((events & bit(BUTTON_CENTER)) && s_cell >= 0 && s_online && ui_has_setpoint(TILE_GRID[s_cell])) {
        ui_edit_open(TILE_GRID[s_cell]);
        return;
    }
    if (events & UI_ARROWS) {
        ui_select(events);
    }
    if (s_cell >= 0 && ui_untouched(UI_SELECT_TIMEOUT_MS)) {
        s_cell = -1;
    }

    screen_header(s_online, measure_battery_pct(), surveillance_enabled(), s_minute);
    const float *values = measure_values();
    for (uint8_t i = 0; i < CONFIG_PARAM_COUNT; i++) {
        char text[8] = "--";
        if (values != nullptr) {
            ui_format(text, sizeof(text), i, values[i]);
        }
        screen_tile(i, text, conformity_state(i), s_cell >= 0 && TILE_GRID[s_cell] == i);
    }

    unsigned long held_ms = millis() - s_center_ms;
    if (s_arming) {
        screen_footer("Activation...", COL_SURV);
    } else if (s_online && s_was_pressed[BUTTON_CENTER] && !s_long_fired && held_ms >= UI_HOLD_SHOW_MS) {
        screen_hold(160 * held_ms / UI_LONG_PRESS_MS, surveillance_enabled());
    } else {
        char footer[28] = "Fum\x82" "e : normal";
        uint16_t color = COL_MUTED;
        if (mq2_gas_detected()) {
            strcpy(footer, "Fum\x82" "e : alerte");
            color = COL_CRIT;
        } else if (!mq2_ready()) {
            snprintf(footer, sizeof(footer), "Fum\x82" "e : pr\x82" "chauf. %lu min",
                     (MQ2_PREHEAT_S * 1000UL - millis() + 59999) / 60000);
        }
        screen_footer(footer, color);
    }
    const BoardConfig *config = board_config_get();
    screen_eco(config != nullptr && config->eco_mode);
}

static bool ui_setpoint_allowed(float setpoint) {
    float tolerance = s_edit_fields[CONFIG_TOLERANCE];
    float low = s_edit_fields[CONFIG_CRITICAL_LOW];
    float high = s_edit_fields[CONFIG_CRITICAL_HIGH];
    return setpoint >= UI_SETPOINT_RANGES[s_edit_param][0] && setpoint <= UI_SETPOINT_RANGES[s_edit_param][1] &&
           (isnan(low) || low < setpoint - tolerance) && (isnan(high) || setpoint + tolerance < high);
}

static void ui_setpoint_send() {
    char value[8];
    ui_format(value, sizeof(value), s_edit_param, s_edit_value);
    JsonDocument doc;
    doc["action"] = "setpoint";
    doc["param"] = PARAM_NAMES[s_edit_param];
    doc["field"] = "setpoint";
    doc["value"] = serialized(value);
    char payload[96];
    serializeJson(doc, payload);
    mqtt_publish(INPUT_TOPIC, payload);
}

static void ui_edit_loop(uint8_t events) {
    const float *fields = board_config_get()->params[s_edit_param];
    bool config_changed = memcmp(fields, s_edit_fields, sizeof(s_edit_fields)) != 0;
    if ((events & bit(BUTTON_LEFT)) || !s_online || config_changed || ui_untouched(UI_EDIT_TIMEOUT_MS)) {
        ui_show(SCREEN_IDLE);
        return;
    }
    if (events & bit(BUTTON_CENTER)) {
        if (s_edit_value != fields[CONFIG_SETPOINT]) {
            ui_setpoint_send();
        }
        ui_show(SCREEN_IDLE);
        return;
    }
    float step = SETPOINT_STEPS[s_edit_param];
    if ((events & bit(BUTTON_UP)) && ui_setpoint_allowed(s_edit_value + step)) {
        s_edit_value += step;
    }
    if ((events & bit(BUTTON_DOWN)) && ui_setpoint_allowed(s_edit_value - step)) {
        s_edit_value -= step;
    }

    screen_header(s_online, measure_battery_pct(), surveillance_enabled(), s_minute);
    char value[8];
    char low[8];
    char high[8];
    ui_format(value, sizeof(value), s_edit_param, s_edit_value);
    ui_format(low, sizeof(low), s_edit_param, s_edit_value - s_edit_fields[CONFIG_TOLERANCE]);
    ui_format(high, sizeof(high), s_edit_param, s_edit_value + s_edit_fields[CONFIG_TOLERANCE]);
    screen_edit_value(s_edit_param, value, low, high);
}

static void ui_pin_clear() {
    screen_pin_entry();
    s_pin_count = 0;
    s_pin_step = PIN_ENTRY;
}

static void ui_pin_send() {
    JsonDocument doc;
    doc["action"] = "pin";
    doc["pin"] = s_pin;
    char payload[40];
    serializeJson(doc, payload);
    mqtt_publish(INPUT_TOPIC, payload);
    s_pin_step = PIN_SENT;
    s_pin_step_ms = millis();
}

static void ui_pin_loop(uint8_t events) {
    if (s_screen == SCREEN_DISARM) {
        if (ui_untouched(UI_EDIT_TIMEOUT_MS)) {
            ui_show(SCREEN_IDLE);
            return;
        }
        screen_header(s_online, measure_battery_pct(), surveillance_enabled(), s_minute);
    }
    if (s_screen == SCREEN_DELAY) {
        long left = UI_DELAY_S + UI_DELAY_LAG_S - static_cast<long>((millis() - s_delay_ms) / 1000);
        screen_countdown(min(UI_DELAY_S, max(0L, left)));
    }
    screen_smoke_banner(mq2_gas_detected());
    if (s_lock_s > 0) {
        long left = s_lock_s - static_cast<long>((millis() - s_lock_ms) / 1000);
        if (left > 0) {
            screen_pin_locked(left);
            return;
        }
        s_lock_s = 0;
        ui_pin_clear();
        return;
    }
    if (s_pin_rejected) {
        s_pin_rejected = false;
        screen_pin_rejected();
        s_pin_step = PIN_REJECTED;
        s_pin_step_ms = millis();
    }
    unsigned long step_ms = millis() - s_pin_step_ms;
    if ((s_pin_step == PIN_REJECTED && step_ms >= UI_PIN_REJECT_MS) || (s_pin_step == PIN_SENT && step_ms >= UI_PIN_REPLY_MS)) {
        ui_pin_clear();
        return;
    }
    if (s_pin_step != PIN_ENTRY) {
        return;
    }
    for (uint8_t i = 0; i < BUTTON_COUNT; i++) {
        if ((events & bit(i)) && PIN_DIGITS[i] != 0 && s_pin_count < UI_PIN_LENGTH) {
            screen_pin_digit(s_pin_count);
            s_pin[s_pin_count++] = PIN_DIGITS[i];
        }
    }
    if ((events & bit(BUTTON_CENTER)) && s_pin_count == UI_PIN_LENGTH) {
        ui_pin_send();
    } else if ((events & bit(BUTTON_CENTER)) && s_pin_count == 0 && s_screen == SCREEN_DISARM) {
        ui_show(SCREEN_IDLE);
    }
}

static void ui_smoke_loop(uint8_t events) {
    if (events & bit(BUTTON_CENTER)) {
        s_smoke_hidden = true;
        return;
    }
    screen_smoke_value(mq2_value());
}

static unsigned long ui_sleep_ms() {
    const BoardConfig *config = board_config_get();
    if (config == nullptr) {
        return 0;
    }
    return (config->eco_mode ? UI_ECO_SLEEP_S : config->screen_sleep_s) * 1000UL;
}

static bool ui_alert() {
    bool alert = false;
    for (uint8_t i = 0; i < CONFIG_PARAM_COUNT; i++) {
        State state = conformity_state(i);
        alert |= state != s_alert_states[i] && (state == STATE_OUT || state == STATE_CRITICAL);
        s_alert_states[i] = state;
    }
    return alert;
}

static bool ui_sleep_dim() {
    const BoardConfig *config = board_config_get();
    return !config->eco_mode && config->screen_sleep_dim;
}

static bool ui_sleep_apply() {
    s_dim = ui_sleep_dim();
    if (s_dim) {
        display_backlight(DISPLAY_BRIGHTNESS_DIM);
        return false;
    }
    display_backlight(0);
    screen_blank();
    s_screen = SCREEN_NONE;
    return true;
}

static bool ui_sleep_loop(bool pressed, bool alert, Screen wanted) {
    if (alert) {
        s_shown_ms = millis();
    }
    unsigned long sleep_ms = ui_sleep_ms();
    if (!s_asleep) {
        bool held = memchr(s_was_pressed, true, sizeof(s_was_pressed)) != nullptr;
        if (s_screen != SCREEN_IDLE || wanted != SCREEN_IDLE || s_arming || held || sleep_ms == 0 || !ui_untouched(sleep_ms)) {
            return false;
        }
        s_asleep = true;
        s_cell = -1;
        return ui_sleep_apply();
    }
    if (pressed || alert || wanted != SCREEN_IDLE || sleep_ms == 0) {
        s_asleep = false;
        s_long_fired = true;
        display_backlight(DISPLAY_BRIGHTNESS_ON);
        return false;
    }
    if (ui_sleep_dim() != s_dim) {
        return ui_sleep_apply();
    }
    return s_screen == SCREEN_NONE;
}

void ui_loop() {
    ui_read_status();
    s_smoke_hidden = s_smoke_hidden && mq2_gas_detected();
    unsigned long key_ms = s_key_ms;
    uint8_t events = ui_buttons();
    Screen wanted = ui_wanted_screen();
    bool pressed = s_key_ms != key_ms;
    bool was_asleep = s_asleep;
    if (ui_sleep_loop(pressed, ui_alert(), wanted)) {
        return;
    }
    if (was_asleep) {
        events = 0;
    }
    if (wanted != s_screen) {
        ui_show(wanted);
    }
    if (s_screen == SCREEN_IDLE) {
        ui_idle_loop(events);
    } else if (s_screen == SCREEN_EDIT) {
        ui_edit_loop(events);
    } else if (s_screen == SCREEN_SMOKE) {
        ui_smoke_loop(events);
    } else {
        ui_pin_loop(events);
    }
}

void ui_pin_receive(Stream &payload, int size) {
    JsonDocument doc;
    bool valid = size <= UI_PIN_REPLY_MAX_BYTES && !deserializeJson(doc, payload);
    char line[16] = "rejete";
    if (valid && doc["result"] == "rejected") {
        s_pin_rejected = true;
        strcpy(line, "refuse");
    } else if (valid && doc["result"] == "locked" && doc["wait"].is<uint8_t>()) {
        s_lock_s = doc["wait"];
        s_lock_ms = millis();
        snprintf(line, sizeof(line), "bloque %u s", s_lock_s);
    }
    self_test_print("pin", "recu", line);
}

bool ui_pin_typing() {
    return (s_screen == SCREEN_DISARM || s_screen == SCREEN_DELAY || s_screen == SCREEN_INTRUSION) &&
           millis() - s_key_ms < UI_EDIT_TIMEOUT_MS;
}
