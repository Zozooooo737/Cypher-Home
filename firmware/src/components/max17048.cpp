#include <Arduino.h>
#include <Wire.h>

#include "max17048.h"
#include "self_test.h"

constexpr uint8_t MAX17048_ADDRESS = 0x36;
constexpr uint8_t MAX17048_REG_VCELL = 0x02;
constexpr uint8_t MAX17048_REG_SOC = 0x04;
constexpr uint8_t MAX17048_REG_CRATE = 0x16;

static bool max17048_read_register(uint8_t reg, uint16_t &value) {
    Wire1.beginTransmission(MAX17048_ADDRESS);
    Wire1.write(reg);
    if (Wire1.endTransmission(false) != 0 || Wire1.requestFrom(MAX17048_ADDRESS, (uint8_t)2) != 2) {
        return false;
    }
    value = (Wire1.read() << 8) | Wire1.read();
    return true;
}

bool max17048_setup() {
    Wire1.begin();
    Wire1.beginTransmission(MAX17048_ADDRESS);
    return Wire1.endTransmission() == 0;
}

bool max17048_read(Max17048Data &data) {
    uint16_t vcell, soc, crate;
    if (!max17048_read_register(MAX17048_REG_VCELL, vcell) || !max17048_read_register(MAX17048_REG_SOC, soc) ||
        !max17048_read_register(MAX17048_REG_CRATE, crate)) {
        return false;
    }
    data.voltage_v = vcell * 78.125e-6f;
    data.charge_pct = soc / 256.0f;
    data.charge_rate_pct_h = (int16_t)crate * 0.208f;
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
    self_test_print("max17048", "vitesse de charge", data.charge_rate_pct_h, "%/h");
    return true;
}
