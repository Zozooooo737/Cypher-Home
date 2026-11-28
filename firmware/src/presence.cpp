#include <Arduino.h>

#include "presence.h"
#include "config.h"
#include "self_test.h"
#include "components/camera.h"

constexpr size_t PRESENCE_READ_BLOCK_BYTES = 256;

static unsigned long s_last_ms = 0;
static uint32_t s_reference_size = 0;

static bool presence_jpeg_size(uint32_t &size) {
    uint8_t buf[PRESENCE_READ_BLOCK_BYTES];
    uint8_t previous = 0;
    uint32_t offset = 0;
    bool found = false;
    size_t count;
    camera_read_begin();
    while (!found && (count = camera_read_block(buf, sizeof(buf))) > 0) {
        for (size_t i = 0; i < count; i++) {
            if (previous == 0xFF && buf[i] == 0xD9) {
                size = offset + i + 1;
                found = true;
                break;
            }
            previous = buf[i];
        }
        offset += count;
    }
    camera_read_end();
    return found;
}

void presence_bench_loop() {
    if (millis() - s_last_ms < PRESENCE_PERIOD_MS) {
        return;
    }
    s_last_ms = millis();

    uint32_t fifo_length = 0;
    uint32_t size = 0;
    if (!camera_capture(fifo_length) || !presence_jpeg_size(size)) {
        Serial.println("[presence] KO");
        return;
    }
    unsigned long duration_ms = millis() - s_last_ms;
    if (s_reference_size == 0) {
        s_reference_size = size;
    }

    char line[40];
    snprintf(line, sizeof(line), "%lu/%lu/%+ld/%lu", static_cast<unsigned long>(fifo_length),
             static_cast<unsigned long>(size), static_cast<long>(size) - static_cast<long>(s_reference_size), duration_ms);
    self_test_print("presence", "fifo/jpeg/ecart/ms", line);
}
