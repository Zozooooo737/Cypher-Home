#include <Arduino.h>
#include <ArduinoJson.h>

#include "measure.h"
#include "config.h"
#include "self_test.h"
#include "conformity.h"
#include "board_config.h"
#include "surveillance.h"
#include "components/buzzer.h"
#include "components/bme680.h"
#include "components/mq2.h"
#include "components/max17048.h"
#include "components/mqtt.h"
#include "components/wifi.h"

constexpr char MEASURES_TOPIC[] = "cypherhome/measures";
constexpr char EVENTS_TOPIC[] = "cypherhome/events";

static unsigned long s_last_ms = 0;
static bool s_time_synced = false;
static float s_values[CONFIG_PARAM_COUNT];
static bool s_has_values = false;
static int8_t s_battery_pct = -1;

static void measure_smoke(uint16_t raw) {
    bool before = mq2_gas_detected();
    mq2_update(raw);
    bool detected = mq2_gas_detected();
    if (detected == before) {
        return;
    }
    if (!surveillance_alarm_active()) {
        buzzer_melody(detected ? SOUND_SMOKE : SOUND_BACK_OK);
    }
    char utc[21];
    if (!wifi_utc_iso(utc, sizeof(utc))) {
        return;
    }
    JsonDocument doc;
    doc["at"] = utc;
    doc["type"] = detected ? "smoke_gas" : "smoke_gas_end";
    doc["param"] = "mq2";
    doc["value"] = raw;
    if (detected) {
        doc["details"] = String("seuil ") + board_config_get()->mq2_alert;
    }
    char payload[128];
    serializeJson(doc, payload);
    mqtt_publish(EVENTS_TOPIC, payload);
}

void measure_loop() {
    if (millis() - s_last_ms < MEASURE_PERIOD_MS) {
        return;
    }
    s_last_ms = millis();

    uint16_t mq2_raw = mq2_read();
    measure_smoke(mq2_raw);
    Max17048Data battery;
    s_battery_pct = max17048_read(battery) ? min(100L, lroundf(battery.charge_pct)) : -1;
    Bme680Data data;
    if (!bme680_read(data)) {
        return;
    }
    float gas_ohm = data.gas_kohm * 1000.0f;
    long air_quality_pct = min(100L, lroundf(100.0f * gas_ohm / GAS_REF_OHM));
    float values[CONFIG_PARAM_COUNT] = {data.temperature_c, data.humidity_pct, data.pressure_hpa, (float)air_quality_pct};
    memcpy(s_values, values, sizeof(s_values));
    s_has_values = true;
    char utc[21];
    bool synced = wifi_utc_iso(utc, sizeof(utc));
    conformity_update(values, synced ? utc : nullptr);
    if (!synced) {
        return;
    }
    if (!s_time_synced) {
        s_time_synced = true;
        self_test_print("wifi", "heure synchronisee", utc);
    }

    JsonDocument doc;
    doc["measured_at"] = utc;
    doc["temperature_c"] = serialized(String(data.temperature_c, 2));
    doc["humidity_pct"] = serialized(String(data.humidity_pct, 2));
    doc["pressure_hpa"] = serialized(String(data.pressure_hpa, 2));
    doc["gas_ohm"] = serialized(String(gas_ohm, 0));
    doc["air_quality_pct"] = air_quality_pct;
    if (mq2_ready()) {
        doc["mq2_raw"] = mq2_raw;
    }
    if (s_battery_pct >= 0) {
        doc["battery_pct"] = s_battery_pct;
        doc["battery_v"] = serialized(String(battery.voltage_v, 2));
        doc["battery_rate_pct_h"] = serialized(String(battery.charge_rate_pct_h, 1));
    }
    conformity_add_states(doc);
    char payload[384];
    serializeJson(doc, payload);
    mqtt_publish(MEASURES_TOPIC, payload);
}

int8_t measure_battery_pct() {
    return s_battery_pct;
}

const float *measure_values() {
    return s_has_values ? s_values : nullptr;
}
