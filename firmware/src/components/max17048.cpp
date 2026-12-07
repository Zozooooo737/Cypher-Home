#include <Arduino.h>
#include <Wire.h>
#include <Adafruit_MAX1704X.h>

#include "max17048.h"
#include "self_test.h"

static Adafruit_MAX17048 s_gauge;
static bool s_ready = false;

bool max17048_setup() {
    if (!s_ready) {
        s_ready = s_gauge.begin(&Wire1);
    }
    return s_ready;
}

bool max17048_read(Max17048Data &data) {
    if (!max17048_setup() || !s_gauge.isDeviceReady()) {
        s_ready = false;
        return false;
    }
    data.voltage_v = s_gauge.cellVoltage();
    data.charge_pct = s_gauge.cellPercent();
    return true;
}

bool max17048_test() {
    Max17048Data data;
    if (!max17048_read(data)) {
        Serial.println("[max17048] KO");
        return false;
    }

    self_test_print("max17048", "tension", data.voltage_v, "V");
    self_test_print("max17048", "charge", data.charge_pct, "%");
    return true;
}
