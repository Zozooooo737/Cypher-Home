#include <Arduino.h>
#include <ArduinoJson.h>
#include <EEPROM.h>

#include "board_config.h"
#include "self_test.h"

constexpr uint8_t BOARD_CONFIG_SIGNATURE = 0xC7;
constexpr uint8_t BOARD_CONFIG_VERSION = 2;
constexpr int BOARD_CONFIG_EEPROM_ADDRESS = 0;
constexpr int BOARD_CONFIG_MAX_BYTES = 1024;
constexpr uint16_t BOARD_CONFIG_MQ2_MAX = 16383;
constexpr const char *PARAM_NAMES[CONFIG_PARAM_COUNT] = {"temperature", "humidity", "pressure", "gas"};
constexpr const char *FIELD_NAMES[CONFIG_FIELD_COUNT] = {"setpoint", "tolerance", "critical_low", "critical_high"};
constexpr uint16_t SLEEP_DELAYS_S[] = {0, 5, 10, 30, 60, 120, 300, 600};

struct StoredConfig {
    uint8_t signature;
    uint8_t version;
    BoardConfig config;
    uint8_t checksum;
};

static BoardConfig s_config;
static bool s_known = false;

static uint8_t board_config_checksum(const BoardConfig &config) {
    const uint8_t *bytes = reinterpret_cast<const uint8_t *>(&config);
    uint8_t sum = 0;
    for (size_t i = 0; i < sizeof(config); i++) {
        sum += bytes[i];
    }
    return sum;
}

static bool board_config_parse(Stream &payload, BoardConfig &config) {
    JsonDocument doc;
    if (deserializeJson(doc, payload)) {
        return false;
    }
    memset(&config, 0, sizeof(config));
    JsonObjectConst params = doc["params"];
    for (int i = 0; i < CONFIG_PARAM_COUNT; i++) {
        JsonObjectConst param = params[PARAM_NAMES[i]];
        if (param.size() != CONFIG_FIELD_COUNT) {
            return false;
        }
        for (int j = 0; j < CONFIG_FIELD_COUNT; j++) {
            JsonVariantConst value = param[FIELD_NAMES[j]];
            if (value.isNull()) {
                config.params[i][j] = NAN;
            } else if (value.is<float>()) {
                config.params[i][j] = value.as<float>();
            } else {
                return false;
            }
        }
    }
    if (!doc["mq2_alert"].is<uint16_t>() || !doc["mq2_release"].is<uint16_t>() || !doc["surveillance_enabled"].is<bool>()) {
        return false;
    }
    config.mq2_alert = doc["mq2_alert"];
    config.mq2_release = doc["mq2_release"];
    config.surveillance_enabled = doc["surveillance_enabled"];
    JsonVariantConst mode = doc["screen_sleep_mode"];
    if (!doc["screen_sleep_s"].is<uint16_t>() || !doc["eco_mode"].is<bool>() || !(mode == "off" || mode == "dim")) {
        return false;
    }
    config.screen_sleep_s = doc["screen_sleep_s"];
    config.screen_sleep_dim = mode == "dim";
    config.eco_mode = doc["eco_mode"];
    bool delay_valid = false;
    for (uint16_t delay_s : SLEEP_DELAYS_S) {
        delay_valid |= config.screen_sleep_s == delay_s;
    }
    return delay_valid && config.mq2_alert <= BOARD_CONFIG_MQ2_MAX && config.mq2_release <= BOARD_CONFIG_MQ2_MAX;
}

void board_config_setup() {
    StoredConfig stored;
    EEPROM.get(BOARD_CONFIG_EEPROM_ADDRESS, stored);
    s_known = stored.signature == BOARD_CONFIG_SIGNATURE && stored.version == BOARD_CONFIG_VERSION &&
              stored.checksum == board_config_checksum(stored.config);
    if (s_known) {
        s_config = stored.config;
    }
    self_test_print("config", "eeprom", s_known ? "relue" : "absente");
}

void board_config_receive(Stream &payload, int size) {
    BoardConfig config;
    if (size > BOARD_CONFIG_MAX_BYTES || !board_config_parse(payload, config)) {
        self_test_print("config", "recue", "rejetee");
        return;
    }
    if (s_known && memcmp(&config, &s_config, sizeof(config)) == 0) {
        self_test_print("config", "recue", "inchangee");
        return;
    }
    s_config = config;
    s_known = true;
    StoredConfig stored;
    memset(&stored, 0, sizeof(stored));
    stored.signature = BOARD_CONFIG_SIGNATURE;
    stored.version = BOARD_CONFIG_VERSION;
    stored.config = config;
    stored.checksum = board_config_checksum(config);
    EEPROM.put(BOARD_CONFIG_EEPROM_ADDRESS, stored);
    self_test_print("config", "recue", "enregistree");
}

const BoardConfig *board_config_get() {
    return s_known ? &s_config : nullptr;
}
