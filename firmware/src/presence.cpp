#include <Arduino.h>

#include "presence.h"
#include "config.h"
#include "self_test.h"
#include "components/camera.h"

constexpr size_t PRESENCE_READ_BLOCK_BYTES = 256;

static unsigned long s_last_ms = 0;
static uint32_t s_previous_size = 0;
static uint8_t s_skipped = 0;
static uint32_t s_bench_reference_size = 0;

static bool presence_due() {
    if (millis() - s_last_ms < PRESENCE_PERIOD_MS) {
        return false;
    }
    s_last_ms = millis();
    return true;
}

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

void presence_start() {
    camera_use_presence_resolution();
    s_skipped = 0;
}

bool presence_loop() {
    if (!presence_due()) {
        return false;
    }

    uint32_t length = 0;
    uint32_t size = 0;
    if (!camera_capture(length) || !presence_jpeg_size(size)) {
        return false;
    }
    uint32_t previous = s_previous_size;
    s_previous_size = size;
    if (s_skipped < PRESENCE_SKIPPED_CAPTURES) {
        s_skipped++;
        return false;
    }

    uint32_t gap = (size > previous) ? size - previous : previous - size;
    if (gap <= PRESENCE_THRESHOLD_BYTES) {
        return false;
    }
    self_test_print("presence", "detection", static_cast<unsigned long>(gap), "octets");
    return true;
}

void presence_bench_loop() {
    if (!presence_due()) {
        return;
    }

    uint32_t fifo_length = 0;
    uint32_t size = 0;
    if (!camera_capture(fifo_length) || !presence_jpeg_size(size)) {
        Serial.println("[presence] KO");
        return;
    }
    unsigned long duration_ms = millis() - s_last_ms;
    if (s_bench_reference_size == 0) {
        s_bench_reference_size = size;
    }

    char line[40];
    snprintf(line, sizeof(line), "%lu/%lu/%+ld/%lu", static_cast<unsigned long>(fifo_length),
             static_cast<unsigned long>(size), static_cast<long>(size) - static_cast<long>(s_bench_reference_size), duration_ms);
    self_test_print("presence", "fifo/jpeg/ecart/ms", line);
}
