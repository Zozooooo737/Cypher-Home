#include <Arduino.h>
#include <ArduinoJson.h>

#include "measure.h"
#include "config.h"
#include "self_test.h"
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
    char utc[21];
    if (!bme680_read(data) || !wifi_utc_iso(utc, sizeof(utc))) {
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
    doc["gas_ohm"] = serialized(String(data.gas_kohm * 1000.0f, 0));
    if (mq2_ready()) {
        doc["mq2_raw"] = mq2_raw;
    }
    char payload[192];
    serializeJson(doc, payload);
    mqtt_publish(MEASURES_TOPIC, payload);
}
