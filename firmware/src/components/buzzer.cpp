#include <Arduino.h>

#include "buzzer.h"
#include "pins.h"
#include "self_test.h"

constexpr unsigned long BUZZER_TEST_LOW_HZ = 1000;
constexpr unsigned long BUZZER_TEST_HIGH_HZ = 2000;
constexpr unsigned long BUZZER_TEST_SOUND_MS = 300;
constexpr unsigned long BUZZER_TEST_PAUSE_MS = 200;

static const uint16_t (*s_notes)[2] = nullptr;
static unsigned long s_note_start_ms = 0;
static unsigned long s_note_ms = 0;

static void buzzer_next() {
    if (s_notes[0][1] == 0) {
        s_notes = nullptr;
        return;
    }
    if (s_notes[0][0] > 0) {
        tone(BUZZER_SIGNAL_PIN, s_notes[0][0], s_notes[0][1]);
    }
    s_note_start_ms = millis();
    s_note_ms = s_notes[0][1];
    s_notes++;
}

bool buzzer_setup() {
    pinMode(BUZZER_SIGNAL_PIN, OUTPUT);
    return true;
}

void buzzer_play(unsigned int freq_hz, unsigned long duration_ms) {
    s_notes = nullptr;
    tone(BUZZER_SIGNAL_PIN, freq_hz, duration_ms);
}

void buzzer_stop() {
    s_notes = nullptr;
    noTone(BUZZER_SIGNAL_PIN);
}

void buzzer_melody(const uint16_t (*notes)[2]) {
    s_notes = notes;
    buzzer_next();
}

void buzzer_loop() {
    if (s_notes != nullptr && millis() - s_note_start_ms >= s_note_ms) {
        buzzer_next();
    }
}

bool buzzer_busy() {
    return s_notes != nullptr;
}

bool buzzer_test() {
    buzzer_play(BUZZER_TEST_LOW_HZ, BUZZER_TEST_SOUND_MS);
    self_test_print("buzzer", "son 1", BUZZER_TEST_LOW_HZ, "Hz");
    delay(BUZZER_TEST_SOUND_MS + BUZZER_TEST_PAUSE_MS);

    buzzer_play(BUZZER_TEST_HIGH_HZ, BUZZER_TEST_SOUND_MS);
    self_test_print("buzzer", "son 2", BUZZER_TEST_HIGH_HZ, "Hz");
    delay(BUZZER_TEST_SOUND_MS);
    return true;
}
