#include <Arduino.h>
#include <ArduinoJson.h>

#include "measure.h"
#include "config.h"
#include "self_test.h"
#include "conformity.h"
#include "board_config.h"
#include "components/bme680.h"
#include "components/mq2.h"
#include "components/mqtt.h"
#include "components/wifi.h"

constexpr char MEASURES_TOPIC[] = "cypherhome/measures";

static unsigned long s_last_ms = 0;
static bool s_time_synced = false;

void measure_loop() {
    if (millis() - s_last_ms < MEASURE_PERIOD_MS) {
        return;
    }
    s_last_ms = millis();

    uint16_t mq2_raw = mq2_read();
    mq2_update(mq2_raw);
    Bme680Data data;
    if (!bme680_read(data)) {
        return;
    }
    float gas_ohm = data.gas_kohm * 1000.0f;
    float values[CONFIG_PARAM_COUNT] = {data.temperature_c, data.humidity_pct, data.pressure_hpa, gas_ohm};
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
    if (mq2_ready()) {
        doc["mq2_raw"] = mq2_raw;
    }
    conformity_add_states(doc);
    char payload[256];
    serializeJson(doc, payload);
    mqtt_publish(MEASURES_TOPIC, payload);
}
