#include <Arduino.h>
#include "config.h"
#include "pins.h"
#include "self_test.h"
#include "components/camera.h"
#include "components/bme680.h"
#include "components/mq2.h"
#include "components/display.h"
#include "components/leds.h"
#include "components/buttons.h"
#include "components/buzzer.h"
#include "components/http.h"
#include "components/mqtt.h"
#include "measure.h"
#include "board_config.h"
#include "conformity.h"
#include "presence.h"

void setup() {
    Serial.begin(SERIAL_BAUD);
    delay(1000);

    pinMode(CAMERA_CS_PIN, OUTPUT);
    digitalWrite(CAMERA_CS_PIN, HIGH);
    pinMode(DISPLAY_CS_PIN, OUTPUT);
    digitalWrite(DISPLAY_CS_PIN, HIGH);

    camera_setup();
    bme680_setup();
    mq2_setup();
    display_setup();
    leds_setup();
    buttons_setup();
    buzzer_setup();
    http_setup();
    board_config_setup();

    self_test_run();
    camera_use_presence_resolution();
}

void loop() {
    mqtt_loop();
    measure_loop();
    conformity_leds_loop();
    presence_bench_loop();
}
