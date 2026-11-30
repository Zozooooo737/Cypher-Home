#include <Arduino.h>
#include <ArduinoJson.h>

#include "surveillance.h"
#include "presence.h"
#include "config.h"
#include "pins.h"
#include "self_test.h"
#include "components/buzzer.h"
#include "components/camera.h"
#include "components/leds.h"
#include "components/mqtt.h"
#include "components/wifi.h"

constexpr char EVENTS_TOPIC[] = "cypherhome/events";
constexpr int STATE_MAX_BYTES = 128;
constexpr int COMMAND_MAX_BYTES = 32;
constexpr unsigned long SURVEILLANCE_BLINK_HALF_PERIOD_MS = 500;

constexpr const char *PHASE_NAMES[PHASE_COUNT] = {"idle", "delay", "intrusion"};

static bool s_enabled = false;
static Phase s_phase = PHASE_IDLE;
static bool s_armed = false;
static bool s_waiting = false;
static bool s_led_on = false;
static bool s_alarm_on = false;
static bool s_state_received = false;
static bool s_arming_photo_due = false;
static bool s_detection_photo_pending = false;
static bool s_detection_photo_due = false;
static bool s_manual_photo_due = false;
static uint32_t s_photo_length = 0;
static unsigned long s_detected_ms = 0;

static bool surveillance_parse(Stream &payload, bool &enabled, Phase &phase) {
    JsonDocument doc;
    if (deserializeJson(doc, payload) || !doc["surveillance_enabled"].is<bool>()) {
        return false;
    }
    enabled = doc["surveillance_enabled"];
    for (uint8_t i = 0; i < PHASE_COUNT; i++) {
        if (doc["phase"] == PHASE_NAMES[i]) {
            phase = static_cast<Phase>(i);
            return true;
        }
    }
    return false;
}

static bool surveillance_publish_presence() {
    char utc[21];
    if (!wifi_utc_iso(utc, sizeof(utc))) {
        return false;
    }
    JsonDocument doc;
    doc["at"] = utc;
    doc["type"] = "presence_detected";
    char payload[96];
    serializeJson(doc, payload);
    return mqtt_publish(EVENTS_TOPIC, payload);
}

static bool surveillance_photo_take(const char *kind) {
    camera_use_photo_resolution();
    if (!camera_capture(s_photo_length)) {
        self_test_print("photo", kind, "KO (camera)");
        return false;
    }
    return true;
}

static void surveillance_photo_send(const char *kind) {
    int status = 0;
    mqtt_poll();
    unsigned long start_ms = millis();
    bool sent = camera_upload(kind, status);
    unsigned long send_ms = millis() - start_ms;
    mqtt_poll();
    char line[32];
    if (sent) {
        snprintf(line, sizeof(line), "%lu octets, %lu ms", static_cast<unsigned long>(s_photo_length), send_ms);
    } else {
        snprintf(line, sizeof(line), "KO (%d)", status);
    }
    self_test_print("photo", kind, line);
}

void surveillance_receive(Stream &payload, int size) {
    bool enabled = false;
    Phase phase = PHASE_IDLE;
    if (size > STATE_MAX_BYTES || !surveillance_parse(payload, enabled, phase)) {
        self_test_print("state", "recu", "rejete");
        return;
    }
    if (enabled && !s_enabled && s_state_received) {
        s_arming_photo_due = true;
        buzzer_melody(SOUND_ARMED);
    }
    if (!enabled && s_enabled) {
        buzzer_melody(SOUND_DISARMED);
    }
    if (s_detection_photo_pending && phase != PHASE_DELAY) {
        s_detection_photo_pending = false;
        s_detection_photo_due = phase == PHASE_INTRUSION;
    }
    s_state_received = true;
    s_enabled = enabled;
    s_phase = phase;
    if (!enabled) {
        s_armed = false;
    }
    if (phase == PHASE_IDLE) {
        s_waiting = false;
    }
    char line[24];
    snprintf(line, sizeof(line), "%s, %s", enabled ? "active" : "inactive", PHASE_NAMES[phase]);
    self_test_print("state", "recu", line);
}

void surveillance_command(Stream &payload, int size) {
    JsonDocument doc;
    if (size > COMMAND_MAX_BYTES || deserializeJson(doc, payload) || doc.size() != 1 || doc["action"] != "photo") {
        self_test_print("command", "recu", "rejete");
        return;
    }
    if (s_enabled) {
        self_test_print("command", "photo", "ignoree");
        return;
    }
    s_manual_photo_due = true;
}

bool surveillance_alarm_active() {
    return s_enabled && s_phase != PHASE_IDLE;
}

bool surveillance_enabled() {
    return s_enabled;
}

Phase surveillance_phase() {
    return s_phase;
}

unsigned long surveillance_detected_ms() {
    return s_detected_ms;
}

void surveillance_loop() {
    bool blink_on = (millis() / SURVEILLANCE_BLINK_HALF_PERIOD_MS) % 2 == 0;
    bool led_on = s_enabled && (s_phase != PHASE_DELAY || blink_on);
    if (led_on != s_led_on) {
        leds_set(LEDS_ORANGE_BIT, led_on);
        s_led_on = led_on;
        if (led_on && s_phase == PHASE_DELAY) {
            buzzer_play(SURVEILLANCE_BEEP_HZ, SURVEILLANCE_BEEP_MS);
        }
    }
    bool alarm_on = s_enabled && s_phase == PHASE_INTRUSION;
    if (alarm_on != s_alarm_on) {
        if (alarm_on) {
            buzzer_play(SURVEILLANCE_ALARM_HZ, 0);
        } else if (!buzzer_busy()) {
            buzzer_stop();
        }
        s_alarm_on = alarm_on;
    }
    if (s_detection_photo_due) {
        s_detection_photo_due = false;
        surveillance_photo_send("detection");
        return;
    }
    if (s_manual_photo_due) {
        s_manual_photo_due = false;
        if (!s_enabled && surveillance_photo_take("manual")) {
            surveillance_photo_send("manual");
        }
        return;
    }
    if (!s_enabled || s_phase != PHASE_IDLE || s_waiting) {
        return;
    }
    if (s_arming_photo_due) {
        if (buzzer_busy()) {
            return;
        }
        s_arming_photo_due = false;
        if (surveillance_photo_take("arming")) {
            surveillance_photo_send("arming");
        }
        return;
    }
    if (!s_armed) {
        presence_start();
        s_armed = true;
    }
    if (presence_loop() && surveillance_publish_presence()) {
        s_detected_ms = millis();
        s_waiting = true;
        s_armed = false;
        s_detection_photo_pending = surveillance_photo_take("detection");
    }
}
